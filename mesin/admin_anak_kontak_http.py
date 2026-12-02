"""Admin menyunting nomor WhatsApp orang tua di tab Orang tua detail anak: `POST /admin/siswa/kontak` (KP-34).

Nomor disimpan di `kontak_akun` untuk akun murid aktif anak, sumber yang sama dengan pembacaan `admin_anak_baca`.
Pola sama dengan `admin_guru_kontak_http`: CSRF, tinjauan terikat aksi, dan sandi ulang setiap kali (aksi ini tidak
masuk daftar putih jendela sandi). Gerbang berurutan, berhenti di langkah pertama yang gagal, tanpa efek:

1. principal admin (bukan admin -> 404 identik rute tak dikenal);
2. CSRF, tinjauan aksi ini, dan sandi ulang (`aksi.terima_form`);
3. isian tepat `siswa_id` dan `wa`; `siswa_id` berbentuk angka kanonis;
4. nomor divalidasi server (`kontak_akun.normalisasi_wa`); kosong ditolak, form ini tidak menghapus nomor;
5. dalam satu transaksi: akun murid aktif anak dibaca ulang, lalu `_periksa_ikatan` mencocokkan anak, akun, dan
   revisi dengan tinjauan; baru nomor disimpan;
6. sesudah commit: satu baris jurnal `guru_kontak_jurnal` (aksi `ubah`, id akun murid, id admin, waktu) tanpa nomor.
   Jurnal itu bernama "guru", tetapi tabelnya menerima id akun sah apa pun; keputusan ini dicatat di rencana.

Nomor tidak pernah masuk URL, Location, log, pesan galat, atau jurnal. Nama orang tua belum disimpan di mana pun,
jadi form ini tidak punya field nama.
"""
from __future__ import annotations

from datetime import datetime, timezone
import html
import logging
import sqlite3
import time

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_security
import admin_store
import auth
import database
import guru_kontak_jurnal
import kontak_akun
import schema_contact
import students

_log = logging.getLogger(__name__)

RUTE = "/admin/siswa/kontak"
SECTION = "siswa"
AKSI_KONTAK_ORTU = "admin_anak_kontak_ortu"
FIELD_SISWA = "siswa_id"
FIELD_WA = "wa"
FORM_KUNCI = frozenset({FIELD_SISWA, FIELD_WA})
MAKS_DIGIT_SISWA = 18
FORMAT_WAKTU = "%Y-%m-%dT%H:%M:%S"
PESAN_TERSIMPAN = "kontak-ubah"
COPY_ISIAN = "Isian tidak sah. Nomor WhatsApp harus berformat 08…, +628…, atau 628…."
COPY_KONFLIK = "Data akun anak berubah di tab lain. Muat ulang halaman."
COPY_LAYANAN = "Nomor WhatsApp orang tua belum bisa disimpan. Coba lagi sebentar."


def _siswa_id(nilai) -> int:
    """ID anak kanonis: digit ASCII tanpa angka nol di depan, positif. Selain itu ValueError."""
    if type(nilai) is not str or not nilai.isascii() or not nilai.isdigit() or len(nilai) > MAKS_DIGIT_SISWA:
        raise ValueError("ID anak tidak sah.")
    siswa_id = int(nilai)
    if siswa_id < 1 or str(siswa_id) != nilai:
        raise ValueError("ID anak tidak sah.")
    return siswa_id


def _nomor_sah(mentah) -> str:
    """Nomor ternormalisasi `628...`; kosong atau tidak sah = ValueError tanpa menggemakan isian."""
    wa = kontak_akun.normalisasi_wa(mentah)
    if wa is None:
        raise ValueError("nomor wa tidak sah")
    return wa


def _akun_murid_aktif(kon, siswa_id: int, akun: list):
    """Akun murid aktif anak dari snapshot akun yang sama dengan pembacaan halaman; None bila tidak ada."""
    id_akun = students.id_akun_murid_banyak(kon, [siswa_id], akun=akun).get(siswa_id)
    if not id_akun:
        return None
    cocok = [item for item in akun if item.get("id_akun") == id_akun]
    return cocok[0] if len(cocok) == 1 else None


def _periksa_ikatan(siswa_id: int, meta: dict, akun_murid) -> None:
    """Tinjauan harus milik anak ini dan akun murid aktifnya. Revisi berubah = konflik. Selain itu tanpa efek."""
    if akun_murid is None:
        raise LookupError("akun murid tidak ada")
    if meta.get("siswa_id") != siswa_id or meta.get("target_peran") != "murid":
        raise PermissionError("Tinjauan tidak cocok.")
    if meta.get("target_id") != akun_murid["id_akun"]:
        raise PermissionError("Tinjauan tidak cocok.")
    if meta.get("target_revisi") != auth.revisi_auth(akun_murid):
        raise admin_store.KonflikOperasi("akun murid berubah")


def _markup(csrf: str, tinjauan: str, siswa_id: int) -> str:
    return (
        '<div class="admin-form-pendek"><h3>Ubah nomor WhatsApp orang tua</h3>'
        '<form method="post" action="%s">'
        '<input type="hidden" name="csrf" value="%s">'
        '<input type="hidden" name="tinjauan" value="%s">'
        '<input type="hidden" name="siswa_id" value="%d">'
        '<label for="admin-kontak-ortu">Nomor WhatsApp orang tua</label>'
        '<input id="admin-kontak-ortu" name="wa" type="tel" inputmode="tel" autocomplete="off" required '
        'maxlength="%d" placeholder="08… atau +628…">'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Simpan nomor</button>'
        '</form></div>'
    ) % (RUTE, html.escape(csrf), html.escape(tinjauan), siswa_id, kontak_akun.PANJANG_MASUKAN_MAKS)


def form_ubah(kon, akun_admin: dict, sesi: str, csrf: str, siswa_id: int) -> str:
    """Form ubah nomor bertanda tinjauan untuk akun murid aktif anak; kosong bila anak belum punya akun murid."""
    akun = auth.muat_akun()
    akun_murid = _akun_murid_aktif(kon, siswa_id, akun)
    if akun_murid is None:
        return ""
    tinjauan = admin_security.buat_tinjauan(akun_admin, sesi, AKSI_KONTAK_ORTU, {
        "siswa_id": siswa_id, "target_id": akun_murid["id_akun"],
        "target_revisi": auth.revisi_auth(akun_murid), "target_peran": "murid", "section": SECTION,
    })
    return _markup(csrf, tinjauan, siswa_id)


def _catat_jurnal(principal, id_akun: str) -> None:
    """Jurnal sesudah commit: gagal dicatat tidak membatalkan nomor yang sudah tersimpan, tetapi tercatat di log."""
    try:
        guru_kontak_jurnal.catat(guru_kontak_jurnal.AKSI_UBAH, id_akun, principal.id_akun, int(time.time()))
    except (sqlite3.Error, OSError, ValueError, guru_kontak_jurnal.GalatJurnal) as galat:
        _log.error("Jurnal nomor WA orang tua gagal dicatat: %s", type(galat.__cause__ or galat).__name__)


def _simpan(penangan, principal) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, AKSI_KONTAK_ORTU)
    aksi.wajib_field(data, FORM_KUNCI)
    siswa_id = _siswa_id(data[FIELD_SISWA])
    wa = _nomor_sah(data[FIELD_WA])
    sekarang = datetime.now(timezone.utc).strftime(FORMAT_WAKTU)
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(schema_contact.SKEMA_KONTAK_AKUN)
        akun_murid = _akun_murid_aktif(kon, siswa_id, auth.muat_akun())
        _periksa_ikatan(siswa_id, tinjauan["data"], akun_murid)
        kontak_akun.simpan(kon, akun_murid["id_akun"], wa, sekarang)
    _catat_jurnal(principal, akun_murid["id_akun"])
    h._redirect(penangan, "/admin?section=siswa&id=%d&tab=orang_tua&pesan=%s" % (siswa_id, PESAN_TERSIMPAN))


def _simpan_dicatat(penangan, principal) -> None:
    """Galat layanan dicatat dengan nama tipenya saja, lalu dilempar ke pemetaan respons."""
    try:
        _simpan(penangan, principal)
    except (sqlite3.Error, OSError) as galat:
        _log.error("Simpan nomor WA orang tua gagal: %s", type(galat).__name__)
        raise


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(
        penangan,
        lambda: _simpan_dicatat(penangan, principal),
        copy_konflik=COPY_KONFLIK,
        copy_isian=COPY_ISIAN,
        copy_layanan=COPY_LAYANAN,
    )
    return True

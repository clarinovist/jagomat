"""Rute admin Ringkasan Serah Terima Murid (`/admin/kelas/serah-terima`, Fase 6 K8)."""
from __future__ import annotations

import html
import logging
import sqlite3

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_security
import admin_store
import admin_store_core
import admin_verifikasi_pages as vp
import auth
import database
import guru_notifikasi_dasar as nd
import guru_serah_terima as st_mod
import jadwal_dasar as jd
import jadwal_store as js
import kelas_store as ks
import pesanan_alur as alur
import serah_terima_format as sf
from kontrol_pil import pil

RUTE = "/admin/kelas/serah-terima"
SEKSI = "kelas_belajar"
AKSI_SIMPAN = "serah_terima_simpan"
JUDUL = "Ringkasan Serah Terima Murid"
SUBJUDUL = "Sunting draf otomatis dan terbitkan ke guru pengganti/tujuan (K8)."
PESAN_AKUN_TAK_TERBACA = "Data akun sedang tidak bisa dibaca. Coba lagi sebentar."
WAJIB_FORM = frozenset(("guru_tujuan", "terbit", *sf.KUNCI))
MAKS_FIELD = len(WAJIB_FORM) + 3  # ditambah csrf, tinjauan, reauth
_log = logging.getLogger(__name__)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _kini() -> str:
    return alur.waktu_sekarang()


def _kirim(penangan, principal, isi: str) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SEKSI, isi, penangan=penangan, skrip=True, judul=JUDUL, subjudul=SUBJUDUL), skrip=True)


def _tolak_akun_tak_terbaca(penangan, galat: auth.AkunTakTerbaca) -> None:
    """Gagal tertutup: akun tak terbaca = 503 generik. Log hanya nama tipe galat (tanpa identitas)."""
    _log.error("Akun guru tak terbaca: %s", type(galat).__name__)
    h._galat(penangan, 503, PESAN_AKUN_TAK_TERBACA)


def _guru_aktif() -> list:
    """Akun guru aktif: sumber tunggal pilihan form DAN validasi POST guru tujuan (T4c-4)."""
    return [a for a in auth.muat_akun_ketat()
            if a.get("peran") == "guru" and not a.get("dinonaktifkan") and a.get("id_akun")]


def guru_tujuan_sah(id_akun) -> bool:
    return isinstance(id_akun, str) and any(a["id_akun"] == id_akun for a in _guru_aktif())


def _kolom_bagian(bagian: dict) -> str:
    """Lima textarea berlabel tetap. Tidak wajib diisi: minimal satu bagian diperiksa saat POST."""
    return "".join(
        '<label>%s<textarea name="%s" rows="3" maxlength="%d">%s</textarea></label>'
        % (_e(label), kunci, sf.MAKS_BAGIAN, _e(bagian.get(kunci, "")))
        for kunci, label in sf.PASANGAN
    )


def _tindakan_terbit() -> str:
    return pil(
        "terbit",
        (("0", "Simpan sebagai draf"), ("1", "Terbitkan ke guru tujuan")),
        "1",
        legend="Tindakan",
    )


def tangani_get(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not nd.aktif():
        h._tidak_ada(penangan)
        return True
    try:
        query = h._query(penangan, diizinkan=frozenset({"order_id", "pesan"}))
    except ValueError:
        h._tidak_ada(penangan)
        return True
    order_id = query.get("order_id", "")
    if not order_id:
        h._tidak_ada(penangan)
        return True

    try:
        with js.buka(admin_store.BAWAAN) as kon_j, ks.buka(admin_store.BAWAAN) as kon_k, database.buka() as kon_b:
            draf = st_mod.susun_draf(kon_j, kon_k, kon_b, order_id)
    except admin_store_core.StoreBelumSiap:
        draf = None
    if draf is None:
        h._tidak_ada(penangan)
        return True

    tersimpan = nd.ambil_serah_terima_order(order_id)
    teks_awal = tersimpan["ringkasan_teks"] if tersimpan else draf["draf_teks"]
    bagian_awal = sf.bagian_untuk_form(teks_awal)
    tujuan_awal = tersimpan["guru_tujuan"] if tersimpan else ""
    status_label = tersimpan["status"] if tersimpan else "baru (draf otomatis)"

    try:
        opsi_guru = "".join(
            '<option value="%s"%s>%s</option>'
            % (_e(a["id_akun"]), ' selected' if a["id_akun"] == tujuan_awal else "", _e(a.get("pengguna", "Guru")))
            for a in _guru_aktif()
        )
    except auth.AkunTakTerbaca as galat:
        _tolak_akun_tak_terbaca(penangan, galat)
        return True

    form_html = ""
    if principal.metode == "cookie":
        akun = h._akun_principal(principal)
        sesi = h._wajib_cookie(penangan, principal)
        csrf = h._csrf(akun, sesi)
        tinjauan = admin_security.buat_tinjauan(akun, sesi, AKSI_SIMPAN, {"target_id": order_id})
        form_html = (
            '<form method="post" action="%s" class="admin-form">%s'
            '<label>Guru tujuan<select name="guru_tujuan" required>%s</select></label>'
            '%s'
            '%s'
            '<label>Kata sandi admin<input type="password" name="reauth" autocomplete="current-password" required></label>'
            '<button class="admin-tombol" type="submit">Simpan ringkasan</button></form>'
            % (RUTE, vp._hidden(csrf, tinjauan), opsi_guru, _kolom_bagian(bagian_awal), _tindakan_terbit())
        )
    pesan = "Ringkasan serah terima disimpan." if query.get("pesan") == "simpan" else ""
    banner = ('<section class="admin-kartu"><p><strong>%s</strong></p></section>' % _e(pesan)) if pesan else ""
    isi = banner + (
        '<section class="admin-kartu"><h2>Murid: %s</h2>'
        '<p class="admin-meta">Status: %s · Pesanan: %s</p>%s</section>'
        % (_e(draf["nama"]), _e(status_label), _e(order_id), form_html)
    )
    _kirim(penangan, principal, isi)
    return True


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None or not nd.aktif():
        h._tidak_ada(penangan)
        return True
    try:
        data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD)
        _akun, tinjauan, _tok = h._token_final(penangan, principal, data, AKSI_SIMPAN)
        aksi.wajib_field(data, WAJIB_FORM)
        if not guru_tujuan_sah(data["guru_tujuan"]):
            raise jd.JadwalTidakSah("Guru tujuan harus akun guru yang aktif.")
        isi_bagian = {kunci: data[kunci] for kunci in sf.KUNCI}
        sf.periksa_bagian(isi_bagian)
        order_id = tinjauan["data"]["target_id"]
        with js.buka(admin_store.BAWAAN) as kon_j, ks.buka(admin_store.BAWAAN) as kon_k, database.buka() as kon_b:
            draf = st_mod.susun_draf(kon_j, kon_k, kon_b, order_id)
        if draf is None:
            raise LookupError("Order tidak ditemukan.")
        guru_asal = draf["guru_asal"] or data["guru_tujuan"]
        nd.simpan_serah_terima(
            order_id, draf["siswa_id"], guru_asal, data["guru_tujuan"],
            sf.gabung(isi_bagian), data["terbit"] == "1", principal.id_akun, _kini(),
        )
    except PermissionError:
        h._galat(penangan, 403, "Masuk melalui formulir untuk tindakan ini.")
        return True
    except LookupError:
        h._tidak_ada(penangan)
        return True
    except (jd.JadwalTidakSah, ValueError, KeyError, TypeError) as galat:
        h._galat(penangan, 400, str(galat) or "Isian tidak sah.")
        return True
    except auth.AkunTakTerbaca as galat:
        _tolak_akun_tak_terbaca(penangan, galat)  # sebelum simpan_serah_terima: tidak ada yang tersimpan
        return True
    except (nd.GalatNotifikasi, admin_store_core.StoreBelumSiap, sqlite3.Error, OSError):
        h._galat(penangan, 503, "Layanan serah terima belum siap.")
        return True
    h._redirect(penangan, f"{RUTE}?order_id={order_id}&pesan=simpan")
    return True

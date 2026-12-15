"""Admin memberi atau mencabut akses Mode Lomba gratis untuk satu anak: kartu di tab "Paket & tagihan" (mockup U5).

`POST /admin/siswa/akses-lomba/beri` dan `/cabut`. Gerbang: admin (selain itu 404 rute tak dikenal), sakelar Lomba hidup
(404), lalu CSRF + tinjauan bertanda tangan + sandi admin setiap kali. Anak dan akses yang dicabut hanya dari tinjauan,
tidak pernah dari isian. Alasan tidak masuk URL, log, atau pesan galat; tidak tampil ke anak, orang tua, atau guru.
"""
from __future__ import annotations

import datetime
from typing import Mapping, Optional

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pola
import admin_security
import admin_verifikasi_pages as vp
import contest_gate
import database
import lomba_akses_manual as manual
import lomba_paket_akses as akses
import pesanan_alur
import schema_lomba_paket as sk
from admin_komponen import e
from contest_format import tanggal_panjang

RUTE_BERI = "/admin/siswa/akses-lomba/beri"
RUTE_CABUT = "/admin/siswa/akses-lomba/cabut"
AKSI_BERI = "beri_akses_lomba"
AKSI_CABUT = "cabut_akses_lomba"
F_EVENT = "event"
F_ALASAN = "alasan"
PESAN = {"akses-lomba-diberi": "Akses gratis diberikan. Mode Lomba anak sudah aktif.",
         "akses-lomba-dicabut": "Akses gratis dicabut. Mode Lomba anak sudah berhenti."}
COPY_KONFLIK = "Tidak ada yang diubah: Mode Lomba anak sudah berubah atau eventnya tidak terbuka lagi. Muat ulang halaman anak."
COPY_ISIAN = "Pilih event dan isi alasan (%d-%d karakter). Tidak ada yang diubah." % (sk.ALASAN_MIN, sk.ALASAN_MAKS)
COPY_TANPA_EVENT = "Belum ada event lomba yang terbuka."
KONFIRMASI_CABUT = "Cabut akses gratis ini? Mode Lomba anak berhenti saat itu juga. Riwayat latihannya tetap ada."


def _sampai(event: Mapping) -> str:
    return "" if event["tanggal"] is None else "sampai " + tanggal_panjang(datetime.date.fromisoformat(event["tanggal"]))


def _form_beri(csrf: str, tinjauan: str, event) -> str:
    if not event:
        return '<p class="admin-meta">%s</p>' % e(COPY_TANPA_EVENT)
    pilihan = "".join(
        '<label><input type="radio" name="%s" value="%s" required%s><b>%s</b> <span class="admin-meta">%s</span></label>'
        % (F_EVENT, e(x["id"]), " checked" if i == 0 else "", e(x["nama"]), e(_sampai(x))) for i, x in enumerate(event))
    return ('<form method="post" action="%s">%s<fieldset class="pil-grup"><legend>Event</legend>%s</fieldset>'
            '<label>Alasan (wajib)<input name="%s" required minlength="%d" maxlength="%d" autocomplete="off"></label>%s'
            '<button class="admin-tombol admin-tombol-sekunder" type="submit">Beri akses</button></form>'
            % (RUTE_BERI, vp._hidden(csrf, tinjauan), pilihan, F_ALASAN, sk.ALASAN_MIN, sk.ALASAN_MAKS, vp.SANDI))


def _form_cabut(csrf: str, tinjauan: str) -> str:
    return ('<details class="admin-lipat-kecil"><summary>Cabut akses…</summary><form method="post" action="%s" data-konfirmasi="%s">'
            '%s%s<button class="admin-tombol admin-bahaya" type="submit">Cabut akses</button></form></details>'
            % (RUTE_CABUT, e(KONFIRMASI_CABUT), vp._hidden(csrf, tinjauan), vp.SANDI))


def _baris(catatan: Mapping, nama: Mapping[str, str], cabut: str) -> str:
    oleh = "%s · %s" % (nama.get(catatan["oleh"], "Admin"), admin_pola.tanggal_wib(catatan["dibuat"] + "Z"))
    if catatan["dicabut"]:
        oleh += " · dicabut %s oleh %s" % (admin_pola.tanggal_wib(catatan["dicabut"] + "Z"),
                                           nama.get(catatan["dicabut_oleh"], "Admin"))
    return '<li><b>%s</b> · %s<br><span class="admin-meta">%s</span>%s</li>' % (e(catatan["event"]), e(catatan["alasan"]), e(oleh), cabut)


def kartu(kon, akun_admin: dict, sesi: str, csrf: str, siswa_id: int, pesan: str = "") -> str:
    """Kartu akses Lomba: yang sedang berjalan atau form Beri akses; lalu catatannya, dengan Cabut di tiap akses yang belum dicabut."""
    if not contest_gate.aktif():
        return ""
    import nama_akun
    kini = pesanan_alur.waktu_sekarang()
    berjalan, catatan = next(iter(akses.hak(kon, siswa_id, kini)), None), manual.riwayat(kon, siswa_id)
    terbuka = manual.event_terbuka(kon, kini)
    tinjau = lambda kode, isi: admin_security.buat_tinjauan(akun_admin, sesi, kode, {"siswa_id": siswa_id, **isi})  # noqa: E731
    judul = "Beri akses gratis"
    if berjalan is None:
        isi = _form_beri(csrf, tinjau(AKSI_BERI, {}), terbuka)
    else:
        judul, event = "Mode Lomba", next((x for x in terbuka if x["id"] == berjalan.event_id), {"nama": "Lomba", "tanggal": None})
        gratis = berjalan.oleh.startswith("manual:")
        isi = '<p>%s <b>%s</b> <span class="admin-meta">%s</span></p>' % (
            admin_pola.chip("Akses gratis" if gratis else "Paket lunas", "baik"), e(event["nama"]), e(_sampai(event)))
    kabar = '<p class="admin-kartu admin-catatan" role="status">%s</p>' % e(PESAN[pesan]) if pesan in PESAN else ""
    nama = nama_akun.peta() if catatan else {}
    daftar = '<ul class="admin-akses-lomba">%s</ul>' % "".join(
        _baris(c, nama, "" if c["dicabut"] else _form_cabut(csrf, tinjau(AKSI_CABUT, {"target_id": str(c["id"])})))
        for c in catatan) if catatan else ""
    return kabar + '<section class="admin-kartu" id="akses-lomba"><h2>%s</h2>%s%s</section>' % (e(judul), isi, daftar)


def _id(nilai, label: str) -> int:
    if type(nilai) is str and nilai.isascii() and nilai.isdigit() and len(nilai) <= 18:
        nilai = int(nilai)
    if type(nilai) is not int or nilai < 1:
        raise ValueError(label)
    return nilai


def _jalankan(penangan, principal, jalur: str) -> None:
    beri = jalur == RUTE_BERI
    tinjauan, data = aksi.terima_form(penangan, principal, AKSI_BERI if beri else AKSI_CABUT)
    aksi.wajib_field(data, frozenset({F_EVENT, F_ALASAN}) if beri else frozenset())
    meta, kini = tinjauan["data"], pesanan_alur.waktu_sekarang()
    siswa_id = _id(meta.get("siswa_id"), "anak tidak sah")
    with database.buka() as kon:
        if beri:
            manual.beri(kon, siswa_id, data[F_EVENT], data[F_ALASAN], principal.id_akun, kini)
        else:
            manual.cabut(kon, siswa_id, _id(meta.get("target_id"), "akses tidak sah"), principal.id_akun, kini)
    h._redirect(penangan, "/admin?section=siswa&id=%d&tab=paket&pesan=%s"
                % (siswa_id, "akses-lomba-diberi" if beri else "akses-lomba-dicabut"))


def tangani_post(penangan, jalur: str) -> bool:
    if jalur not in (RUTE_BERI, RUTE_CABUT):
        return False
    principal: Optional[object] = h._principal_admin(penangan)
    if principal is None or not contest_gate.aktif():
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _jalankan(penangan, principal, jalur), copy_konflik=COPY_KONFLIK, copy_isian=COPY_ISIAN)
    return True

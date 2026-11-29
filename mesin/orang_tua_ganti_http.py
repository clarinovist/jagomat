"""GET `/murid/paket/ganti` (C2 g): lembar ganti/jeda lewat admin untuk murid tertaut. Baca-saja, tanpa token.

Urutan gerbang: sakelar PAKET_BELAJAR (mati = tidak dijawab), principal murid dari sesi, siswa dari sesi (kueri
tidak pernah dibaca untuk itu), tirai PIN (tertutup = halaman terkunci tanpa data anak). Kueri hanya dipetakan
ke nilai sah lewat `pilih_dari_kueri`. Tidak ada penulisan DB.

Dipasang di dispatcher murid `web.py` sesudah `kelas_murid_http` dan terdaftar di `AKSES_RUTE_GET`.
"""
from __future__ import annotations

from typing import Optional

import database
import ganti_paket
import kelas_alur_baca as alur_baca
import orang_tua_ganti_pages as ganti
import orang_tua_kartu_les_baca as baca
import paket_belajar_gate
import paket_belajar_katalog as katalog
import pesanan_alur as alur
import pesanan_http
import students
import support_settings
import tirai_aksi
from kontak_http import _alihkan, _baca_form


def _principal(penangan):
    return pesanan_http.principal_murid(penangan)


def _siswa(principal) -> Optional[int]:
    with database.buka() as kon:
        return students.siswa_dari_akun(kon, principal.pengguna)


def _nama_anak(siswa_id: int) -> str:
    with database.buka() as kon:
        return alur_baca.nama_anak(kon, siswa_id)


def _kini() -> str:
    return alur.waktu_sekarang()


def _dukungan_url() -> Optional[str]:
    dukungan = support_settings.baca_publik()
    return None if dukungan is None else dukungan.whatsapp_url


def _tujuan_berlaku(tujuan: Optional[str], les) -> Optional[str]:
    """Ganti ke Mini Class hanya berlaku untuk paket Private; untuk Mini tujuan itu dibuang."""
    if les is not None and tujuan == ganti.TUJUAN_MINI and les.paket_kode != katalog.KODE_PRIVATE:
        return None
    return tujuan


AKSI_CATAT = "ortu_ganti_paket"
TUJUAN_KE_PERMINTAAN = {ganti.TUJUAN_MINI: "mini", ganti.TUJUAN_JEDA: "jeda"}


def _halaman(principal, siswa_id: int, jalur_penuh: str, penangan=None) -> bytes:
    les = baca.baca(principal.id_akun, siswa_id, _kini())
    tujuan, alasan = ganti.pilih_dari_kueri(jalur_penuh)
    tujuan = _tujuan_berlaku(tujuan, les)
    token = permintaan = None
    if ganti_paket.aktif() and penangan is not None:
        permintaan = _terbuka(principal.id_akun, siswa_id)
        token = pesanan_http.buat_token(principal, penangan._ambil_token(), AKSI_CATAT)
    return ganti.halaman(_nama_anak(siswa_id), les, tujuan, alasan, _dukungan_url(), token=token,
                         permintaan=permintaan)


def _terbuka(akun_id: str, siswa_id: int):
    try:
        return ganti_paket.terbuka_anak(akun_id, siswa_id)
    except Exception:  # noqa: BLE001 - status tidak tampil, halaman tetap utuh
        return None


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/murid/paket/ganti` (K-E): catat permintaan lalu 303 ke WhatsApp admin. Sakelar mati = bukan rute (False)."""
    if jalur != ganti.RUTE_GANTI or not paket_belajar_gate.aktif() or not ganti_paket.aktif():
        return False
    principal = _principal(penangan)
    if principal is None:
        return False
    siswa_id = _siswa(principal)
    if siswa_id is None:
        return False
    if tirai_aksi.tertutup(penangan, principal, siswa_id):
        penangan._kirim_privat(ganti.halaman_terkunci(), 403)
        return True
    if not pesanan_http._izinkan(penangan, principal):
        pesanan_http._tolak_laju(penangan)
        return True
    data = _baca_form(penangan)
    if data is None or set(data) != {"token", "tujuan", "alasan"}:
        penangan._tolak_isian()
        return True
    if not pesanan_http.token_sah(principal, penangan._ambil_token(), AKSI_CATAT, data["token"]):
        penangan._tolak_isian(403)
        return True
    les = baca.baca(principal.id_akun, siswa_id, _kini())
    tujuan = _tujuan_berlaku(ganti.pilih_tujuan(data["tujuan"]), les)
    alasan = ganti.pilih_alasan(data["alasan"]) if data["alasan"] else None
    if les is None or tujuan is None or (data["alasan"] and alasan is None):
        penangan._tolak_isian()
        return True
    ganti_paket.catat(principal.id_akun, siswa_id, TUJUAN_KE_PERMINTAAN[tujuan], data["alasan"] or None,
                      alur_baku())
    nomor = _dukungan_url()
    tujuan_url = ganti.tautan_wa(nomor, ganti.pesan_admin(_nama_anak(siswa_id), les.paket_nama, tujuan, alasan)) \
        if nomor else ganti.RUTE_GANTI
    _alihkan(penangan, tujuan_url)
    return True


def alur_baku() -> str:
    import kelas_dasar
    return kelas_dasar.ke_baku(alur.waktu_sekarang())


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    """GET `/murid/paket/ganti`; False bila jalur bukan milik modul, sakelar mati, atau bukan murid tertaut."""
    if jalur != ganti.RUTE_GANTI or not paket_belajar_gate.aktif():
        return False
    principal = _principal(penangan)
    if principal is None:
        return False
    siswa_id = _siswa(principal)
    if siswa_id is None:
        return False
    if tirai_aksi.tertutup(penangan, principal, siswa_id):
        penangan._kirim_privat(ganti.halaman_terkunci())
        return True
    penangan._kirim_privat(_halaman(principal, siswa_id, jalur_penuh, penangan))
    return True

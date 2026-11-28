"""GET `/murid/paket/ganti` (C2 g): lembar ganti/jeda lewat admin untuk murid tertaut. Baca-saja, tanpa token.

Urutan gerbang: sakelar PAKET_BELAJAR (mati = tidak dijawab), principal murid dari sesi, siswa dari sesi (kueri
tidak pernah dibaca untuk itu), tirai PIN (tertutup = halaman terkunci tanpa data anak). Kueri hanya dipetakan
ke nilai sah lewat `pilih_dari_kueri`. Tidak ada penulisan DB.

BELUM TERSAMBUNG: `web.py` belum memanggil `tangani_get` ini dan `AKSES_RUTE_GET` belum punya entri
`/murid/paket/ganti`; sampai itu dipasang, rute ini tidak terjangkau.
"""
from __future__ import annotations

from typing import Optional

import database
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


def _halaman(principal, siswa_id: int, jalur_penuh: str) -> bytes:
    les = baca.baca(principal.id_akun, siswa_id, _kini())
    tujuan, alasan = ganti.pilih_dari_kueri(jalur_penuh)
    tujuan = _tujuan_berlaku(tujuan, les)
    return ganti.halaman(_nama_anak(siswa_id), les, tujuan, alasan, str(siswa_id), _dukungan_url())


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
    penangan._kirim_privat(_halaman(principal, siswa_id, jalur_penuh))
    return True

"""Identitas anak sesi untuk baris "Untuk" di halaman Pembayaran (BACA-SAJA, tanpa tulis).

`siswa_id` selalu dari sesi murid (pemanggil), tidak pernah dari URL/form. Galat baca DB = identitas kosong supaya
halaman bayar tetap tampil (baris "Untuk" saja yang hilang). Kode murid bukan rahasia (K-C) dan tidak memuat kontak.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import database

FORMAT_KELAS = "Kelas %d"


@dataclass(frozen=True)
class Identitas:
    nama: str = ""
    kelas: str = ""
    kode_murid: str = ""


def _label_kelas(kelas) -> str:
    return FORMAT_KELAS % kelas if type(kelas) is int else ""


def baca(siswa_id: int) -> Identitas:
    """Nama, label kelas sekolah, dan kode murid anak; bagian yang tidak terbaca dikosongkan."""
    import cek_status
    import kelas_alur_baca
    import kode_murid
    try:
        with database.buka() as kon:
            return Identitas(kelas_alur_baca.nama_anak(kon, siswa_id) or "",
                             _label_kelas(cek_status.kelas_anak(kon, siswa_id)),
                             kode_murid.ambil(kon, siswa_id) or "")
    except sqlite3.Error:
        return Identitas()

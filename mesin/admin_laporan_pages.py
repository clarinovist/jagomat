"""Renderer murni halaman Laporan (belum ada data): satu keadaan kosong dengan langkah berikutnya.

Halaman ini sengaja belum membaca store apa pun. Fitur yang butuh rekap menambah satu kartu di sini kelak, bukan
membuat dasbor sendiri. Semua teks tetap; tidak ada angka karangan.
"""
from __future__ import annotations

import admin_pola

RUTE = "/admin/laporan"
SECTION = "laporan"
JUDUL = "Laporan"
SUBJUDUL = "Rekap lintas fitur. Fitur yang butuh rekap menambah satu kartu di sini, bukan dasbor sendiri."
JUDUL_KOSONG = "Belum ada laporan"
KALIMAT_KOSONG = "Rekap lintas fitur akan tampil di sini sebagai kartu."


def halaman() -> str:
    """Isi <main> halaman Laporan: satu kartu kosong berisi janji isi, tanpa tombol palsu."""
    return admin_pola.kosong(JUDUL_KOSONG, KALIMAT_KOSONG)

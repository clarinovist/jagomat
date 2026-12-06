"""Papan coret untuk sesi buatan guru non-tugas (latihan dan diagnostik) yang dikerjakan anak.

Modul ini hanya menjawab satu pertanyaan: "sesi ini boleh punya papan coret?". Invariant: pemanggil WAJIB sudah
memastikan sesi itu milik anak yang sedang masuk (`students.sesi_murid`) sebelum memakai jawaban ini.

Sesi cek gratis dan cek ulang tidak pernah boleh berpapan: datanya dijaga ketat dan tidak boleh memuat coretan
anak. Galat basis data dianggap False (fail-closed): papan tidak tampil dan coretan tidak disimpan.

Keputusan Pemilik 7 Des 2026 (1A): papan HANYA untuk sesi buatan guru/pengelola. Saat ini setiap baris `sesi` selain cek
gratis/cek ulang dibuat dari alat guru/admin, jadi pengecualian di bawah setara dengan daftar putih itu. Test
`test_pembuat_sesi_terdaftar` mengunci daftar modul pembuat sesi: pembuat baru (terutama dari sisi anak) wajib
ditinjau di sini dulu.
"""
import sqlite3

import cek_ulang

TABEL_CEK_GRATIS = "cek_gratis"


def boleh_papan(kon, sesi_id: int) -> bool:
    """True bila sesi ini bukan sesi cek gratis dan bukan sesi cek ulang. Galat basis data = False."""
    try:
        return not _sesi_cek_gratis(kon, sesi_id) and not cek_ulang.adalah_sesi(kon, sesi_id)
    except sqlite3.Error:
        return False


def _sesi_cek_gratis(kon, sesi_id: int) -> bool:
    """Sesi ini punya baris cek gratis. Tabel yang belum ada berarti belum ada cek gratis."""
    if not _ada_tabel(kon, TABEL_CEK_GRATIS):
        return False
    return kon.execute("SELECT 1 FROM cek_gratis WHERE sesi_id = ?", (sesi_id,)).fetchone() is not None


def _ada_tabel(kon, nama: str) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None

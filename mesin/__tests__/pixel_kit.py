"""Pembantu tes Meta Pixel: isi ID lewat penyimpanan nyata (`pengaturan_les`) di DB sementara. Bukan berkas tes.

Selalu menulis ke `database.BAWAAN` yang sedang dipasang (conftest atau ServerUji), jadi panggil sesudah fixture server.
"""
import database
import meta_pixel_atur
import pantauan_asal
import pengaturan_les

PIXEL = "123456789012345"
OLEH = "admin-sintetis"
KINI = "2026-12-31T00:00:00"


def pasang_pixel(nilai: str = PIXEL) -> bool:
    """Simpan lewat jalur yang sama dengan halaman admin; kosong = matikan."""
    with database.buka() as kon:
        return meta_pixel_atur.simpan(kon, nilai, meta_pixel_atur.keadaan(kon).revisi, OLEH, KINI)


def tanam_mentah(nilai: str) -> None:
    """Baris buatan tangan yang tidak lewat validasi simpan."""
    with database.buka() as kon:
        kon.execute(pengaturan_les.DDL)
        kon.execute("INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES (?, ?, ?, ?)",
                    (meta_pixel_atur.KUNCI, nilai, KINI, OLEH))


def baris_pixel() -> list:
    """Nilai tersimpan untuk kunci Pixel, urut lama ke baru."""
    with database.buka() as kon:
        if kon.execute("SELECT 1 FROM sqlite_master WHERE name = 'pengaturan_les'").fetchone() is None:
            return []
        return [baris[0] for baris in kon.execute(
            "SELECT nilai FROM pengaturan_les WHERE kunci = ? ORDER BY id", (meta_pixel_atur.KUNCI,))]


def catat_asal_iklan(id_akun: str, sumber: str = "iklan") -> None:
    """Catat asal pendaftaran untuk akun yang dibuat tanpa lewat /daftar."""
    assert pantauan_asal.simpan(id_akun, None, sumber, KINI)

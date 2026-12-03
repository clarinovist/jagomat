"""Metrik huruf Helvetica untuk PDF Peta Kemampuan (F6): lebar glif WinAnsi dan teks aman untuk operator Tj.

Lebar diambil dari AFM standar Helvetica dan Helvetica-Bold (per 1000 em) untuk ASCII 32..126. Karakter cp1252 di luar
ASCII memakai tabel kecil; karakter lain memakai lebar cadangan. Karakter di luar cp1252 tidak punya glif, jadi `aman` menggantinya dengan tanda tanya.
"""
from __future__ import annotations

KODE_AWAL = 32
KODE_AKHIR = 126


def _deret(teks: str) -> tuple:
    return tuple(int(angka) for angka in teks.split())


LEBAR_BIASA = _deret(
    "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 "
    "556 556 556 556 556 556 556 556 556 556 "
    "278 278 584 584 584 556 1015 "
    "667 667 722 722 667 611 778 722 278 500 667 556 833 "
    "722 778 667 778 722 667 611 722 667 944 667 667 611 "
    "278 278 278 469 556 333 "
    "556 556 500 556 556 278 556 556 222 222 500 222 833 "
    "556 556 556 556 333 500 278 556 500 722 500 500 500 "
    "334 260 334 584"
)
LEBAR_TEBAL = _deret(
    "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 "
    "556 556 556 556 556 556 556 556 556 556 "
    "333 333 584 584 584 611 975 "
    "722 722 722 722 667 611 778 722 278 556 722 611 833 "
    "722 778 667 778 722 667 611 722 667 944 667 667 611 "
    "333 278 333 584 556 333 "
    "556 611 556 611 556 333 611 611 278 278 556 278 889 "
    "611 611 611 611 389 556 333 611 556 778 556 556 500 "
    "389 280 389 584"
)
LEBAR_LUAR = {
    chr(0xB7): 278, chr(0x2013): 556, chr(0x2014): 1000, chr(0x2026): 1000,
    chr(0x2018): 222, chr(0x2019): 222, chr(0x201C): 333, chr(0x201D): 333,
    chr(0xD7): 584, chr(0xF7): 584,
}
LEBAR_CADANGAN = (556, 611)  # biasa, tebal


def lebar_teks(teks, ukuran: float, tebal: bool = False) -> float:
    """Lebar teks dalam titik; karakter di luar ASCII memakai tabel kecil atau lebar cadangan."""
    tabel = LEBAR_TEBAL if tebal else LEBAR_BIASA
    total = 0
    for huruf in str(teks):
        kode = ord(huruf)
        if KODE_AWAL <= kode <= KODE_AKHIR:
            total += tabel[kode - KODE_AWAL]
        else:
            total += LEBAR_LUAR.get(huruf, LEBAR_CADANGAN[1 if tebal else 0])
    return total * ukuran / 1000.0


def aman(teks) -> str:
    """Teks untuk operator Tj (cp1252): baris baru jadi spasi, luar cp1252 jadi '?', kurung dan garis miring di-escape."""
    bersih = str(teks).replace("\r", " ").replace("\n", " ").encode("cp1252", "replace").decode("cp1252")
    return bersih.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

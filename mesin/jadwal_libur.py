"""Penanda libur nasional bertanggal tetap untuk jadwal Mini Class (hanya penanda, tidak memblokir).

Libur yang tanggalnya bergeser tiap tahun (Idulfitri, Waisak, dst.) tidak ada datanya di aplikasi, jadi tidak
ditandai: admin tetap perlu mencocokkan kalender. Tanpa DB/HTTP.
"""
from __future__ import annotations

from datetime import date
from typing import Optional

# (bulan, hari, nama)
LIBUR_TETAP = (
    (1, 1, "Tahun Baru"),
    (5, 1, "Hari Buruh"),
    (6, 1, "Hari Lahir Pancasila"),
    (8, 17, "Hari Kemerdekaan"),
    (12, 25, "Hari Natal"),
)
COPY_LIBUR = "Libur nasional · cek ulang"
COPY_LIBUR_CATATAN = "Hanya libur bertanggal tetap yang ditandai; libur yang bergeser tiap tahun perlu dicek di kalender."


def nama_libur(tanggal_iso) -> Optional[str]:
    """Nama libur tetap untuk tanggal `YYYY-MM-DD`; None bila bukan libur atau tanggal tidak terbaca."""
    if type(tanggal_iso) is not str:
        return None
    try:
        tanggal = date.fromisoformat(tanggal_iso)
    except ValueError:
        return None
    for bulan, hari, nama in LIBUR_TETAP:
        if (tanggal.month, tanggal.day) == (bulan, hari):
            return nama
    return None


def atribut_data() -> str:
    """`MM-DD=Nama;...` untuk atribut `data-libur-tetap` (satu sumber dengan pratinjau JS)."""
    return ";".join("%02d-%02d=%s" % (bulan, hari, nama) for bulan, hari, nama in LIBUR_TETAP)

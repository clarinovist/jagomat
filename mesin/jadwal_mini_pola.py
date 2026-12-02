"""Pola dua hari kelompok Mini Class: validasi hari dan delapan tanggal pertemuan (murni, tanpa DB/HTTP).

Pertemuan bergantian pada dua hari pilihan, urut kalender, mulai dari tanggal mulai (yang harus jatuh pada salah satu
hari itu). Pola Selasa+Jumat dari hari Selasa sama persis dengan offset lama `jd.delapan_pertemuan` (0, 3, 7, 10, ...).
Berbeda dengan Private, hari boleh Senin sampai Minggu dan jam bebas (Mini tidak dibatasi daftar jam).
"""
from __future__ import annotations

from typing import Tuple

import jadwal_dasar as jd
import jadwal_private_pola_aturan as aturan

NAMA_HARI = aturan.NAMA_HARI
PESAN_HARI = "Pilih dua hari pertemuan yang berbeda."
HARI_MIN, HARI_MAKS = 0, 6


def periksa_hari(hari1, hari2) -> Tuple[int, int]:
    """Dua hari berbeda (0=Senin..6=Minggu), keluar terurut naik. Selain itu JadwalTidakSah."""
    for nilai in (hari1, hari2):
        if type(nilai) is not int or not HARI_MIN <= nilai <= HARI_MAKS:
            raise jd.JadwalTidakSah(PESAN_HARI)
    if hari1 == hari2:
        raise jd.JadwalTidakSah(PESAN_HARI)
    return (hari1, hari2) if hari1 < hari2 else (hari2, hari1)


def rencana(tanggal: str, jam: str, hari1, hari2, kini_baku: str) -> Tuple[str, ...]:
    """Waktu baku UTC delapan pertemuan. Tanggal/jam tidak sah, sudah lewat, atau tidak jatuh pada hari pola = JadwalTidakSah."""
    hari_a, hari_b = periksa_hari(hari1, hari2)
    return aturan.rencana_pertemuan(tanggal, jam, hari_a, hari_b, kini_baku)


def teks_hari(hari1: int, hari2: int) -> str:
    return "%s & %s" % (NAMA_HARI[hari1], NAMA_HARI[hari2])

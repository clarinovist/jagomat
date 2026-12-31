"""Jatah harian email orang tua (24 jam bergulir). Murni kecuali membaca env.

Bawaan mengikuti kuota gratis Resend (100 per hari, disisakan 10). Sesudah naik paket cukup setel `SUREL_BATAS_HARIAN`.
Konfirmasi dan tautan ganti sandi masing-masing dibatasi sepertiga, supaya banjir permintaan dari publik selalu
menyisakan jatah untuk kabar tagihan dan jadwal.
"""
from __future__ import annotations

import os
import re

ENV_BATAS = "SUREL_BATAS_HARIAN"
BATAS_BAWAAN = 90
BATAS_MAKS = 50000
PEMBAGI_JATAH_PUBLIK = 3
_POLA_ANGKA = re.compile(r"[1-9][0-9]{0,5}")


def harian() -> int:
    """Batas semua email per 24 jam; env kosong, bukan angka, atau di luar batas = bawaan."""
    teks = os.environ.get(ENV_BATAS, "").strip()
    if _POLA_ANGKA.fullmatch(teks) is None or int(teks) > BATAS_MAKS:
        return BATAS_BAWAAN
    return int(teks)


def konfirmasi() -> int:
    """Bagian dari `harian()` untuk email konfirmasi."""
    return max(1, harian() // PEMBAGI_JATAH_PUBLIK)


def sandi() -> int:
    """Bagian dari `harian()` untuk tautan ganti sandi."""
    return max(1, harian() // PEMBAGI_JATAH_PUBLIK)

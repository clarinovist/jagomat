"""Penulisan jam pada soal "Pukul berapa ...?": "5.33", "05:33", dan "pukul 05.33" adalah jam yang sama.

Hanya berlaku bila kalimat soalnya memang menanyakan pukul; di soal lain titik tetap desimal atau ribuan. Menit wajib
dua angka: "5.3" bisa berarti 5.03 atau 5.30, jadi tidak ditebak. Jam tanpa menit berarti tepat jam itu ("7" = "7.00").
Menit di atas 59 tetap dibaca, karena kesalahan khas seperti "14.70" harus dikenali apa adanya. Fungsi murni.
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

_POLA_TANYA = re.compile(r"\bpukul berapa\b", re.IGNORECASE)
_POLA_JAM = re.compile(r"(?:(?:pukul|jam)\s+)?([0-9]{1,2})(?:\s*[.:,]\s*([0-9]{2}))?", re.IGNORECASE)


def _baca(tulisan: str) -> Optional[Tuple[int, int]]:
    cocok = _POLA_JAM.fullmatch(tulisan.strip())
    return None if cocok is None else (int(cocok.group(1)), int(cocok.group(2) or 0))


def sama_jam(a: str, b: str, teks_soal: str) -> bool:
    """True bila soal menanyakan pukul dan `a` dan `b` menunjuk jam yang sama; False = pakai aturan biasa."""
    if not _POLA_TANYA.search(teks_soal):
        return False
    jam = _baca(a)
    return jam is not None and jam == _baca(b)

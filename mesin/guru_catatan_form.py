"""Pembaca isian form pertemuan guru: urlencoded, kunci tunggal, dengan batas khusus catatan sesi.

Pembaca umum (`kontak_http._baca_form`) tidak diubah. Batas di sini dihitung untuk kasus terburuk Mini lima anak:
catatan 1000 karakter per anak dan per kelompok, materi 2000 karakter, dan karakter UTF-8 sampai empat byte yang
menjadi dua belas karakter urlencoded. Panjang tiap isian tetap diperiksa setelah dekode (`guru_catatan_aturan`).
"""

from __future__ import annotations

import urllib.parse
from typing import Dict, Optional

BATAS_TUBUH = 131072
BATAS_KOLOM = 64
_TIPE_FORM = "application/x-www-form-urlencoded"


def baca_isian(penangan) -> Optional[Dict[str, str]]:
    """Isian sebagai pemetaan kunci -> nilai tunggal; None bila tidak sah (tipe, ukuran, kunci ganda, atau kosong-rusak)."""
    tubuh = penangan._baca_tubuh(BATAS_TUBUH)
    if tubuh is None or penangan.headers.get_content_type() != _TIPE_FORM:
        return None
    try:
        pasangan = urllib.parse.parse_qs(
            tubuh.decode("utf-8", "strict"), keep_blank_values=True,
            strict_parsing=bool(tubuh), max_num_fields=BATAS_KOLOM,
        )
    except (UnicodeDecodeError, ValueError):
        return None
    if any(len(nilai) != 1 for nilai in pasangan.values()):
        return None
    return {kunci: nilai[0] for kunci, nilai in pasangan.items()}

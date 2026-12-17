"""Pembacaan sakelar `ortu_bantu_ai_aktif` untuk semua permukaan tombol salin pertanyaan untuk AI.

Dipakai halaman orang tua (`orang_tua_http`) dan hasil Latihan Lomba anak (`contest_http`): satu tombol pemadam,
satu aturan gagal-aman. Hanya SELECT lewat koneksi pemanggil; galat baca = mati (tombol tambahan tidak boleh
menjatuhkan halaman).
"""
from __future__ import annotations

import logging

import orang_tua_bantu_ai as BA
import pengaturan_les

_log = logging.getLogger(__name__)


def aktif(kon) -> bool:
    """Sakelar `ortu_bantu_ai_aktif` (bawaan mati) dibaca dari koneksi yang sama, hanya SELECT. Galat baca = mati."""
    try:
        return pengaturan_les.semua(kon)[BA.KUNCI_SAKELAR] is True
    except Exception as galat:  # noqa: BLE001 - tombol tambahan: galat baca tidak boleh menjatuhkan halaman
        _log.warning("tombol Bantu jelaskan dilewati: %s", type(galat).__name__)
        return False

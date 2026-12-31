"""Langkah singkat pembahasan Tryout TKA: satu langkah satu baris, format wajib yang disetujui Pemilik 31 Des 2026.

Ditulis tangan di `tka_langkah_<n>` (bukan hasil impor), terpisah dari `tka_data_<n>` supaya impor ulang soal tidak
menghapusnya. Tiap modul memuat `SIDIK` tryout yang dipakai saat langkahnya ditulis: bila soal, kunci, atau pembahasan
sumber berubah, sidiknya beda dan langkah lama tidak dipakai (halaman kembali ke teks `bahas`) sampai ditulis ulang.
Langkah sengaja tidak ikut dihitung di `tka_soal.sidik`, supaya jawaban yang tersimpan di HP anak tidak hilang.

Isi `LANGKAH[no]`:
- "pg": pasangan (keterangan 2-5 kata, hitungan), paling banyak `LANGKAH_MAKS`;
- "banyak"/"bs": satu hitungan singkat per pilihan/pernyataan, urut seperti `opsi`.
"""
from __future__ import annotations

import importlib
import logging
from typing import Optional

_log = logging.getLogger(__name__)

LANGKAH_MAKS = 4


def _teks_sah(nilai) -> bool:
    return isinstance(nilai, str) and bool(nilai.strip())


def _pasangan_sah(nilai) -> bool:
    return isinstance(nilai, tuple) and len(nilai) == 2 and all(_teks_sah(n) for n in nilai)


def cocok(soal, isi) -> bool:
    """Susunan `isi` sesuai bentuk soalnya."""
    if not isinstance(isi, tuple):
        return False
    if soal.bentuk == "pg":
        return 1 <= len(isi) <= LANGKAH_MAKS and all(_pasangan_sah(p) for p in isi)
    return len(isi) == len(soal.opsi) and all(_teks_sah(t) for t in isi)


def _modul(nomor: int):
    nama = "tka_langkah_%d" % nomor
    try:
        return importlib.import_module(nama)
    except Exception as galat:  # batas modul data: berkas rusak tidak boleh menjatuhkan pembahasan
        _log.error("langkah tryout %d gagal dimuat: %s", nomor, type(galat).__name__)
        return None


def _satu(nomor: int, soal, isi) -> Optional[list]:
    if not cocok(soal, isi):
        _log.error("langkah tryout %d soal %d tidak sah", nomor, soal.no)
        return None
    return [list(p) for p in isi] if soal.bentuk == "pg" else list(isi)


def untuk(nomor: int, soal: tuple, sidik: str) -> list:
    """Langkah per soal, urut nomor; None untuk soal yang langkahnya tidak ada, tidak sah, atau dari soal versi lain."""
    modul = _modul(nomor)
    if modul is None or getattr(modul, "SIDIK", None) != sidik:
        return [None] * len(soal)
    return [_satu(nomor, s, modul.LANGKAH.get(s.no)) for s in soal]

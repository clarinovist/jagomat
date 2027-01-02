"""Keterangan "Yang keliru" per pilihan salah Tryout TKA: satu keterangan pendek dan satu hitungan.

Data ditulis di `tka_keliru_<n>` (`SIDIK` dan `KELIRU = {no: {indeks_opsi: (keterangan, hitungan)}}`), terikat sidik soal
seperti `tka_langkah`: soal direvisi = keterangan lama tidak dipakai. Entri hanya sah untuk pilihan yang BUKAN kunci
(benar/salah: pernyataan yang salah). Seperti langkah, isinya tidak ikut `tka_soal.sidik` dan hanya keluar lewat kunci.
"""
from __future__ import annotations

import importlib
import logging
from typing import Optional

import tka_langkah

_log = logging.getLogger(__name__)


def _indeks_sah(soal, indeks) -> bool:
    return type(indeks) is int and 0 <= indeks < len(soal.opsi) and indeks not in soal.kunci


def cocok(soal, isi) -> bool:
    """Semua entri `isi` menunjuk pilihan salah soal itu dan berbentuk (keterangan, hitungan)."""
    return (isinstance(isi, dict) and bool(isi)
            and all(_indeks_sah(soal, indeks) and tka_langkah.pasangan_sah(p) for indeks, p in isi.items()))


def _modul(nomor: int):
    nama = "tka_keliru_%d" % nomor
    try:
        return importlib.import_module(nama)
    except ModuleNotFoundError as galat:
        if galat.name != nama:
            _log.error("keliru tryout %d gagal dimuat: modul lain tidak ditemukan", nomor)
        return None
    except Exception as galat:  # batas modul data: berkas rusak tidak boleh menjatuhkan pembahasan
        _log.error("keliru tryout %d gagal dimuat: %s", nomor, type(galat).__name__)
        return None


def _satu(nomor: int, soal, isi) -> Optional[dict]:
    if isi is None:  # tidak semua soal punya keterangan
        return None
    if not cocok(soal, isi):
        _log.error("keliru tryout %d soal %d tidak sah", nomor, soal.no)
        return None
    return {str(indeks): list(p) for indeks, p in sorted(isi.items())}


def untuk(nomor: int, soal: tuple, sidik: str) -> list:
    """Per soal, urut nomor: {"indeks": [keterangan, hitungan]} atau None bila tidak ada, tidak sah, atau versi lain."""
    modul = _modul(nomor)
    keliru = getattr(modul, "KELIRU", None)
    if not isinstance(keliru, dict) or getattr(modul, "SIDIK", None) != sidik:
        return [None] * len(soal)
    return [_satu(nomor, s, keliru.get(s.no)) for s in soal]

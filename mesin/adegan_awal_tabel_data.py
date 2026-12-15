"""Validator sub-adegan `tabel` (adegan_awal v1): tabel dua kolom, nama kategori dan bilangannya.

Dipakai soal cek kelas 1-2 yang datanya tertulis sebagai tabel dalam kalimat. Descriptor hanya memuat
judul kolom, nama baris, dan bilangan tiap baris (fakta tabel); pertanyaan dan jawaban tidak ikut.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from adegan_awal_data import _bilangan_bulat, _field_tepat, _nama_sah, _nama_unik

BARIS_MIN, BARIS_MAKS = 2, 4
NILAI_MIN, NILAI_MAKS = 0, 100
_FIELD = {"adegan", "kepala", "baris"}
_FIELD_BARIS = {"nama", "nilai"}
KOLOM = 2


def validasi_tabel(data: Mapping[str, Any]) -> None:
    _field_tepat(data, _FIELD, "adegan_awal/tabel")
    kepala, baris = data["kepala"], data["baris"]
    if not isinstance(kepala, (list, tuple)) or len(kepala) != KOLOM:
        raise ValueError(f"kepala tabel wajib {KOLOM} judul kolom")
    for judul in kepala:
        _nama_sah(judul)
    if not isinstance(baris, (list, tuple)) or not BARIS_MIN <= len(baris) <= BARIS_MAKS:
        raise ValueError(f"tabel wajib memiliki {BARIS_MIN}..{BARIS_MAKS} baris")
    nama = []
    for indeks, isi in enumerate(baris):
        if not isinstance(isi, Mapping):
            raise ValueError(f"baris[{indeks}] wajib berupa mapping")
        _field_tepat(isi, _FIELD_BARIS, f"baris[{indeks}]")
        nama.append(_nama_sah(isi["nama"]))
        _bilangan_bulat(isi["nilai"], f"baris[{indeks}].nilai", NILAI_MIN, NILAI_MAKS)
    _nama_unik(tuple(nama))

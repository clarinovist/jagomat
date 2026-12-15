"""Validator enam sub-adegan gambar soal cek kelas 1-2 (adegan_awal v1; keputusan Pemilik 15 Des 2026).

`banding_satuan` (benda diukur dengan klip atau ditimbang dengan kelereng), `deret_benda` (benda berjajar
dari kiri ke kanan), `pola` (barisan bangun, ikon, atau warna yang berulang), `penggaris` (benda di atas
penggaris cm), `pita_potong` (pita yang dipotong-potong), dan `susun_bangun` (satu bangun dari beberapa
keping). Descriptor hanya memuat fakta gambar dari allow-list; pertanyaan dan jawaban tidak ikut.
Dipanggil lewat `adegan_awal_data.validasi_adegan_awal` (impor malas agar tidak melingkar).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import bentuk_katalog as K
from adegan_awal_data import IKON_DIDUKUNG, _bilangan_bulat, _field_tepat, _nama_sah, _nama_unik

SATUAN_BANDING = ("klip", "kelereng")
BANDING_BARIS_MIN, BANDING_BARIS_MAKS = 2, 4
BANDING_MIN, BANDING_MAKS = 1, 15
BENDA_MIN, BENDA_MAKS = 3, 4
JENIS_POLA = ("bangun", "ikon", "warna")
WARNA_CEK = ("merah", "biru", "hijau", "kuning", "ungu", "putih")
POLA_MIN, POLA_MAKS = 4, 11
POLA_SEBARIS = 6  # kotak (suku + kotak tanya) paling banyak dalam satu baris gambar


def kolom_pola(banyak_suku: int) -> int:
    """Kotak per baris: satu baris bila muat, selain itu dua baris yang seimbang (baris atas lebih panjang)."""
    kotak = banyak_suku + 1
    return kotak if kotak <= POLA_SEBARIS else -(-kotak // 2)
PENGGARIS_MAKS = 30
PITA_MIN, PITA_MAKS = 2, 6
POTONG_MIN, POTONG_MAKS = 2, 4
CM_MIN, CM_MAKS, CM_TOTAL_MAKS = 1, 10, 20
SUSUNAN = ("persegi_dua_segitiga", "persegi_empat_segitiga", "persegi_panjang_dua_persegi",
           "persegi_panjang_dua_segitiga")


def _daftar(nilai: Any, nama: str, minimum: int, maksimum: int) -> list:
    if not isinstance(nilai, (list, tuple)) or not minimum <= len(nilai) <= maksimum:
        raise ValueError(f"{nama} wajib daftar berisi {minimum}..{maksimum} butir")
    return list(nilai)


def _mapping(isi: Any, field: set, nama: str) -> Mapping:
    if not isinstance(isi, Mapping):
        raise ValueError(f"{nama} wajib berupa mapping")
    _field_tepat(isi, field, nama)
    return isi


def _pilihan(nilai: Any, pilihan: tuple, nama: str) -> str:
    if type(nilai) is not str or nilai not in pilihan:
        raise ValueError(f"{nama} tidak ada di allow-list: {nilai!r}")
    return nilai


def validasi_banding_satuan(data: Mapping[str, Any]) -> None:
    _field_tepat(data, {"adegan", "satuan", "baris"}, "adegan_awal/banding_satuan")
    _pilihan(data["satuan"], SATUAN_BANDING, "satuan banding")
    nama = []
    for i, isi in enumerate(_daftar(data["baris"], "baris banding", BANDING_BARIS_MIN, BANDING_BARIS_MAKS)):
        _mapping(isi, {"nama", "jumlah"}, f"baris[{i}]")
        nama.append(_nama_sah(isi["nama"]))
        _bilangan_bulat(isi["jumlah"], f"baris[{i}].jumlah", BANDING_MIN, BANDING_MAKS)
    _nama_unik(tuple(nama))


def validasi_deret_benda(data: Mapping[str, Any]) -> None:
    _field_tepat(data, {"adegan", "benda"}, "adegan_awal/deret_benda")
    nama = []
    for i, isi in enumerate(_daftar(data["benda"], "benda", BENDA_MIN, BENDA_MAKS)):
        _mapping(isi, {"nama", "ikon"}, f"benda[{i}]")
        nama.append(_nama_sah(isi["nama"]))
        _pilihan(isi["ikon"], IKON_DIDUKUNG, "ikon benda")
    _nama_unik(tuple(nama))


def validasi_pola(data: Mapping[str, Any]) -> None:
    _field_tepat(data, {"adegan", "jenis", "suku"}, "adegan_awal/pola")
    jenis = _pilihan(data["jenis"], JENIS_POLA, "jenis pola")
    pilihan = {"bangun": K.DATAR, "ikon": IKON_DIDUKUNG, "warna": WARNA_CEK}[jenis]
    for suku in _daftar(data["suku"], "suku pola", POLA_MIN, POLA_MAKS):
        _pilihan(suku, pilihan, f"suku pola {jenis}")


def validasi_penggaris(data: Mapping[str, Any]) -> None:
    _field_tepat(data, {"adegan", "awal", "akhir"}, "adegan_awal/penggaris")
    awal = _bilangan_bulat(data["awal"], "awal", 0, PENGGARIS_MAKS - 1)
    _bilangan_bulat(data["akhir"], "akhir", awal + 1, PENGGARIS_MAKS)


def validasi_pita_potong(data: Mapping[str, Any]) -> None:
    _field_tepat(data, {"adegan", "pita"}, "adegan_awal/pita_potong")
    warna = []
    for i, isi in enumerate(_daftar(data["pita"], "pita", PITA_MIN, PITA_MAKS)):
        _mapping(isi, {"warna", "potong"}, f"pita[{i}]")
        warna.append(_pilihan(isi["warna"], WARNA_CEK, "warna pita"))
        potong = _daftar(isi["potong"], f"pita[{i}].potong", POTONG_MIN, POTONG_MAKS)
        for cm in potong:
            _bilangan_bulat(cm, f"pita[{i}].potong", CM_MIN, CM_MAKS)
        if sum(potong) > CM_TOTAL_MAKS:
            raise ValueError(f"panjang pita[{i}] melebihi {CM_TOTAL_MAKS} cm")
    if len(set(warna)) != len(warna):
        raise ValueError("warna pita tidak boleh duplikat")


def validasi_susun_bangun(data: Mapping[str, Any]) -> None:
    _field_tepat(data, {"adegan", "susunan"}, "adegan_awal/susun_bangun")
    _pilihan(data["susunan"], SUSUNAN, "susunan bangun")


VALIDATOR = {
    "banding_satuan": validasi_banding_satuan,
    "deret_benda": validasi_deret_benda,
    "pola": validasi_pola,
    "penggaris": validasi_penggaris,
    "pita_potong": validasi_pita_potong,
    "susun_bangun": validasi_susun_bangun,
}

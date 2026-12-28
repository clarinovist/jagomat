"""Pembahasan 13 jenis soal memakai angka soalnya sendiri dan berakhir di kunci (28 Des 2026).

Setiap "ruas = ruas" di pembahasan dihitung ulang di sini, jadi langkah yang salah hitung ikut tertangkap.
"""
from __future__ import annotations

import re

import pytest

import topics
from generator import buat_soal
from topic_solid_geometry import kubus_dicat

JENIS = (
    "aturan_kali", "aturan_tambah", "debit", "inklusi_eksklusi_2", "kecepatan_jarak_waktu", "kombinasi_pilih",
    "kubus_dicat", "luas_arsiran", "permutasi_blok", "permutasi_urutan", "soal_uang", "susun_bilangan_syarat",
    "volume_kubus_balok",
)
SEED = range(1, 41)
_RUAS = r"\d+(?:/\d+)?(?: [×:+−] \d+(?:/\d+)?)*"
_PERSAMAAN = re.compile(r"(?<![×+−] )(?<!\d : )(?<![\d/])(%s) = (\d+)(?![\d/])" % _RUAS)


def _nilai(ruas: str) -> float:
    aman = ruas.replace("×", "*").replace(":", "/").replace("−", "-")
    assert re.fullmatch(r"[\d+*/\- ]+", aman)
    return eval(aman, {"__builtins__": {}})  # noqa: S307 - hanya angka dan operator hitung


def _contoh():
    for topik_id in topics.daftar_topik():
        for jenis in sorted(set(JENIS) & set(topics.ambil(topik_id).templates)):
            for level in topics.ambil(topik_id).komposisi:
                yield topik_id, jenis, level


@pytest.mark.parametrize("topik_id,jenis,level", sorted(set(_contoh())))
def test_langkah_memuat_hitungan_benar_sampai_kunci(topik_id, jenis, level):
    diuji = 0
    for seed in SEED:
        soal = buat_soal(jenis, seed, level, topik_id)
        diuji += 1
        persamaan = _PERSAMAAN.findall(soal.pembahasan)
        assert persamaan, (soal.teks, soal.pembahasan)
        for ruas, hasil in persamaan:
            assert _nilai(ruas) == pytest.approx(int(hasil)), soal.pembahasan
        assert re.findall(r"\d+", soal.pembahasan)[-1] == soal.kunci, (soal.teks, soal.pembahasan)
    assert diuji == len(SEED)


def test_semua_jenis_benar_benar_diuji():
    assert {jenis for _, jenis, _ in _contoh()} == set(JENIS)


@pytest.mark.parametrize("tanya", ["tiga_sisi", "dua_sisi", "satu_sisi", "nol_sisi"])
def test_kubus_dicat_membedakan_satu_kubus_dan_beberapa_kubus(tanya):
    satu = kubus_dicat(5, tanya)
    banyak = kubus_dicat(5, tanya + "_kali", 3)
    assert "Ada 3 kubus" in banyak.pembahasan
    assert "Ada 3 kubus" not in satu.pembahasan
    assert satu.pembahasan.rstrip(".") in banyak.pembahasan

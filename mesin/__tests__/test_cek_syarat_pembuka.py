"""Batas angka soal pembuka cek kemampuan (keputusan Pemilik 15 Des 2026).

Soal nomor 1 kelas 3 dan 4 (perkalian) dan nomor 2 kelas 2 (pecahan setengah) adalah tingkat 1, jadi
angkanya dibatasi khusus di paket cek. Latihan biasa tetap memakai sampler asli. Data sintetis saja.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import blueprint_versions  # noqa: E402
import cek_materi  # noqa: E402
import cek_sesi_blueprint  # noqa: E402
import topics  # noqa: E402
import topic_cek_blueprint  # noqa: E402,F401
from choice_generation import buat_lembar_pilihan  # noqa: E402

JUMLAH_SEED = 300


@pytest.fixture(autouse=True)
def hidup(monkeypatch):
    for nama in (blueprint_versions.NAMA_SAKELAR, "OSN_BILANGAN_SEKOLAH", "OSN_MATERI_DASAR", "OSN_DASAR_LENGKAP"):
        monkeypatch.setenv(nama, "1")


def _pembuka(kelas, template_id):
    paket, _id, level = cek_sesi_blueprint.paket_blueprint(kelas)
    nomor = cek_materi.urutan_template(kelas).index(template_id)
    for seed in range(JUMLAH_SEED):
        lembar = buat_lembar_pilihan(seed, level=level, topik=paket)
        assert tuple(s.template_id for s in lembar.soal) == cek_materi.urutan_template(kelas), seed
        yield seed, lembar.soal[nomor]


@pytest.mark.parametrize("kelas, maks_a, maks_b", [(3, 25, 6), (4, 40, 9)])
def test_perkalian_pembuka_cek_memakai_angka_kecil(kelas, maks_a, maks_b):
    pasangan = set()
    for seed, soal in _pembuka(kelas, "perkalian_dasar"):
        a, b = soal.parameter["a"], soal.parameter["b"]
        assert a <= maks_a and b <= maks_b, (kelas, seed, a, b)
        assert soal.kunci == str(a * b), (kelas, seed)
        pasangan.add((a, b))
    assert len(pasangan) >= 30, len(pasangan)  # tetap beragam, bukan segelintir soal


def test_pecahan_pembuka_kelas_2_hanya_satu_langkah():
    varian = set()
    for seed, soal in _pembuka(2, "pecahan_setengah"):
        assert soal.parameter["varian"] != "sisa", seed
        varian.add(soal.parameter["varian"])
    assert varian == {"separuh", "seperempat", "potong_sama"}


def test_batas_pembuka_hanya_di_paket_cek_dan_per_kelas():
    # Latihan biasa: sampler asli tetap menghasilkan angka besar dan varian sisa.
    kali = topics.gabungan(list(cek_materi.pemilik_topik(3))).parameter_untuk
    besar = [kali("perkalian_dasar", random.Random(s), "P3") for s in range(200)]
    assert any(p["a"] > 25 or p["b"] > 6 for p in besar)
    awal = topics.gabungan(list(cek_materi.pemilik_topik(2))).parameter_untuk
    assert any(awal("pecahan_setengah", random.Random(s), "P2")["varian"] == "sisa" for s in range(200))
    # Batas kelas 3 tidak menular ke kelas 4: kelas 4 tetap boleh di atas 25 x 6.
    assert any(s.parameter["a"] > 25 or s.parameter["b"] > 6 for _seed, s in _pembuka(4, "perkalian_dasar"))


def test_syarat_per_level_menang_dan_gagal_keras_bila_tak_terpenuhi():
    bungkus = cek_sesi_blueprint._parameter_bersyarat(lambda *_: {"a": 49, "b": 9, "varian": "hitung"})
    with pytest.raises(ValueError):
        bungkus("perkalian_dasar", random.Random(1), "P3")
    # Level tanpa syarat (mis. perkalian di luar kelas 3-4) dilewatkan apa adanya.
    assert bungkus("perkalian_dasar", random.Random(1), "P5") == {"a": 49, "b": 9, "varian": "hitung"}

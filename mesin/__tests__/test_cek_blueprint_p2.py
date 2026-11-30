"""Isi blueprint cek kelas 2 (Fase D, jenis disetujui Pemilik 30 Nov 2026): batas 100, pecahan 1/2 dan 1/4, PG 4 opsi."""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_blueprint_p2 as p2  # noqa: E402
import topic_cek_blueprint as t  # noqa: E402
from choice_generation import kandidat, kebijakan_soal  # noqa: E402

SEED = range(500)
JENIS_P2 = sorted(t.SAMPLER_P2)


def _soal(tid, seed):
    return t.REGISTRI_TOPIK[tid](**t._parameter(tid, random.Random(seed), "P2"))


def _angka(teks):
    return [int(x) for x in re.findall(r"\d+", teks)]


def test_p2_berisi_delapan_jenis_baru_saja():
    assert set(JENIS_P2) == set(p2.SAMPLER_BARU) and len(JENIS_P2) == 8


@pytest.mark.parametrize("tid", JENIS_P2)
def test_kunci_dan_semua_pengecoh_positif_paling_besar_seratus(tid):
    for seed in SEED:
        soal = _soal(tid, seed)
        for nilai in [soal.kunci] + [m.jawaban for m in soal.malrule]:
            angka = _angka(nilai)
            assert angka and all(0 < x <= t.p2.BATAS_BILANGAN_P2 for x in angka), (tid, seed, nilai)


@pytest.mark.parametrize("tid", JENIS_P2)
def test_pg_empat_opsi_tiga_pengecoh_berbeda_dalam_batas(tid):
    for seed in SEED:
        soal = _soal(tid, seed)
        kebijakan, _jenis = kebijakan_soal(soal)
        assert kebijakan != "tiga-v1", (tid, seed)
        _kebijakan, _jenis, pengecoh = kandidat(soal)
        assert len(pengecoh) == 3 and len(set(pengecoh)) == 3 and soal.kunci not in pengecoh, (tid, seed, pengecoh)
        assert all(0 < x <= t.p2.BATAS_BILANGAN_P2 for p in pengecoh for x in _angka(p)), (tid, seed, pengecoh)


@pytest.mark.parametrize("tid", JENIS_P2)
def test_pecahan_hanya_setengah_dan_seperempat_tanpa_perkalian(tid):
    for seed in range(100):
        soal = _soal(tid, seed)
        teks = " ".join([soal.teks, soal.kunci, soal.pembahasan] + [m.jawaban for m in soal.malrule])
        assert set(re.findall(r"\d+/\d+", teks)) <= {"1/2", "1/4"}, (tid, seed)
        assert "×" not in teks and " x " not in teks, (tid, seed)


def test_bagian_sama_memuat_ketiga_jenis_potongan_dan_kunci_dari_panjang():
    for seed in SEED:
        p = _soal("pecahan_bagian_sama", seed).parameter
        assert {p2.jenis_potong(potong) for potong in p["potongan"]} == set(p2.JENIS_POTONG), seed
        for potong in p["potongan"]:
            panjang = [int(x) for x in potong.split("-")]
            assert len(panjang) in (2, 4) and all(1 < x <= 10 for x in panjang), (seed, potong)
            assert len(panjang) == 2 or len(set(panjang)) == 1, (seed, potong)


def test_penggaris_tidak_mulai_dari_nol_dan_jam_tidak_melewati_dua_belas():
    for seed in SEED:
        u = _soal("ukur_panjang_baku_awal", seed).parameter
        assert 2 <= u["a"] < u["b"] <= 30
        j = _soal("lama_jam_penuh_awal", seed).parameter
        assert 6 <= j["mulai"] < j["selesai"] <= 12


def test_tanpa_palang_batas_data_dua_langkah_bisa_lewat_seratus(monkeypatch):
    # Mutation: palang batas 100 dinonaktifkan -> pengecoh "jumlah ketiga baris" melewati 100 untuk sebagian seed.
    monkeypatch.setattr(p2, "BATAS_BILANGAN_P2", 10 ** 6)
    lewat = [s for s in SEED if max(int(m.jawaban) for m in _soal("data_cerita_dua_langkah_awal", s).malrule) > 100]
    assert lewat


def test_p2_tidak_tersedia_untuk_jenis_kelas_lain_dan_sebaliknya():
    with pytest.raises(ValueError):
        t._parameter("lama_kegiatan_cerita", random.Random(0), "P2")
    with pytest.raises(ValueError):
        t._parameter("pecahan_bagian_sama", random.Random(0), "P3")

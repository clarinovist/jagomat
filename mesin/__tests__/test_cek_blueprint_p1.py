"""Isi blueprint cek kelas 1 (Fase D, jenis disetujui Pemilik 30 Nov 2026): operasi <= 20, membilang <= 100, PG 4 opsi."""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import blueprint_versions  # noqa: E402
import cek_blueprint_p1 as p1  # noqa: E402
import choice_generation  # noqa: E402
import topic_cek_blueprint as t  # noqa: E402
from choice_generation import kandidat, kebijakan_soal  # noqa: E402

SEED = range(500)
JENIS_P1 = sorted(t.SAMPLER_P1)
OPERASI = ("cerita_tambah_kurang_awal", "ukur_tak_baku_cerita", "data_selisih_gambar_awal")


def _soal(tid, seed):
    return t.REGISTRI_TOPIK[tid](**t._parameter(tid, random.Random(seed), "P1"))


def _angka(teks):
    return [int(x) for x in re.findall(r"\d+", teks)]


def test_p1_berisi_sembilan_jenis_baru_saja():
    assert set(JENIS_P1) == set(p1.SAMPLER_BARU) and len(JENIS_P1) == 9


def test_kategori_blueprint_sama_dengan_jenis_berkunci_kata_dan_hanya_jenis_baru():
    assert choice_generation.KATEGORI_BLUEPRINT == p1.BERKUNCI_KATA
    assert p1.BERKUNCI_KATA <= set(JENIS_P1) <= blueprint_versions.TEMPLATE_BARU


@pytest.mark.parametrize("tid", JENIS_P1)
def test_jawaban_dalam_batas_kelas_1(tid):
    batas = p1.BATAS_OPERASI_P1 if tid in OPERASI else p1.BATAS_MEMBILANG_P1
    for seed in SEED:
        soal = _soal(tid, seed)
        for nilai in [soal.kunci] + [m.jawaban for m in soal.malrule]:
            if tid in p1.BERKUNCI_KATA:
                assert not re.search(r"\d", nilai), (tid, seed, nilai)
            else:
                angka = _angka(nilai)
                assert angka and all(0 < x <= batas for x in angka), (tid, seed, nilai)


@pytest.mark.parametrize("tid", JENIS_P1)
def test_pg_empat_opsi_tiga_pengecoh_berbeda(tid):
    harap = "kategori" if tid in p1.BERKUNCI_KATA else "angka"
    for seed in SEED:
        soal = _soal(tid, seed)
        assert kebijakan_soal(soal) == ("empat-v1", harap), (tid, seed)
        _kebijakan, _jenis, pengecoh = kandidat(soal)
        assert len(pengecoh) == 3 and len({p.casefold() for p in pengecoh}) == 3, (tid, seed, pengecoh)
        assert soal.kunci.casefold() not in {p.casefold() for p in pengecoh}, (tid, seed)


def test_cerita_dua_langkah_langkah_antara_dalam_batas():
    for seed in SEED:
        p = _soal("cerita_tambah_kurang_awal", seed).parameter
        antara = p["a"] + p["b"] if p["varian"] == "tambah_kurang" else p["a"] - p["b"]
        assert 0 < antara <= p1.BATAS_OPERASI_P1, (seed, p)
    assert {_soal("cerita_tambah_kurang_awal", s).parameter["varian"] for s in SEED} == {"tambah_kurang", "kurang_tambah"}


def test_tanpa_palang_batas_cerita_dua_langkah_bisa_lewat_dua_puluh(monkeypatch):
    # Mutation: palang batas operasi 20 dilonggarkan -> pengecoh "semua ditambah" melewati 20 untuk sebagian seed.
    monkeypatch.setattr(p1, "BATAS_OPERASI_P1", 10 ** 6)
    lewat = [s for s in SEED if max(int(m.jawaban) for m in _soal("cerita_tambah_kurang_awal", s).malrule) > 20]
    assert lewat


def test_pola_bangun_kunci_di_semua_posisi_pola_dan_hari_semua_arah():
    # Kunci tidak boleh selalu di posisi pola yang sama (bias jawaban).
    assert {_soal("pola_bangun_awal", s).parameter["panjang"] % 4 for s in SEED} == {0, 1, 2, 3}
    assert {_soal("urut_kejadian_waktu_awal", s).parameter["kata"] for s in SEED} == set(p1.GESER)


def test_p1_tidak_tersedia_untuk_jenis_kelas_lain_dan_sebaliknya():
    with pytest.raises(ValueError):
        t._parameter("pecahan_bagian_sama", random.Random(0), "P1")
    with pytest.raises(ValueError):
        t._parameter("pola_bangun_awal", random.Random(0), "P2")

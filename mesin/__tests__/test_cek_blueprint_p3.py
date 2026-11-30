"""Isi blueprint cek kelas 3 (Fase D, disetujui Pemilik 30 Nov 2026): batas 1.000, pasangan satuan sah, domain kelas 3."""
from __future__ import annotations

import random
import re

import pytest

import topic_cek_blueprint as t

SEED = range(300)


def _soal(tid, seed):
    return t.REGISTRI_TOPIK[tid](**t._parameter(tid, random.Random(seed), "P3"))


def _angka(teks):
    return [int(x) for x in re.findall(r"\d+", teks)]


@pytest.mark.parametrize("tid", sorted(t.SAMPLER_P3))
def test_kunci_dan_semua_pengecoh_paling_besar_seribu(tid):
    for seed in SEED:
        soal = _soal(tid, seed)
        for nilai in [soal.kunci] + [m.jawaban for m in soal.malrule]:
            assert all(x <= t.BATAS_BILANGAN_P3 for x in _angka(nilai)), (tid, seed, nilai)


def test_satuan_baku_p3_hanya_pasangan_sah_dan_semua_muncul():
    pasangan = {_soal("satuan_baku_ingat", s).parameter["pasangan"] for s in SEED}
    assert pasangan == set(t.PASANGAN_P3)
    soal = [_soal("satuan_baku_ingat", s) for s in SEED]
    assert all(s.parameter["n"] >= 2 for s in soal)
    assert max(s.parameter["n"] for s in soal) > 10                               # tidak terpaku n = 1
    assert all("satuan_baku.kali_sepuluh" not in {m.id for m in s.malrule} for s in soal)
    assert all("satuan_baku.faktor_saja" in {m.id for m in s.malrule} for s in soal)
    lama = t.satuan_baku_ingat(pasangan=1, n=3)
    assert "pengecoh" not in lama.parameter and "3000" in {m.jawaban for m in lama.malrule}
    assert {t._SATUAN[i][:2] for i in t.PASANGAN_P3} == {("m", "cm"), ("jam", "menit"), ("menit", "detik"),
                                                        ("hari", "jam"), ("tahun", "bulan")}


def test_dua_langkah_p3_tambah_kurang_tanpa_perkalian_dan_p4_tetap():
    soal = _soal("hitung_dua_langkah_cerita", 0)
    p = soal.parameter
    assert p["varian"] == "tambah_kurang" and soal.kunci == str(p["a"] + p["b"] - p["c"]) and "×" not in soal.pembahasan
    lama = t.hitung_dua_langkah_cerita(cerita=0, a=4, b=12, c=10)
    assert lama.kunci == "38" and "varian" not in lama.parameter


def test_lama_kegiatan_wajib_meminjam_jam_dan_kunci_dalam_menit():
    for seed in SEED:
        p = _soal("lama_kegiatan_cerita", seed).parameter
        assert p["selesai"] % 60 < p["mulai"] % 60 and (p["selesai"] - p["mulai"]) % 60


def test_pecahan_p3_penyebut_sesuai_kelas():
    assert max(_soal("pecahan_baca_penyebut", s).parameter["q"] for s in SEED) <= t.PENYEBUT_MAKS_P3
    assert {_soal("pecahan_jumlah_cerita", s).parameter["d"] for s in SEED} <= set(range(4, 11))
    for seed in SEED:
        p = _soal("pecahan_bandingkan_cerita", seed).parameter
        assert 1 <= p["a"] < p["b"] and p["a"] + p["b"] <= p["d"] <= 12


def test_p3_tidak_tersedia_untuk_jenis_kelas_lain():
    with pytest.raises(ValueError):
        t._parameter("rata_rata_nilai_hilang", random.Random(0), "P3")
    with pytest.raises(ValueError):
        t._parameter("lama_kegiatan_cerita", random.Random(0), "P4")

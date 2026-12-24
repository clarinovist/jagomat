"""Penulisan jam dan perbandingan yang sama artinya dinilai sama; jam yang berbeda tetap salah (audit 24 Des 2026)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

import generator
import topics
from diagnosis import setara

SEED = range(12)


def _soal(template_id: str, *varian: str):
    """Satu soal nyata per varian dari generator, bukan soal buatan tes."""
    hasil = {}
    for topik in topics.daftar_topik():
        for level in topics.LEVEL:
            for seed in SEED:
                try:
                    lembar = generator.buat_lembar(seed, level=level, topik=topics.ambil(topik)).soal
                except ValueError:
                    continue
                for s in lembar:
                    s = getattr(s, "soal", s)
                    if s.template_id == template_id and s.parameter.get("varian") in varian:
                        hasil.setdefault(s.parameter["varian"], s)
        if len(hasil) == len(varian):
            break
    assert set(hasil) == set(varian), (template_id, sorted(hasil))
    return [hasil[v] for v in varian]


@pytest.fixture(scope="module")
def jam_selesai():
    return _soal("jam_selesai", "cari_selesai", "cari_mulai", "cari_durasi")


@pytest.fixture(scope="module")
def baca_jam():
    return _soal("baca_jam_awal", "baca_penuh", "baca_setengah")


@pytest.mark.parametrize("jawaban", ["05.33", "5.33", "05:33", "5:33", "5,33", "pukul 5.33", "Jam 05:33", " 5 : 33 "])
def test_jam_sama_dengan_penulisan_lain_benar(jam_selesai, jawaban):
    for soal in jam_selesai[:2]:
        assert setara(jawaban, "05.33", soal=soal)


@pytest.mark.parametrize("jawaban", ["5.34", "6.33", "17.33", "5.3", "533", "5", "33.05", "5.33.00", "-5.33", "5 jam 33 menit", ""])
def test_jam_berbeda_atau_tidak_jelas_tetap_salah(jam_selesai, jawaban):
    assert not setara(jawaban, "05.33", soal=jam_selesai[0])


def test_menit_wajib_dua_angka(jam_selesai):
    """ "5.3" bisa berarti 5.03 atau 5.30, jadi tidak ditebak."""
    assert not setara("5.3", "05.30", soal=jam_selesai[0])
    assert not setara("5.3", "05.03", soal=jam_selesai[0])


def test_lama_kegiatan_bukan_jam(jam_selesai):
    durasi = jam_selesai[2]
    assert setara(durasi.kunci, durasi.kunci, soal=durasi)
    assert not setara("4.40", "4 jam 40 menit", soal=durasi)


def test_baca_jam_kelas_awal(baca_jam):
    penuh, setengah = baca_jam
    jam = int(penuh.kunci)
    for jawaban in ("%d" % jam, "%02d" % jam, "%d.00" % jam, "%02d:00" % jam, "pukul %d" % jam):
        assert setara(jawaban, penuh.kunci, soal=penuh), jawaban
    assert not setara("%d.12" % jam, penuh.kunci, soal=penuh)
    jam, menit = setengah.kunci.split(".")
    for jawaban in (setengah.kunci, "%s:%s" % (jam, menit), "%02d.%s" % (int(jam), menit)):
        assert setara(jawaban, setengah.kunci, soal=setengah), jawaban
    assert not setara("%s.00" % jam, setengah.kunci, soal=setengah)


def test_malrule_jam_dikenali_dan_tidak_pernah_dianggap_benar(jam_selesai, baca_jam):
    """Kesalahan khas tetap terbaca sebagai kesalahan itu, juga bila ditulis dengan titik dua."""
    for soal in jam_selesai[:2] + baca_jam:
        for m in soal.malrule:
            assert not setara(m.jawaban, soal.kunci, soal=soal), (soal.kunci, m.jawaban)
    selesai = jam_selesai[0]
    khas = selesai.malrule[0].jawaban
    assert setara(khas.replace(".", ":"), khas, soal=selesai)


def test_desimal_di_luar_soal_jam_tidak_berubah():
    soal = SimpleNamespace(template_id="uji_sintetis", parameter={}, teks="Tali 7.5 m dipotong 2.17 m. Berapa sisanya?")
    assert not setara("5:33", "5.33", soal=soal)
    assert not setara("5", "5.00", soal=soal)
    assert not setara("5:33", "5.33")
    assert not setara("05.33", "5.33")
    assert setara("5,33", "5.33")


@pytest.mark.parametrize("jawaban", ["1 : 5000", "1: 5000", "1 :5000", "1:5.000", "1 : 5.000", "1 : 5 000"])
def test_perbandingan_dengan_spasi_benar(jawaban):
    soal = _soal("skala_peta", "cari_skala")[0]
    assert setara(jawaban, "1:5000", soal=soal)


@pytest.mark.parametrize("jawaban", ["5000:1", "1 : 500", "1 5000", "15000", "1:50000"])
def test_perbandingan_lain_tetap_salah(jawaban):
    soal = _soal("skala_peta", "cari_skala")[0]
    assert not setara(jawaban, "1:5000", soal=soal)

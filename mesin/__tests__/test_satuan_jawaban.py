"""Jawaban bersatuan pada kunci angka polos (keputusan Pemilik 24 Des 2026): "220 cm" benar bila soal meminta cm.

Dijaga dua arah: satuan yang diminta diterima di seluruh bank soal, sedangkan satuan lain dan tulisan tambahan tetap
dinilai seperti sebelumnya. Kunci dan malrule tidak pernah berubah karena pembuangan satuan.
"""
from __future__ import annotations

import random
import re
from types import SimpleNamespace

import pytest

import diagnosis
import generator
import topics
from satuan_jawaban import satuan_diminta, tanpa_satuan

LEVEL = ("P1", "P2", "P3", "P4", "P5", "P6")
JUMLAH_SEED = 6
MIN_TEMPLATE_BERSATUAN = 35
TALI = "Tali 2 m disambung tali 20 cm. Berapa cm panjang semuanya?"


def _soal(teks: str):
    return SimpleNamespace(template_id="uji_sintetis", parameter={}, teks=teks)


def _nilai(jawaban: str, kunci: str, teks: str, malrule=()):
    return diagnosis.diagnosa(kunci, jawaban, "Saya hitung", "", False, list(malrule), soal=_soal(teks))


@pytest.mark.parametrize("teks,satuan", [
    (TALI, "cm"),
    ("Jarak 81 km ditempuh dalam 3 jam. Berapa kecepatan rata-rata (km/jam)?", "km/jam"),
    ("7 m = ... cm", "cm"), ("1/5 = ... %", "%"), ("35 m³ = berapa dm³?", "dm3"),
    ("Persegi panjang 5 cm × 3 cm. Berapa luasnya?", "cm2"),
    ("Persegi panjang 5 cm × 3 cm. Berapa kelilingnya?", "cm"),
    ("Luas belah ketupat 544 cm² dan salah satu diagonalnya 34 cm. Berapa panjang diagonal yang lain?", "cm"),
    ("Harga tas 50000 rupiah didiskon 10%. Berapa harga akhirnya?", "rupiah"),
    ("Sudut x besarnya 23°. Berapa besar sudut penyikunya?", "derajat"),
    # tidak bisa dipastikan atau bukan satuan
    ("Pita 2 m dan 30 cm. Berapa panjangnya?", None), ("Pukul berapa jam ini?", None),
    ("Kubus rusuknya 9 cm diperbesar 2 kali. Berapa kali lipat volumenya?", None),
    ("Belah ketupat sisinya 10 m. Berapa banyak sumbu simetrinya?", None), ("Berapa 2 + 3?", None),
])
def test_satuan_yang_diminta_dibaca_dari_kalimat_soal(teks, satuan):
    assert satuan_diminta(teks) == satuan


@pytest.mark.parametrize("jawaban", ["220", "220 cm", "220cm", " 220  CM. ", "220 sentimeter"])
def test_satuan_yang_diminta_diterima(jawaban):
    assert _nilai(jawaban, "220", TALI).benar


@pytest.mark.parametrize("jawaban", ["220 m", "220 cm2", "220 cm atau 2 m", "220 cm cm", "cm 220", "sekitar 220 cm",
                                     "221 cm", "2,2 m", "220 apel", "220 km/jam"])
def test_satuan_lain_dan_tulisan_tambahan_tetap_tidak_benar(jawaban):
    assert not _nilai(jawaban, "220", TALI).benar


@pytest.mark.parametrize("jawaban", ["Rp45.000", "Rp 45.000", "rp. 45000", "45.000 rupiah"])
def test_rupiah_di_depan_atau_belakang(jawaban):
    teks = "Harga tas 50000 rupiah didiskon 10%. Berapa harga akhirnya?"
    assert _nilai(jawaban, "45000", teks).benar
    assert not _nilai(jawaban, "45000", TALI).benar


def test_luas_menuntut_satuan_luas():
    teks = "Persegi panjang 5 cm × 3 cm. Berapa luasnya?"
    assert _nilai("15 cm²", "15", teks).benar and _nilai("15 cm persegi", "15", teks).benar
    assert not _nilai("15 cm", "15", teks).benar


def test_malrule_bersatuan_tetap_dikenali():
    malrule = [{"malrule_id": "uji.lupa_ubah", "jawaban": "22", "kode": "K", "alasan": "satuan belum disamakan"}]
    assert _nilai("22 cm", "220", TALI, malrule).malrule_id == "uji.lupa_ubah"
    assert _nilai("22 m", "220", TALI, malrule).malrule_id is None


def test_tanpa_metadata_soal_perilaku_lama():
    assert not diagnosis.setara("220 cm", "220")


def _bank():
    for tid in topics.daftar_topik():
        paket = topics.ambil(tid)
        for template in paket.templates:
            for level in LEVEL:
                for seed in range(JUMLAH_SEED):
                    try:
                        yield generator._soal_layak(paket, template, random.Random(seed), level)
                    except Exception:  # noqa: BLE001 - template tidak punya soal untuk tingkat ini
                        break


def test_seluruh_bank_soal():
    bersatuan = set()
    for soal in _bank():
        nilai = [str(soal.kunci)] + [str(m.jawaban) for m in soal.malrule]
        assert [tanpa_satuan(n, soal.teks) for n in nilai] == nilai, soal.template_id
        satuan = satuan_diminta(soal.teks)
        if satuan is None or soal.template_id == "satuan_konversi" or not re.fullmatch(r"[-\d.,/]+", nilai[0]):
            continue
        bersatuan.add(soal.template_id)
        assert diagnosis.setara(f"{nilai[0]} {satuan}", nilai[0], soal=soal), (soal.template_id, soal.teks)
        for asing in {"kuintal", "mm", "m", "cm", "jam", "menit"} - {satuan}:
            assert not diagnosis.setara(f"{nilai[0]} {asing}", nilai[0], soal=soal), (soal.template_id, asing)
    assert len(bersatuan) >= MIN_TEMPLATE_BERSATUAN

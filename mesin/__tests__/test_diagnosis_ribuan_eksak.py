"""Titik ribuan pada jenis soal berpembanding ketat (izin Pemilik 24 Des 2026): "47.000" benar untuk kunci "47000".

Jenis soal ini tidak lewat `normalisasi()`, jadi perbaikan ribuan yang lama (test_diagnosis_ribuan) tidak menjangkaunya.
Kunci desimal tiga angka ("16,875") tetap menerima "16.875" seperti sebelumnya.
"""
from __future__ import annotations

import random
from dataclasses import replace

import pytest

import diagnosis
import generator
import topics
from catalog_exact import TEMPLATE_EKSAK
from topic_advanced_arithmetic import satuan_konversi
from topic_measurement import jam_menit_detik

LEVEL = ("P1", "P2", "P3", "P4", "P5", "P6")
JUMLAH_SEED = 15
KETAT = TEMPLATE_EKSAK | {"satuan_konversi"}
JENIS_TERDAMPAK = {"satuan_konversi", "jam_menit_detik", "volume_prisma_tabung", "jumlah_deret",
                   "lingkaran_keliling_luas", "perbandingan_volume"}
KONVERSI = satuan_konversi("km_ke_m", 47)


def _bertitik(angka: int) -> str:
    return f"{angka:,}".replace(",", ".")


def _bank_ketat():
    for tid in topics.daftar_topik():
        paket = topics.ambil(tid)
        for template in sorted(KETAT & set(paket.templates)):
            for level in LEVEL:
                for seed in range(JUMLAH_SEED):
                    try:
                        yield generator._soal_layak(paket, template, random.Random(seed), level)
                    except Exception:  # noqa: BLE001 - template tidak punya soal untuk tingkat ini
                        break


def _jam_versi_2(varian, jam, menit):
    """Soal katalog versi 2, yaitu yang dibuat generator sekarang dan memakai pembanding ketat."""
    soal = jam_menit_detik(varian, jam, menit, 0)
    return replace(soal, parameter={**soal.parameter, "versi_katalog": 2})


def _nilai(soal, jawaban):
    malrule = [{"malrule_id": m.id, "jawaban": m.jawaban, "kode": m.kode, "alasan": m.alasan} for m in soal.malrule]
    return diagnosis.diagnosa(soal.kunci, jawaban, "Saya hitung", "", False, malrule, soal=soal)


def test_seluruh_bank_ketat_menerima_titik_ribuan_untuk_kunci_dan_malrule():
    teruji, desimal = set(), 0
    for soal in _bank_ketat():
        kunci = str(soal.kunci)
        if kunci.isdigit() and int(kunci) >= 1000:
            assert _nilai(soal, _bertitik(int(kunci))).benar, (soal.template_id, kunci)
            teruji.add(soal.template_id)
        elif "," in kunci:
            assert _nilai(soal, kunci.replace(",", ".")).benar, (soal.template_id, kunci)
            desimal += 1
        for malrule in soal.malrule:
            if malrule.jawaban.isdigit() and int(malrule.jawaban) >= 1000:
                usulan = _nilai(soal, _bertitik(int(malrule.jawaban)))
                assert (usulan.benar, usulan.malrule_id) == (False, malrule.id), (soal.template_id, malrule.jawaban)
    assert JENIS_TERDAMPAK <= teruji and desimal > 0


@pytest.mark.parametrize("jawaban", ["47.000", "47 000", "47.000 m", "47.000m", "47000"])
def test_bentuk_ribuan_yang_diterima(jawaban):
    assert _nilai(KONVERSI, jawaban).benar


@pytest.mark.parametrize("jawaban", ["47,000", "47.00", "4.7000", "47.000 km", "47.001", "470.00", "47..000", "0.047"])
def test_bentuk_lain_tetap_tidak_benar(jawaban):
    assert not _nilai(KONVERSI, jawaban).benar


def test_ribuan_tidak_dibaca_sebagai_angka_kecil():
    """Kunci 12 jam: "12.000" berarti dua belas ribu, bukan 12."""
    soal = _jam_versi_2("menit_ke_jam", 0, 720)
    assert soal.kunci == "12"
    assert _nilai(soal, "12").benar and not _nilai(soal, "12.000").benar


def test_pangkat_dan_titik_desimal_kecil_tidak_dirapatkan():
    soal = _jam_versi_2("jam_ke_menit", 3, 0)
    assert soal.kunci == "180"
    assert not _nilai(soal, "18⁰").benar
    assert diagnosis._sama_eksak("0.125", "0,125") and not diagnosis._sama_eksak("0.125", "125")
    assert diagnosis._sama_eksak("−47.000", "-47000")


def test_kunci_desimal_tiga_angka_tetap_menerima_titik_desimal():
    soal = _jam_versi_2("jam_ke_menit", 3, 0)  # hanya pembawa jalur ketat; kuncinya diganti
    assert diagnosis.setara("16.875", "16,875", soal=soal) and diagnosis.setara("16,875", "16,875", soal=soal)
    assert not diagnosis.setara("16.875", "16", soal=soal)

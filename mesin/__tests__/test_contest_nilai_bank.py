"""Rentang angka per bank template: Corexis/OSN tetap 1..100000 tanpa nol di depan; SASMO 0..9999 (kunci "0" sah).

Guard ini menentukan soal mana yang boleh sampai ke anak, jadi setiap batas diuji dua arah (sah dan ditolak).
"""
from __future__ import annotations

import dataclasses
import random

import pytest

import contest_core as C
import contest_templates

SASMO = C.BANK_SASMO_KELAS[0]


def _soal_isian():
    template = next(t for t in contest_templates.katalog(C.BANK_LEVEL_1) if t.jenis == C.JENIS_ISIAN)
    return C.buat_soal(template, random.Random(5))


def _dengan_kunci(soal, kunci):
    return dataclasses.replace(soal, kunci=kunci, nilai=int(kunci))


@pytest.mark.parametrize("bank", [None, C.BANK_LEVEL_1, C.BANK_LEVEL_2, C.BANK_OSN])
@pytest.mark.parametrize("kunci, sah", [("1", True), ("100000", True), ("0", False), ("100001", False)])
def test_corexis_dan_osn_tetap_bilangan_positif_sampai_100000(bank, kunci, sah):
    soal = _dengan_kunci(_soal_isian(), kunci)
    if sah:
        C.validasi_soal(soal, bank)
    else:
        with pytest.raises(ValueError):
            C.validasi_soal(soal, bank)


@pytest.mark.parametrize("kunci, sah", [("0", True), ("9999", True), ("10000", False)])
def test_sasmo_menerima_nol_sampai_9999(kunci, sah):
    soal = _dengan_kunci(_soal_isian(), kunci)
    if sah:
        C.validasi_soal(soal, SASMO)
    else:
        with pytest.raises(ValueError):
            C.validasi_soal(soal, SASMO)


@pytest.mark.parametrize("teks", ["00", "01", "-1", " 5", "5.0", ""])
def test_angka_sah_menolak_bentuk_tidak_kanonik_di_semua_bank(teks):
    assert not C.angka_sah(teks, SASMO)
    assert not C.angka_sah(teks, C.BANK_LEVEL_1)


@pytest.mark.parametrize("teks, bank, sah", [
    ("9999", SASMO, True), ("10000", SASMO, False), ("0", SASMO, True),
    ("100000", C.BANK_LEVEL_1, True), ("100001", C.BANK_LEVEL_1, False), ("0", C.BANK_OSN, False)])
def test_angka_sah_batas_bawah_dan_atas_per_bank(teks, bank, sah):
    assert C.angka_sah(teks, bank) is sah


def test_ambil_pengecoh_mengikuti_rentang_bank():
    kandidat = [C.Pengecoh("0", "lupa satu"), C.Pengecoh("3", "a"), C.Pengecoh("4", "b"), C.Pengecoh("5", "c")]
    # SASMO 5 pilihan -> 4 pengecoh; "0" sah di rentang 0..9999
    assert [p.nilai for p in C.ambil_pengecoh("2", kandidat, SASMO)] == ["0", "3", "4", "5"]
    assert [p.nilai for p in C.ambil_pengecoh("2", kandidat)] == ["3", "4", "5"]


def test_buat_soal_meneruskan_bank_template_ke_validasi(monkeypatch):
    template = next(t for t in contest_templates.katalog(C.BANK_OSN))
    dicatat = []
    asli = C.validasi_soal
    monkeypatch.setattr(C, "validasi_soal", lambda soal, bank=None: (dicatat.append(bank), asli(soal, bank))[1])
    C.buat_soal(template, random.Random(1))
    assert dicatat == [C.BANK_OSN]

"""Langkah singkat pembahasan TKA: lengkap, setiap hitungan benar, dan hasil akhirnya cocok dengan kunci."""
from __future__ import annotations

import importlib
import re

import pytest

import tka_hitung_kit as kit
import tka_langkah
import tka_soal

HITUNGAN_MAKS = 30
PERNYATAAN_MAKS = 44
KATA_KETERANGAN_MAKS = 5
# Sidik soal sesudah perbaikan tangan 2 Jan 2027 (docs/tka-perubahan-soal.md). Berubah = jawaban di HP anak hilang.
SIDIK_TAYANG = {1: "5df45544aa5b", 2: "7e4ae363e9a9", 3: "d9bde744f2ee"}
# pg yang kuncinya bukan angka (melihat gambar): (tryout, nomor). Dibaca manusia, bukan pemeriksa.
KUNCI_BUKAN_ANGKA = {(1, 13), (3, 14)}
# Soal "banyak" yang menanyakan satu hasil: hasil tiap pilihan harus sama dengan nilai ini bila dan hanya bila kuncinya benar.
NILAI_DITANYA = {(1, 8): "3/4", (1, 19): "1.000", (2, 8): "5/12", (3, 8): "7/12"}
# Pernyataan yang benar/salahnya tidak terbaca dari angka yang sama persis (faktor, kelipatan, perbandingan); sudah
# dibaca manusia. (tryout, nomor, urutan pernyataan).
DIBACA_MANUSIA = {(1, 11, 1), (1, 25, 0), (1, 30, 0), (2, 11, 1), (2, 25, 0), (2, 25, 3), (3, 2, 1), (3, 2, 2), (3, 12, 2),
                  (3, 25, 1), (3, 30, 2)}
SEMUA = [(n, s) for n in tka_soal.NOMOR_TRYOUT for s in tka_soal.tryout(n)]
PG = [(n, s) for n, s in SEMUA if s.bentuk == "pg"]
LAIN = [(n, s) for n, s in SEMUA if s.bentuk != "pg"]


def _id(pasangan) -> str:
    return "%d-%d" % (pasangan[0], pasangan[1].no)


def _langkah(nomor: int, soal):
    return importlib.import_module("tka_langkah_%d" % nomor).LANGKAH[soal.no]


def _hitungan(nomor: int, soal) -> list:
    isi = _langkah(nomor, soal)
    return [h for _, h in isi] if soal.bentuk == "pg" else list(isi)


# --- pemeriksa sendiri -----------------------------------------------------------

@pytest.mark.parametrize("teks", (
    "192 + 36 − 12 = 216", "2 × (12 + 8) = 40 m", "2 L = 2.000 mL", "2.000 − 750 = 1.250 mL", "350 × 1.000 = 350.000 mg",
    "9/12 + 2/12 − 4/12 = 7/12 liter", "7/20 = 35/100 = 0,35 = 35%", "180° − 65° = 115°", "42 ÷ 9 = 4 sisa 6",
    "14.45 + 1 jam 10 menit = 15.55", "1 km 250 m = 1.250 m", "15/24 < 16/24 < 18/24", "4/6 = 2/3, bukan 3/4",
    "6 × 6 = 36 cm², 8 × 4 = 32 cm²", "Luas P: 6 × 6 = 36 cm²", "2 × 9 = 18 km per jam", "1 1/2 × 2 = 3",
    "0,8 km = 800 m", "4 × 500 g = 2 kg", "24 jam + 8 jam = 32 jam", "3 × 20 = 60 kubus", "600 − 0,25 = 599,75 L",
))
def test_pemeriksa_menerima_yang_benar(teks):
    dihitung, salah = kit.periksa(teks)
    assert dihitung and not salah


@pytest.mark.parametrize("teks", (
    "192 + 36 − 12 = 215", "2 L = 200 mL", "2 × 12 + 8 = 40", "7/20 = 0,7", "7/20 = 3,5%", "42 ÷ 9 = 4 sisa 5",
    "14.45 + 1 jam 10 menit = 15.45", "18/24 < 16/24", "4/6 = 2/3, bukan 2/3", "1 km 250 m = 1.350 m",
    "6 × 6 = 36, 8 × 4 = 30", "2 L = 2.000 mg", "2 L = 2 mL",
))
def test_pemeriksa_menolak_yang_salah(teks):
    assert kit.periksa(teks)[1] == [teks]


@pytest.mark.parametrize("teks", ("3 + = 4", "24 + 8", "5 = $", "3 m + 2 kg = 5"))
def test_pemeriksa_tidak_melewati_yang_tak_terbaca(teks):
    with pytest.raises(kit.GalatHitung):
        kit.periksa(teks)


# --- isi langkah -----------------------------------------------------------------

@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_langkah_lengkap_dan_terikat_soal_yang_tayang(nomor):
    assert tka_soal.sidik(nomor) == SIDIK_TAYANG[nomor]
    langkah = tka_soal.kunci(nomor)["langkah"]
    assert len(langkah) == 30 and None not in langkah


@pytest.mark.parametrize("pasangan", SEMUA, ids=_id)
def test_setiap_hitungan_benar(pasangan):
    for teks in _hitungan(*pasangan):
        assert kit.periksa(teks)[1] == [], teks


@pytest.mark.parametrize("pasangan", PG, ids=_id)
def test_langkah_terakhir_sama_dengan_kunci(pasangan):
    nomor, soal = pasangan
    if (nomor, soal.no) in KUNCI_BUKAN_ANGKA:
        return
    kunci = kit.angka_di(soal.opsi[soal.kunci[0]])
    semua = set().union(*(kit.hasil(t) for t in _hitungan(nomor, soal)))
    assert kunci and kunci <= semua and kunci & kit.hasil(_hitungan(nomor, soal)[-1])


@pytest.mark.parametrize("pasangan", LAIN, ids=_id)
def test_hitungan_pernyataan_sesuai_label_benar_salah(pasangan):
    nomor, soal = pasangan
    ditanya = NILAI_DITANYA.get((nomor, soal.no))
    for i, teks in enumerate(_langkah(nomor, soal)):
        if "=" not in teks or (nomor, soal.no, i) in DIBACA_MANUSIA:
            continue
        if ditanya:
            cocok = kit.sama(teks, ditanya)
        else:
            cocok = bool(kit.hasil(teks) & kit.angka_di(soal.opsi[i]))
        assert cocok == (i in soal.kunci), (soal.opsi[i], teks)


@pytest.mark.parametrize("pasangan", SEMUA, ids=_id)
def test_format_singkat(pasangan):
    nomor, soal = pasangan
    batas = HITUNGAN_MAKS if soal.bentuk == "pg" else PERNYATAAN_MAKS
    for teks in _hitungan(nomor, soal):
        assert len(teks) <= batas, teks
        assert " - " not in teks and "—" not in teks and not teks.endswith("."), teks
    if soal.bentuk == "pg":
        for keterangan, _ in _langkah(nomor, soal):
            assert len(keterangan.split()) <= KATA_KETERANGAN_MAKS and not keterangan.endswith("."), keterangan


@pytest.mark.parametrize("nomor,no", ((1, 3), (2, 3), (3, 3)))
def test_samakan_penyebut_senilai_dengan_pecahan_soal(nomor, no):
    soal = tka_soal.tryout(nomor)[no - 1]
    pecahan = [kit.nilai(t).polos for t in re.findall(r"\d+/\d+", soal.tanya)]
    disamakan, terurut = (re.findall(r"\d+/\d+", h) for h in _hitungan(nomor, soal))
    assert [kit.nilai(t).polos for t in disamakan] == pecahan
    assert [kit.nilai(t).polos for t in terurut] == sorted(pecahan)
    assert len({t.split("/")[1] for t in disamakan}) == 1


# --- pemuat ----------------------------------------------------------------------

def test_langkah_dari_soal_versi_lain_tidak_dipakai():
    assert tka_langkah.untuk(1, tka_soal.tryout(1), "sidiklain000") == [None] * 30


def test_langkah_tidak_sah_diganti_none(monkeypatch):
    modul = importlib.import_module("tka_langkah_1")
    monkeypatch.setattr(modul, "LANGKAH", {**modul.LANGKAH, 5: ("bukan pasangan",), 22: ("cuma satu",)})
    hasil = tka_soal.kunci(1)["langkah"]
    assert [i + 1 for i, isi in enumerate(hasil) if isi is None] == [5, 22]


def test_mengubah_langkah_tidak_mengubah_sidik(monkeypatch):
    monkeypatch.setattr(importlib.import_module("tka_langkah_1"), "LANGKAH", {})
    assert tka_soal.sidik(1) == SIDIK_TAYANG[1]

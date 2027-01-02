"""Isi keterangan pilihan salah TKA: lengkap, hitungannya benar, dan hasilnya sama dengan nilai pilihan salah itu."""
from __future__ import annotations

import importlib
import re

import pytest

import tka_hitung_kit as kit
import tka_soal

# Pemisah antarhitungan di dalam satu keterangan. Koma desimal ("0,35") tidak berspasi, jadi tidak ikut terbelah.
_PEMISAH = re.compile(r"(?:,| )(?: )?(?:tetapi|sedangkan|padahal|dan) |, |; |: ")
# Pilihan "berangka": satu bilangan di depan, sisanya satuan tanpa angka lain.
_BERANGKA = re.compile(r"(\d+(?:[.,/]\d+)*%?)\D*")
# Kesimpulan tanpa "=": "..., jadi 15,3" atau "..., dibaca 10.00".
_KESIMPULAN = re.compile(r"(?:jadi|dibaca) (\d+(?:[.,/]\d+)*)")
SEMUA = [(n, s) for n in tka_soal.NOMOR_TRYOUT for s in tka_soal.tryout(n)]


def _id(pasangan) -> str:
    return "%d-%d" % (pasangan[0], pasangan[1].no)


def _salah(soal) -> set:
    return {i for i in range(len(soal.opsi)) if i not in soal.kunci}


def _keliru(nomor: int) -> dict:
    return importlib.import_module("tka_keliru_%d" % nomor).KELIRU


def _perbandingan(hitungan: str) -> list:
    """Potongan berisi = < >, dengan "/" di sebelah kurung diubah jadi "÷" supaya terbaca pemeriksa."""
    rapi = re.sub(r"/\s*\(", " ÷ (", re.sub(r"\)\s*/", ") ÷ ", hitungan))
    return [k for k in _PEMISAH.split(rapi) if any(tanda in k for tanda in "=<>")]


def _hasil_cocok(opsi: str, hitungan: str) -> bool:
    """Pilihan berangka: angka itu harus jadi hasil hitungan. Pilihan lain tidak diperiksa di sini."""
    cocok = _BERANGKA.fullmatch(opsi)
    if cocok is None:
        return True
    dicari = cocok.group(1)
    persamaan = [k for k in _perbandingan(hitungan) if "=" in k]
    if not persamaan:  # salah baca tanpa hitungan: angkanya harus disebut
        return dicari in kit.angka_di(hitungan)
    ruas = [r for k in persamaan for r in k.split("=")[1:]] + _KESIMPULAN.findall(hitungan)
    return kit.nilai(dicari).polos in {kit.nilai(r).polos for r in ruas}


def masalah(soal, isi: dict) -> list:
    """Daftar masalah keterangan satu soal; kosong berarti beres."""
    hasil = [] if set(isi) == _salah(soal) else ["entri tidak sama dengan daftar pilihan salah"]
    for indeks, (keterangan, hitungan) in sorted(isi.items()):
        if not keterangan.strip() or not hitungan.strip():
            hasil.append("pilihan %d: kosong" % indeks)
        if any(kit.periksa(k)[1] for k in _perbandingan(hitungan)):
            hasil.append("pilihan %d: hitungan salah: %s" % (indeks, hitungan))
        if soal.bentuk == "pg" and indeks in _salah(soal) and not _hasil_cocok(soal.opsi[indeks], hitungan):
            hasil.append("pilihan %d: hasil tidak sama dengan %s" % (indeks, soal.opsi[indeks]))
    return hasil


@pytest.mark.parametrize("pasangan", SEMUA, ids=_id)
def test_keliru_lengkap_dan_benar(pasangan):
    nomor, soal = pasangan
    assert masalah(soal, _keliru(nomor).get(soal.no, {})) == []


@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_keliru_terpakai_untuk_soal_yang_tayang(nomor):
    terkirim = tka_soal.kunci(nomor)["keliru"]
    assert set(_keliru(nomor)) <= {s.no for s in tka_soal.tryout(nomor)}
    assert [isi is not None for isi in terkirim] == [bool(_salah(s)) for s in tka_soal.tryout(nomor)]


# --- pemeriksa sendiri: isi yang rusak harus tertangkap --------------------------

_SOAL = tka_soal.Soal(no=1, materi="Waktu", kelompok="Geometri dan pengukuran", bentuk="pg", tanya="t",
                      opsi=("10", "20", "3/7", "40"), kunci=(3,), bahas="b")
_BERES = {0: ("a", "(6 + 4)/(3 − 2) = 10"), 1: ("b", "Terbaca 20 di gambar"), 2: ("c", "2 + 1 = 3, jadi 3/7")}


def test_pemeriksa_menerima_isi_beres():
    assert masalah(_SOAL, _BERES) == []


@pytest.mark.parametrize("rusak", (
    {0: ("a", "(6 + 4)/(3 − 2) = 11")},  # hitungan salah
    {0: ("a", "6 + 5 = 11")},            # hitungan benar, hasilnya bukan pilihan itu
    {1: ("b", "Terbaca 30 di gambar")},  # angka pilihan tidak disebut
    {2: ("c", "")},                      # kosong
    {3: ("d", "20 + 20 = 40")},          # entri untuk kunci
))
def test_pemeriksa_menolak_isi_rusak(rusak):
    assert masalah(_SOAL, {**_BERES, **rusak}) != []


def test_pemeriksa_menolak_entri_kurang():
    assert masalah(_SOAL, {i: p for i, p in _BERES.items() if i}) != []

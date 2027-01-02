"""Merek dan kata-kata halaman TKA: nama tryout, catatan mapel, kalimat jual, kaki, dan kata yang dilarang."""
from __future__ import annotations

import re
from types import SimpleNamespace

import pytest

import paket_belajar_katalog as katalog
import tka_bahan
import tka_bahan_pages
import tka_bindo_soal
import tka_landing_pages
import tka_soal
import tka_tryout_pages
from tka_tawaran import Tawaran

NAMA = "Tryout TKA Jagomat"
CATATAN = {"1": "Matematika + Bahasa Indonesia", "0": "Matematika · Bahasa Indonesia menyusul"}
JUAL = "Jagonya Matematika, lengkap untuk TKA."
BUKAN = "Jagomat bukan penyelenggara TKA dan tidak berafiliasi dengan Kemendikdasmen."
# Kata utuh: "pastikan" dan "dipastikan" boleh.
DILARANG = re.compile(r"\b(pasti|dijamin|terbukti)\b", re.I)


def _teks(isi: str) -> str:
    """Halaman tanpa stylesheet (komentar CSS bersama bukan teks halaman); teks di dalam skrip tetap ikut."""
    return re.sub(r"<style\b[^>]*>.*?</style>", "", isi, flags=re.S)


def _tryout(nomor: int) -> str:
    return tka_tryout_pages.halaman(
        nomor, tka_soal.publik(nomor), sidik=tka_soal.sidik(nomor), sumber="langsung", contoh=False,
        punya_akun=False).decode("utf-8")


def _landing() -> str:
    return tka_landing_pages.halaman(None, {"mini": 300_000}).decode("utf-8")


def _bahan(peran: str) -> str:
    anak = (SimpleNamespace(siswa_id=1, nama="Anak Sintetis"),) if peran == "orang_tua" else ()
    tawaran = Tawaran(katalog.paket_dengan_harga(katalog.KODE_MINI, 320_000), "https://wa.me/62800", True)
    return tka_bahan_pages.halaman(
        peran, frozenset(tka_bahan.BERKAS), False, anak=anak, tawaran=tawaran,
        sidik={n: tka_soal.sidik(n) for n in tka_soal.NOMOR_TRYOUT}).decode("utf-8")


@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_halaman_tryout_memakai_nama_dan_catatan(nomor):
    isi = _tryout(nomor)
    kepala = isi.split('<header class="tka-t-atas">', 1)[1].split("</header>", 1)[0]
    assert NAMA in kepala and "Tryout %d" % nomor in kepala
    assert "<small>Matematika</small>" in kepala and "menyusul" not in kepala  # catatan lengkap ada di /tka
    assert "<title>%s · Jagomat</title>" % NAMA in isi


@pytest.mark.parametrize("sakelar", ("1", "0"))
def test_halaman_depan_kalimat_jual_di_bawah_judul_tanpa_mengubah_tombol(monkeypatch, sakelar):
    monkeypatch.setenv(tka_bindo_soal.ENV_TAYANG, sakelar)
    isi = _landing()
    pembuka = isi.split('<section class="tka-buka"', 1)[1].split("</section>", 1)[0]
    assert pembuka.index("</h1>") < pembuka.index(JUAL) < pembuka.index(CATATAN[sakelar]) < pembuka.index("data-tka-daftar")
    assert ">Daftar gratis</a>" in pembuka


@pytest.mark.parametrize("isi", (
    _landing, lambda: _tryout(1), lambda: _bahan("orang_tua"), lambda: _bahan("murid"),
), ids=("depan", "tryout", "bahan_orang_tua", "bahan_murid"))
def test_kaki_menyebut_bukan_penyelenggara(isi):
    halaman = isi()
    penanda = '<section class="bm-bahan">' if '<section class="bm-bahan">' in halaman else "</main>"
    assert BUKAN in halaman.split(penanda, 1)[1]


def test_kalimat_bukan_penyelenggara_satu_konstanta():
    assert tka_soal.BUKAN_PENYELENGGARA == BUKAN
    assert BUKAN in tka_landing_pages._KALIMAT_BUKAN


@pytest.mark.parametrize("teks,kena", (
    ("Nilai pasti naik", True), ("DIJAMIN lulus", True), ("sudah terbukti.", True),
    ("Pastikan lagi ke sekolah", False), ("tidak bisa dipastikan", False),
))
def test_pola_kata_dilarang(teks, kena):
    assert bool(DILARANG.search(teks)) is kena


@pytest.mark.parametrize("halaman", (
    _landing, lambda: _tryout(1), lambda: _tryout(2), lambda: _tryout(3),
    lambda: _bahan("orang_tua"), lambda: _bahan("murid"),
    lambda: repr(tka_soal.kunci(1)), lambda: repr(tka_soal.kunci(2)), lambda: repr(tka_soal.kunci(3)),
), ids=("depan", "tryout1", "tryout2", "tryout3", "bahan_orang_tua", "bahan_murid", "kunci1", "kunci2", "kunci3"))
def test_tanpa_kata_janji(halaman):
    assert DILARANG.search(_teks(halaman())) is None

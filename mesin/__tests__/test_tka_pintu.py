"""Pintu ke `/tka` dari halaman publik: hanya ada selama TKA terbuka, dan tetap terlihat di HP."""
from __future__ import annotations

import re

import pytest

import funnel_pages
import funnel_style
import tka_bindo_soal
import tka_landing_pages
import tka_pintu
import tka_soal

HALAMAN = (funnel_pages.halaman_cek_kemampuan, funnel_pages.halaman_paket_coba)


@pytest.fixture()
def sakelar(monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    return lambda nyala: monkeypatch.setattr(tka_soal, "terbuka", lambda: nyala)


def _badan(isi: bytes) -> str:
    return isi.decode().split("<body", 1)[1]


@pytest.mark.parametrize("halaman", HALAMAN)
def test_menu_tka_hanya_saat_terbuka(sakelar, halaman):
    sakelar(True)
    menu = _badan(halaman()).split("</nav>", 1)[0]
    assert menu.count('href="/tka"') == 1 and tka_pintu.COPY_MENU in menu
    sakelar(False)
    assert "/tka" not in _badan(halaman())


def test_pita_tepat_di_bawah_pembuka_dan_bukan_tombol_utama(sakelar):
    sakelar(True)
    bagian = re.findall(r"<section.*?</section>", _badan(funnel_pages.halaman_cek_kemampuan()), flags=re.S)
    assert "cek-hero-st" in bagian[0]
    pita = bagian[1]
    assert tka_pintu.COPY_JUDUL in pita and pita.count('href="/tka"') == 1
    assert "tombol-coral" not in pita
    assert dict(tka_landing_pages.TANGGAL)["Ujian"] in pita and "%d soal" % tka_soal.JUMLAH_SOAL in pita


@pytest.mark.parametrize("nilai, mapel", (("1", "Matematika atau Bahasa Indonesia"), ("0", "Matematika")))
def test_pita_hanya_menyebut_mapel_yang_tayang(sakelar, monkeypatch, nilai, mapel):
    sakelar(True)
    monkeypatch.setenv(tka_bindo_soal.ENV_TAYANG, nilai)
    assert "%d soal %s, hasilnya" % (tka_soal.JUMLAH_SOAL, mapel) in tka_pintu.pita_beranda()


def test_tautan_tka_tidak_ikut_disembunyikan_di_layar_sempit():
    gaya = funnel_style.GAYA_FUNNEL
    assert ".landing-topbar-st .funnel-nav-tka-st { display: inline-flex;" in gaya
    assert ".landing-nav-st:not(.funnel-nav-tka-st) { display: none; }" in gaya

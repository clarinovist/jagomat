"""Markup landing `/tka`: tombol, harga kelas, ilustrasi, janji data, CSP, dan `?dari=`."""
from __future__ import annotations

import base64
import hashlib
import json
import re

import pytest

import brand
import pantauan_asal
import tka_landing_pages as L
import web
from tka_landing_browser import SKRIP_TKA

HARGA = {"mini": 300_000, "private": 640_000}


def _halaman(harga=HARGA) -> str:
    return L.halaman(None, harga).decode("utf-8")


def _badan(isi: str) -> str:
    """Markup tanpa stylesheet dan skrip: hanya yang dibaca pengunjung."""
    badan = isi.split("<body", 1)[1]
    return re.sub(r"<script\b[^>]*>.*?</script>", "", badan, flags=re.S)


def test_semua_tombol_tryout_berupa_href_statis():
    tombol = re.findall(r"<a [^>]*data-tka-tryout[^>]*>", _halaman())
    assert len(tombol) == 4  # pembuka, paket, penutup, lekat
    assert all('href="/tka/tryout/1"' in t for t in tombol)


def test_isi_dan_tombol_ada_tanpa_js():
    badan = _badan(_halaman())
    assert "Harga sebuah tas Rp150.000" in badan
    lembar = badan.split('id="tka-lembar"', 1)[1].split("</section>", 1)[0]
    assert 'href="/tka/tryout/1"' in lembar


def test_dari_diteruskan_ke_tombol():
    hasil = pantauan_asal.teruskan_sumber(L.halaman(None, HARGA), "iklan").decode("utf-8")
    tombol = re.findall(r"<a [^>]*data-tka-tryout[^>]*>", hasil)
    assert tombol and all('href="/tka/tryout/1?dari=iklan"' in t for t in tombol)


def test_tautan_relatif_tanpa_domain():
    badan = _badan(_halaman())
    assert 'href="https://' not in badan
    for jalur in ("/masuk", "/syarat-penggunaan", "/kebijakan-privasi"):
        assert f'href="{jalur}"' in badan


@pytest.mark.parametrize("terlarang", (
    "Cek Kemampuan", "Peta Kemampuan", "49.000", "testimoni", "hitung mundur", "Draf",
    "window.claude", "claude:search", "dibuat Jagomat untuk contoh",
))
def test_tidak_memuat_yang_dilarang(terlarang):
    badan = _badan(_halaman())
    assert terlarang.lower() not in badan.lower()
    assert terlarang not in SKRIP_TKA


def test_harga_kelas_dari_argumen():
    badan = _badan(_halaman({"mini": 350_000, "private": 720_000}))
    for teks in ("Rp350.000", "Rp720.000", "Rp43.750 per pertemuan", "setara Rp90.000 per pertemuan"):
        assert teks in badan
    assert "Rp300.000" not in badan and "Rp640.000" not in badan


@pytest.mark.parametrize("harga", (
    None, {}, {"mini": 300_000}, {"mini": 300_000, "private": None},
    {"mini": 300_000, "private": 0}, {"mini": "300000", "private": 640_000},
))
def test_harga_tidak_lengkap_bagian_kelas_hilang(harga):
    badan = _badan(_halaman(harga))
    assert "Kalau anak lebih nyaman ditemani Guru" not in badan
    assert "Mini Class" not in badan and "per pertemuan" not in badan


def test_ilustrasi_dua_anak_memakai_sebaran_30_soal():
    for _, kelompok, _ in L.ANAK:
        assert [k[2] for k in kelompok] == [11, 17, 2]
        assert sum(k[1] for k in kelompok) == 18
    badan = _badan(_halaman())
    for teks in ("4 dari 11", "13 dari 17", "1 dari 2", "10 dari 11", "6 dari 17", "2 dari 2"):
        assert f"<span>{teks}</span>" in badan
    assert '<p class="tka-kecil">Contoh ilustrasi, bukan hasil anak sungguhan.</p>' in badan


def test_faq_data_menyebut_simpanan_di_hp():
    butir = _badan(_halaman()).split("Data apa yang disimpan?", 1)[1].split("</details>", 1)[0]
    for teks in ("hanya tersimpan di HP yang dipakai", "tidak dikirim ke Jagomat", "nama panggilan anak",
                 'href="/kebijakan-privasi"'):
        assert teks in butir
    assert "jawaban anak." not in butir


def test_tanpa_form_dan_maskot_terdaftar():
    badan = _badan(_halaman())
    assert "<form" not in badan
    for sumber in re.findall(r'src="/aset/([^"]+)"', badan):
        assert sumber in brand.ASET, sumber


def test_data_kuis_sah_dan_skrip_berhash_csp():
    isi = L.halaman(None, HARGA)
    blok = re.search(rb'<script type="application/json" id="tka-kuis">(.*?)</script>', isi, re.S).group(1)
    assert [s["materi"] for s in json.loads(blok)] == ["Persen", "Pecahan senilai", "Membaca data"]
    assert b"<" not in blok
    sidik = base64.b64encode(hashlib.sha256(SKRIP_TKA.encode("utf-8")).digest()).decode("ascii")
    assert f"<script>{SKRIP_TKA}</script>".encode("utf-8") in isi
    assert f"'sha256-{sidik}'" in web.csp_tautan(isi)


def test_skrip_tanpa_jaringan_dan_innerhtml():
    for terlarang in ("innerHTML", "fetch(", "localStorage", "XMLHttpRequest", "eval("):
        assert terlarang not in SKRIP_TKA

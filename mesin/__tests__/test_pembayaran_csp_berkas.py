"""CSP formulir unggah bukti Pembayaran (`SKRIP_BERKAS`) di jalur kirim privat murid.

`SKRIP_BERKAS` sudah inline di HTML (`pembayaran_pages._form_unggah`), jadi browser hanya menjalankannya bila hash
isi skripnya ada di `script-src`. Unit memakai penangan pengganti (byte persis, positif dan negatif); HTTP memakai
server loopback `harian_kit` dengan data sintetis dan membaca skrip dari respons, bukan dari konstanta.
"""
from __future__ import annotations

import base64
import hashlib
import io
import re

import pytest

import offline_browser
import pembayaran_pages
import web
from harian_kit import M, buat, buat_murid, hidup, jam, minta_mentah, mati, server  # noqa: F401

SKRIP_BERKAS = pembayaran_pages.SKRIP_BERKAS
ISI_SKRIP_BERKAS = SKRIP_BERKAS[len("<script>"):-len("</script>")]


def _hash_csp(teks: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(teks.encode("utf-8")).digest()).decode("ascii") + "'"


HASH_BERKAS = _hash_csp(ISI_SKRIP_BERKAS)


class _PenangahUji:
    """Penangan HTTP minimal: `Penangan._kirim_privat` asli dijalankan atas objek ini dan header dicatat."""

    def __init__(self):
        self.header = {}
        self.wfile = io.BytesIO()
        # Penangan asli selalu punya jalur permintaan; _kirim_privat membacanya untuk tema anak.
        self.path = "/murid/pesanan"

    def send_response(self, kode, *_):
        self.kode = kode

    def send_header(self, nama, nilai):
        self.header[nama] = nilai

    def end_headers(self):
        pass

    def kirim(self, isi: bytes) -> str:
        web.Penangan._kirim_privat(self, isi)
        return self.header["Content-Security-Policy"]


def _csp_untuk(isi: bytes) -> str:
    return _PenangahUji().kirim(isi)


def _arahan_script_src(csp: str) -> str:
    return next(arahan for arahan in csp.split(";") if arahan.strip().startswith("script-src"))


def _halaman(skrip: str) -> bytes:
    return ("<!doctype html><html><body><p>Pembayaran</p>" + skrip + "</body></html>").encode("utf-8")


# --- unit: byte persis -------------------------------------------------------------------

def test_csp_mengizinkan_isi_skrip_berkas_bila_markupnya_ada_di_respons():
    # Arrange
    isi = _halaman(SKRIP_BERKAS)

    # Act
    csp = _csp_untuk(isi)

    # Assert
    assert HASH_BERKAS in _arahan_script_src(csp)
    assert "'sha256-" + offline_browser.HASH_OFFLINE + "'" in _arahan_script_src(csp)


def test_csp_tanpa_hash_berkas_bila_markup_tidak_ada_di_respons():
    # Arrange
    isi = _halaman("<p>tanpa formulir unggah</p>")

    # Act
    csp = _csp_untuk(isi)

    # Assert
    assert HASH_BERKAS not in csp


def test_csp_tanpa_hash_berkas_bila_markup_beda_satu_karakter():
    # Arrange
    assert SKRIP_BERKAS.count("'change'") == 1
    ubah = SKRIP_BERKAS.replace("'change'", "'chang'")

    # Act
    csp = _csp_untuk(_halaman(ubah))

    # Assert
    assert ubah != SKRIP_BERKAS
    assert HASH_BERKAS not in csp


def test_isi_skrip_hanya_teks_di_antara_tag_pembuka_dan_penutup():
    assert web._isi_skrip(SKRIP_BERKAS) == ISI_SKRIP_BERKAS


def test_isi_skrip_menolak_markup_yang_bukan_satu_blok_skrip():
    with pytest.raises(ValueError):
        web._isi_skrip("<p>bukan skrip</p>")
    with pytest.raises(ValueError):
        web._isi_skrip("<script>tanpa penutup")


# --- HTTP: halaman tagihan murid lewat server nyata --------------------------------------

def _skrip_berkas_di_halaman(isi: str) -> str:
    """Teks `<script>` yang memuat `.by-input-berkas`, diambil dari HTML respons."""
    blok = re.findall(r"<script>(.*?)</script>", isi, re.S)
    return next(teks for teks in blok if ".by-input-berkas" in teks)


def test_tagihan_murid_lewat_http_mengizinkan_skrip_unggah_berhash(hidup):
    # Arrange
    murid = buat_murid(hidup, "murid-a", "Anak Alfa")
    buat(hidup, murid, "bulanan")

    # Act
    kode, isi, tajuk = minta_mentah(hidup, M, murid.akun)

    # Assert
    assert kode == 200
    assert pembayaran_pages.SKRIP_BERKAS in isi
    skrip_respons = _skrip_berkas_di_halaman(isi)
    assert skrip_respons == ISI_SKRIP_BERKAS
    assert _hash_csp(skrip_respons) in _arahan_script_src(tajuk["Content-Security-Policy"])

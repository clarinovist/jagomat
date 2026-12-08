"""Bilah atas produk di layar alur pembelian kelas: teks dua baris, escape, dan kapan bilah murid bawaan tetap.

Fungsi murni (`kelas_bilah`) dan render layar Ringkasan dan Pilih kelas, plus HTTP nyata untuk kartu jadwal di /murid/paket.
Data sintetis; bilah Terdaftar ada di `test_kelas_terdaftar.py`.
"""
from __future__ import annotations

import pytest

import kelas_bilah as bilah
import kelas_pilih_kelas as pilih
import kelas_ringkasan as ringkasan
import paket_belajar_katalog as k
from kelas_alur_kit import buat_guru, buat_kelompok, kartu, lunaskan, siapkan_jadwal
from kelas_http_kit import buat_dan_unggah, buat_murid, jam, kidup, kmati, minta_mentah, server  # noqa: F401

M = "/murid/paket"
BILAH_PRODUK = '<header class="murid-topbar-st by-topbar"'  # markup bilah produk; kata by-topbar juga ada di CSS


@pytest.fixture()
def siap(kidup):  # noqa: F811
    siapkan_jadwal()
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    return kidup


# --- fungsi murni ----------------------------------------------------------------------------

def test_untuk_nama_memakai_anak_bila_nama_kosong():
    assert bilah.untuk_nama("Raka") == "Untuk Raka"
    assert bilah.untuk_nama("") == "Untuk anak"


def test_label_produk_dengan_dan_tanpa_nama_anak():
    assert bilah.label_produk(k.KODE_MINI, "Raka") == "Mini Class · Raka"
    assert bilah.label_produk(k.KODE_PRIVATE) == "Kelas private"


def test_bilah_pilih_kartu_mini_mengalahkan_private():
    assert bilah.bilah_pilih("Raka", ("kelompok",), False, "<div>private</div>") == ("Mini Class", "Untuk Raka")


def test_bilah_pilih_menunggu_kelompok_dihitung_sebagai_kartu_mini():
    assert bilah.bilah_pilih("Raka", (), True, "") == ("Mini Class", "Untuk Raka")


def test_bilah_pilih_hanya_kartu_private_dan_nama_kosong_memakai_anak():
    assert bilah.bilah_pilih("", (), False, "<div>private</div>") == ("Kelas private", "Untuk anak")


def test_bilah_pilih_tanpa_kartu_jadwal_tetap_bilah_bawaan():
    assert bilah.bilah_pilih("Raka", (), False, "") is None


# --- render layar ------------------------------------------------------------------------------

def test_ringkasan_memakai_bilah_ringkasan_dengan_label_dan_nama():
    isi = ringkasan.halaman_ringkasan("Raka", kartu("mini"), token="tok", tautan_pilih="/murid/paket/pilih").decode()
    assert BILAH_PRODUK in isi
    assert "<b>Ringkasan</b><span>Mini Class · Raka</span>" in isi
    assert "Halaman Ayah/Bunda" not in isi


def test_pilih_kelas_memakai_bilah_daftar_kelas_untuk_anak():
    isi = pilih.halaman_pilih("Raka", [kartu("private"), kartu("mini")], hemat=False,
                              tautan_peta="/murid/pesanan").decode()
    assert "<b>Daftar kelas</b><span>Untuk Raka</span>" in isi
    assert "Halaman Ayah/Bunda" not in isi


def test_nama_anak_di_bilah_di_escape_tanpa_escape_ganda():
    isi = ringkasan.halaman_ringkasan("<script>x</script>", kartu("private"), token="tok",
                                      tautan_pilih="/murid/paket/pilih").decode()
    assert "<script>x" not in isi and "&lt;script&gt;" in isi and "&amp;lt;script" not in isi


# --- HTTP: kartu jadwal di /murid/paket ------------------------------------------------------------

def test_daftar_paket_dengan_kartu_mini_memakai_bilah_mini_class(siap):
    lunaskan(buat_dan_unggah(siap, siap.a, "mini"))
    buat_kelompok(buat_guru("pengajar-alfa"))
    kode, isi, _ = minta_mentah(siap, M, siap.a.akun)
    assert kode == 200 and "<b>Mini Class</b><span>Untuk Anak Alfa</span>" in isi
    assert "Halaman Ayah/Bunda" not in isi


def test_daftar_paket_dengan_kartu_private_memakai_bilah_kelas_private(siap):
    lunaskan(buat_dan_unggah(siap, siap.a, "private"))
    kode, isi, _ = minta_mentah(siap, M, siap.a.akun)
    assert kode == 200 and "<b>Kelas private</b><span>Untuk Anak Alfa</span>" in isi


def test_daftar_paket_tanpa_kartu_jadwal_tetap_bilah_bawaan(siap):
    kode, isi, _ = minta_mentah(siap, M, siap.a.akun)
    assert kode == 200 and BILAH_PRODUK not in isi and "Halaman Ayah/Bunda" in isi

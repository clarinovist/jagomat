"""Penanda "Langkah N dari 4 · <nama>": fungsi murni, dan kemunculannya di halaman Bayar dan Jadwal lewat HTTP nyata.

Layar Ringkasan dan Terdaftar diuji di berkasnya masing-masing; berkas ini mengunci penanda dan dua titik sisipnya.
"""
from __future__ import annotations

import re

import pytest

import kelas_langkah as langkah
import kelas_private_pages as priv
from kelas_alur_kit import buat_guru, buat_kelompok, lunaskan, siapkan_jadwal
from kelas_http_kit import buat, buat_dan_unggah, buat_murid, jam, kidup, kmati, minta_mentah, server  # noqa: F401

M = "/murid/paket"


@pytest.fixture()
def siap(kidup):  # noqa: F811
    siapkan_jadwal()
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    return kidup


def teks(isi: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", isi))


@pytest.mark.parametrize("nomor,nama", [(1, "Ringkasan"), (2, "Bayar"), (3, "Jadwal"), (4, "Terdaftar")])
def test_penanda_menyebut_langkah_dan_nama(nomor, nama):
    isi = langkah.penanda_langkah(nomor)
    assert f"Langkah {nomor} dari 4 · {nama}" in teks(isi)


@pytest.mark.parametrize("nomor", [1, 2, 3, 4])
def test_penanda_menandai_tepat_satu_langkah_sekarang(nomor):
    isi = langkah.penanda_langkah(nomor)
    assert isi.count('aria-current="step"') == 1
    assert re.search(r'<li class="lg-langkah-aktif" aria-current="step"><span class="ceria-sr">%d ' % nomor, isi) is not None


@pytest.mark.parametrize("nomor", [1, 2, 3, 4])
def test_penanda_menyalakan_bar_sampai_langkah_sekarang(nomor):
    isi = langkah.penanda_langkah(nomor)
    assert isi.count('<li class="lg-langkah-aktif"') == nomor
    assert isi.count("<li>") == 4 - nomor


def test_penanda_nama_kustom_menggantikan_keterangan_dan_di_escape():
    assert "Langkah 3 dari 4 · Kelompok" in teks(langkah.penanda_langkah(langkah.JADWAL, "Kelompok"))
    isi = langkah.penanda_langkah(langkah.JADWAL, "<b>Kelompok</b>")
    assert "<b>Kelompok</b>" not in isi and "&lt;b&gt;Kelompok&lt;/b&gt;" in isi


def test_css_bar_langkah_tanpa_pil_berwarna_dan_tanpa_kelas_selesai():
    from harian_langganan_style import GAYA_LANGGANAN_HARIAN as gaya
    assert ".lg-langkah li.lg-langkah-aktif" in gaya and "grid-template-columns: repeat(4, 1fr)" in gaya
    assert "lg-selesai" not in gaya


@pytest.mark.parametrize("nomor", [0, 5, -1])
def test_penanda_menolak_nomor_di_luar_rentang(nomor):
    with pytest.raises(ValueError):
        langkah.penanda_langkah(nomor)


def test_halaman_bayar_menampilkan_langkah_dua(siap):
    assert buat(siap, siap.a, "mini")[0] == 303
    kode, isi, _ = minta_mentah(siap, M + "/tagihan?kode=mini", siap.a.akun)
    assert kode == 200 and "Langkah 2 dari 4 · Bayar" in teks(isi)


def test_daftar_paket_dengan_kartu_pilih_jadwal_menampilkan_langkah_tiga(siap):
    order_id = buat_dan_unggah(siap, siap.a, "mini")
    lunaskan(order_id)
    buat_kelompok(buat_guru("pengajar-alfa"))
    kode, isi, _ = minta_mentah(siap, M, siap.a.akun)
    assert kode == 200 and "Pilih kelompok Mini Class" in teks(isi)
    assert "Langkah 3 dari 4 · Kelompok" in teks(isi)


def test_daftar_paket_tanpa_kartu_pilih_jadwal_tanpa_penanda(siap):
    kode, isi, _ = minta_mentah(siap, M, siap.a.akun)
    assert kode == 200 and "Langkah 3 dari 4" not in teks(isi)


def test_kartu_pola_private_menandai_langkah_tiga():
    isi = priv.kartu_pola(None, lambda aksi: "t")
    assert "Langkah 3 dari 4 · Jadwal" in teks(isi)
    assert '<li class="lg-langkah-aktif" aria-current="step"><span class="ceria-sr">3 Jadwal</span></li>' in isi


def test_daftar_paket_private_belum_terjadwal_menampilkan_langkah_tiga(siap):
    order_id = buat_dan_unggah(siap, siap.a, "private")
    lunaskan(order_id)
    kode, isi, _ = minta_mentah(siap, M, siap.a.akun)
    assert kode == 200 and "Hari (pilih 2)" in teks(isi)
    assert "Langkah 3 dari 4 · Jadwal" in teks(isi)

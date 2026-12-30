"""Berkas PDF bahan TKA (allowlist, awalan %PDF-) dan halaman "Bahan TKA kelas 6". Data sintetis."""
import re

import pytest

import tka_bahan
import tka_bahan_pages
from test_tka_soal import PDF, pasang_pdf

TERLARANG = ("Cek Kemampuan", "Peta Kemampuan", "49.000")


@pytest.fixture
def folder(tmp_path, monkeypatch):
    tujuan = tmp_path / "tka"
    pasang_pdf(monkeypatch, tujuan)
    return tujuan


def test_daftar_berkas_empat_ringkasan_dan_panduan():
    assert list(tka_bahan.BERKAS) == [
        "pecahan-persen", "keliling-luas", "satuan-volume", "membaca-data", "panduan-orang-tua"]


def test_berkas_allowlist_terbaca(folder):
    for kode in tka_bahan.BERKAS:
        assert tka_bahan.ada(kode) is True and tka_bahan.baca(kode) == PDF


@pytest.mark.parametrize("kode", [
    "rahasia", "", "../rahasia", "pecahan-persen/../rahasia", "pecahan-persen.pdf", "PECAHAN-PERSEN", "/etc/passwd",
])
def test_kode_di_luar_allowlist_ditolak_walau_berkasnya_ada(folder, kode):
    (folder / "rahasia.pdf").write_bytes(PDF)
    (folder.parent / "rahasia.pdf").write_bytes(PDF)
    assert tka_bahan.ada(kode) is False and tka_bahan.baca(kode) is None


@pytest.mark.parametrize("isi", [b"", b"PK\x03\x04", b"<html>", b" %PDF-"])
def test_bukan_pdf_ditolak(folder, isi):
    (folder / "membaca-data.pdf").write_bytes(isi)
    assert tka_bahan.ada("membaca-data") is False and tka_bahan.baca("membaca-data") is None


def _halaman(peran="orang_tua", tersedia=frozenset(tka_bahan.BERKAS), pratinjau=False) -> str:
    return tka_bahan_pages.halaman(peran, tersedia, pratinjau).decode("utf-8")


def test_halaman_memuat_tiga_tryout_ringkasan_dan_panduan():
    isi = _halaman()
    assert "Bahan TKA kelas 6" in isi and 'name="robots" content="noindex, nofollow"' in isi
    for nomor in (1, 2, 3):
        assert 'href="/tka/tryout/%d"' % nomor in isi
    for kode in tka_bahan.BERKAS:
        assert 'href="/tka/berkas/%s.pdf"' % kode in isi
    # Yang terlihat pengunjung: komentar CSS gaya bersama memang menyebut nama produk lain.
    terlihat = re.sub(r"<(style|script)\b.*?</\1>", "", isi, flags=re.S)
    for kata in TERLARANG:
        assert kata not in terlihat


@pytest.mark.parametrize("peran,kembali", [
    ("orang_tua", "/orang-tua"), ("murid", "/"), ("guru", "/"), ("admin", "/")])
def test_tautan_kembali_menurut_peran(peran, kembali):
    assert '<a class="aot-polos" href="%s">Kembali</a>' % kembali in _halaman(peran)


def test_bahan_belum_ada_hanya_terlihat_saat_pratinjau():
    ada = frozenset({"pecahan-persen"})
    pratinjau = _halaman(tersedia=ada, pratinjau=True)
    assert pratinjau.count("Belum ada berkas (pratinjau)") == 4 and "Membaca data" in pratinjau
    assert "/tka/berkas/membaca-data.pdf" not in pratinjau
    biasa = _halaman(tersedia=ada)
    assert "Belum ada berkas" not in biasa and "Membaca data" not in biasa and "Untuk Ayah/Bunda" not in biasa
    assert "/tka/berkas/pecahan-persen.pdf" in biasa

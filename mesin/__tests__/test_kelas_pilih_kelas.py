"""Layar "Pilih kelas" (`/murid/paket/pilih`): harga normal, kartu hemat Peta, gerbang, dan isolasi anak lewat HTTP nyata.

Data sintetis: anak fiktif, sakelar PAKET_BELAJAR lewat fixture `kidup`. Tanpa jaringan, tanpa data asli.
"""
from __future__ import annotations

import re

import pytest

import kelas_murid_http
import kelas_pilih_kelas as pilih
import pesanan_permukaan
import tirai_aksi
from kelas_alur_kit import kartu
from kelas_http_kit import buat_murid, jam, kidup, kmati, minta_mentah, peta_lunas_untuk, server  # noqa: F401

PILIH = "/murid/paket/pilih"
TAK_DIKENAL = "/murid/tidak-ada-rute"


@pytest.fixture()
def dua(kidup):  # noqa: F811
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    kidup.b = buat_murid(kidup, "murid-b", "Anak Beta")
    return kidup


def teks(isi: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", isi))


def _pilih(server_, murid):
    return minta_mentah(server_, PILIH, murid.akun)


# --- render murni ---------------------------------------------------------------------------

def test_render_menampilkan_nama_anak_dan_dua_kelas_dengan_harga_normal():
    isi = pilih.halaman_pilih("Raka", [kartu("private"), kartu("mini")], hemat=False,
                              tautan_peta="/murid/pesanan").decode()
    assert "Pilih kelas untuk Raka" in teks(isi)
    assert 'method="get"' in isi and 'action="/murid/paket/ringkasan"' in isi
    assert 'value="private"' in isi and 'value="mini"' in isi
    assert "Rp640.000" in teks(isi) and "Rp300.000" in teks(isi) and "Lanjut ke ringkasan" not in teks(isi) and ">Lanjut</button>" in isi


def test_render_tanpa_hemat_tanpa_teks_potongan_dan_tanpa_form_token():
    isi = pilih.halaman_pilih("Raka", [kartu("private")], hemat=False, tautan_peta="/murid/pesanan").decode()
    assert "Mau hemat" not in teks(isi) and "Rp49.000" not in teks(isi)
    assert 'name="token"' not in isi and 'method="post"' not in isi


def test_render_dengan_hemat_menaut_ke_peta_tanpa_menghalangi_pilihan():
    isi = pilih.halaman_pilih("Raka", [kartu("private")], hemat=True, tautan_peta="/murid/pesanan").decode()
    assert "Mau hemat Rp49.000? Beli Peta Kemampuan dulu" in teks(isi)
    assert 'href="/murid/pesanan"' in isi and "Lanjut ke ringkasan" not in teks(isi) and ">Lanjut</button>" in isi


def test_render_meng_escape_nama_anak():
    isi = pilih.halaman_pilih("<script>alert(1)</script>", [kartu("mini")], hemat=False,
                              tautan_peta="/murid/pesanan").decode()
    assert "<script>alert(1)</script>" not in isi and "&lt;script&gt;" in isi


def test_render_kartu_wajib_radio_agar_pilihan_tidak_kosong():
    isi = pilih.halaman_pilih("Raka", [kartu("private")], hemat=False, tautan_peta="/murid/pesanan").decode()
    assert 'name="kode"' in isi and "required" in isi


# --- HTTP ---------------------------------------------------------------------------------

def test_murid_melihat_kelas_dengan_harga_normal_dan_tautan_hemat(dua):
    kode, isi, _ = _pilih(dua, dua.a)
    assert kode == 200
    assert "Pilih kelas untuk Anak Alfa" in teks(isi) and "Rp640.000" in teks(isi) and "Rp300.000" in teks(isi)
    assert "Mau hemat Rp49.000?" in teks(isi)
    assert f'href="{pesanan_permukaan.RUTE_MURID.status}"' in isi


def test_peta_sudah_lunas_menyembunyikan_kartu_hemat(dua):
    peta_lunas_untuk(dua.a)
    kode, isi, _ = _pilih(dua, dua.a)
    assert kode == 200 and "Mau hemat" not in teks(isi) and "Pilih kelas untuk Anak Alfa" in teks(isi)


def test_anak_lain_tidak_pernah_tampil(dua):
    kode_a, isi_a, _ = _pilih(dua, dua.a)
    kode_b, isi_b, _ = _pilih(dua, dua.b)
    assert kode_a == 200 and kode_b == 200
    assert "Anak Beta" not in teks(isi_a) and "Anak Alfa" not in teks(isi_b)


def test_sakelar_mati_sama_dengan_rute_tak_dikenal(kmati):  # noqa: F811
    murid = buat_murid(kmati, "murid-a", "Anak Alfa")
    harap = minta_mentah(kmati, TAK_DIKENAL, murid.akun)[:2]
    assert minta_mentah(kmati, PILIH, murid.akun)[:2] == harap


def test_rekening_belum_dibuka_tanpa_isi_kelas(dua, monkeypatch):
    monkeypatch.setattr(kelas_murid_http, "_rekening", lambda: None)
    kode, isi, _ = _pilih(dua, dua.a)
    assert kode == 200 and "Belum dibuka" in teks(isi) and "Pilih kelas untuk" not in teks(isi)


def test_tirai_tertutup_tampil_kabar_tanpa_aksi(dua, monkeypatch):
    monkeypatch.setattr(tirai_aksi, "tertutup", lambda *_a, **_k: True)
    kode, isi, _ = _pilih(dua, dua.a)
    assert kode == 200 and "terkunci PIN" in teks(isi)
    assert 'name="token"' not in isi and 'action="/murid/paket/buat"' not in isi


def test_anonim_tidak_melihat_isi(server):  # noqa: F811
    kode, isi, _ = minta_mentah(server, PILIH, None)
    assert "Pilih kelas untuk" not in teks(isi)


def test_kartu_pilihan_bisa_diklik_dengan_centang_dan_radio_tetap_wajib():
    """Maintenance #3 (1 Des 2026): seluruh kartu = label, ada tanda centang besar, radio tetap required."""
    isi = pilih.halaman_pilih("Raka", [kartu("private"), kartu("mini")], hemat=False,
                              tautan_peta="/murid/pesanan").decode()
    pilihan = isi.split('<label class="lg-paket lg-pilihan lg-pilih-kartu">')[1:]
    assert len(pilihan) == 2
    assert all('type="radio" name="kode"' in x and " required" in x and 'class="lg-centang"' in x for x in pilihan)

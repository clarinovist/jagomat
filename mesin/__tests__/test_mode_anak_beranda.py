"""Beranda murid dalam mode anak: tombol panggil orang tua, tanpa ajakan halaman orang tua, dan nama anak tampil."""
import pytest

import akses_harian
import auth
import beranda_anak
import daftar_anak_gate
import database
import paket_belajar_gate
import sessions
from akun_ortu_kit import mulai
from test_akun_ortu_http import akun_anak, keluarga, minta, server  # noqa: F401  (fixture dipakai ulang)

PANGGIL = "Selesai, panggil Ayah/Bunda"
TAUTAN_ORTU = 'href="/murid/orang-tua"'
SANDI_UJI = "sandi-feby-12345"
AJAKAN = ("Bisa dibuka bersama Ayah/Bunda", "Belajar bareng guru", "Untuk Ayah/Bunda")


@pytest.fixture
def semua_ajakan(monkeypatch):
    """Hidupkan semua permukaan yang mengajak membuka halaman orang tua di beranda."""
    for modul in (daftar_anak_gate, paket_belajar_gate, akses_harian):
        monkeypatch.setattr(modul, "aktif", lambda: True)
    monkeypatch.setattr(beranda_anak, "peta_terbit", lambda *_: True)


def beranda(server, token) -> str:
    kode, isi, _ = minta(server, "/murid", token=token)
    assert kode == 200
    return isi


def test_sesi_biasa_masih_memuat_ajakan_orang_tua(server, keluarga, semua_ajakan):
    isi = beranda(server, sessions.buat_dari_principal(akun_anak(keluarga)))
    assert TAUTAN_ORTU in isi and all(ajakan in isi for ajakan in AJAKAN)
    assert '/keluar"' in isi
    assert PANGGIL not in isi and "/orang-tua/kunci" not in isi


def test_mode_anak_menampilkan_tombol_panggil_tanpa_ajakan(server, keluarga, semua_ajakan):
    isi = beranda(server, mulai(keluarga)[1])
    assert PANGGIL in isi and 'href="/orang-tua/kunci"' in isi
    assert TAUTAN_ORTU not in isi
    for ajakan in AJAKAN:
        assert ajakan not in isi
    assert 'action="/keluar"' not in isi and 'href="/keluar"' not in isi and "Tekan Keluar" not in isi


@pytest.mark.parametrize("mode", [True, False], ids=["mode_anak", "sesi_biasa"])
def test_akun_internal_disapa_dengan_nama_anak(server, keluarga, mode):
    akun = akun_anak(keluarga)
    token = mulai(keluarga)[1] if mode else sessions.buat_dari_principal(akun)
    isi = beranda(server, token)
    assert "Halo, Raka!" in isi
    assert akun.pengguna not in isi and "anak_" not in isi


def test_akun_internal_tanpa_anak_tidak_memuat_nama_acak(server):
    nama = "anak_" + "0" * 24
    auth.tambah_akun(nama, SANDI_UJI, "murid")
    isi = beranda(server, sessions.buat_dari_principal(auth.autentikasi(nama, SANDI_UJI)))
    assert "<h1>Halo</h1>" in isi and nama not in isi


def test_murid_biasa_tidak_berubah(server, semua_ajakan):
    with server.buka() as kon:
        database.tambah_siswa(kon, "feby", "P4", pemilik="guru")
    isi = beranda(server, sessions.buat_dari_principal(auth.autentikasi("feby", SANDI_UJI)))
    assert "Halo, feby!" in isi and TAUTAN_ORTU in isi and PANGGIL not in isi


def test_akun_siap_tidak_memperlihatkan_nama_acak(server, keluarga, monkeypatch):
    monkeypatch.setattr(daftar_anak_gate, "aktif", lambda: True)
    akun = akun_anak(keluarga)
    kode, isi, _ = minta(server, "/murid/akun-siap", token=sessions.buat_dari_principal(akun))
    assert kode == 404 and akun.pengguna not in isi

"""Panel Guru saat berkas datanya belum ada atau rusak: halaman tetap terbuka, tanpa 500, dan tanpa menulis apa pun.

Guru tidak boleh kehilangan seluruh panel hanya karena satu berkas bermasalah. Data sintetis dari test_guru_jadwal_http.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import admin_store
import database
import jadwal_store as js
import kelas_kit
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_jadwal_http import (  # noqa: F401
    ADMIN, KELAS_TIDAK_ADA, TIDAK_ADA, _hash, _pasang_versi_asing, _sesi_kelompok, berkas_catatan, jadwal,
)

DAFTAR_MURID = "/guru/murid"
DAFTAR = ("/guru", "/guru/jadwal-mengajar", DAFTAR_MURID, "/guru/kelas", "/guru/tugas-penilaian",
          "/guru/tugas-penilaian?tab=semua", "/guru/tugas-penilaian?tab=buat", "/guru/jadwal-tetap", "/akun")
RUSAK = b"bukan basis data " * 64
NAMA_GURU_A = ("Mini Alfa", "Anak Sintetis Alfa", "Anak Sintetis Beta")


def _buka_semua(server, daftar, akun=AKUN_A):
    """{jalur: isi}; setiap halaman wajib 200 dan tetap memakai bingkai Panel Guru."""
    hasil = {}
    for jalur in daftar:
        kode, isi, _ = server.minta(jalur, auth=akun)
        assert kode == 200, (jalur, kode)
        assert 'href="/guru/jadwal-mengajar"' in isi, jalur
        hasil[jalur] = isi
    return hasil


@pytest.mark.parametrize("keadaan", ["belum_dipasang", "rusak"])
def test_jadwal_admin_bermasalah_panel_tetap_terbuka(server, keadaan):
    if keadaan == "rusak":
        Path(admin_store.BAWAAN).write_bytes(RUSAK)
    _buka_semua(server, [jalur for jalur in DAFTAR if jalur != DAFTAR_MURID])
    # Kepemilikan murid tidak bisa diperiksa tanpa jadwal, jadi daftar dan detailnya tertutup seperti rute tak dikenal.
    acuan = server.minta(TIDAK_ADA, auth=AKUN_A)
    for jalur in (DAFTAR_MURID, KELAS_TIDAK_ADA, DAFTAR_MURID + "/kor_" + "0" * 32):
        assert server.minta(jalur, auth=AKUN_A)[:2] == acuan[:2], jalur


def test_data_belajar_belum_ada_nama_anak_diganti_teks_netral(server, jadwal, monkeypatch, tmp_path):
    monkeypatch.setattr(database, "BAWAAN", tmp_path / "latihan-tidak-ada.db")
    halaman = _buka_semua(server, ("/guru", "/guru/jadwal-mengajar", "/guru/kelas", "/guru/kelas/" + jadwal["kid_a"]))
    for jalur, isi in halaman.items():
        assert "Anak Sintetis Alfa" not in isi and "Anak Sintetis Beta" not in isi, jalur


def test_data_belajar_rusak_panel_tetap_terbuka(server, jadwal, monkeypatch, tmp_path):
    rusak = tmp_path / "latihan-rusak.db"
    rusak.write_bytes(RUSAK)
    monkeypatch.setattr(database, "BAWAAN", rusak)
    _buka_semua(server, ("/guru", "/guru/jadwal-mengajar", "/guru/kelas", "/guru/kelas/" + jadwal["kid_a"]))
    assert rusak.read_bytes() == RUSAK


@pytest.mark.parametrize("keadaan", ["belum_ada", "rusak", "versi_asing"])
def test_catatan_pertemuan_bermasalah_panel_tetap_terbuka_dan_berkas_utuh(server, jadwal, berkas_catatan, keadaan):
    if keadaan == "rusak":
        berkas_catatan.write_bytes(RUSAK)
    elif keadaan == "versi_asing":
        _pasang_versi_asing(berkas_catatan)
    sebelum = _hash(berkas_catatan) if berkas_catatan.exists() else None
    beranda = _buka_semua(server, DAFTAR + ("/guru/kelas/" + jadwal["kid_a"],))["/guru"]
    if keadaan == "belum_ada":  # berkas yang tak terbaca tidak boleh memunculkan tagihan laporan karangan
        assert '"/guru/pertemuan/%d"' % _sesi_kelompok(jadwal["kid_a"], 1)["id"] in beranda
    assert (_hash(berkas_catatan) if berkas_catatan.exists() else None) == sebelum


def test_guru_lain_tidak_melihat_jadwal_murid_atau_kelas_guru_ini(server, jadwal):
    milik_a = " ".join(_buka_semua(server, DAFTAR).values())
    assert all(nama in milik_a for nama in NAMA_GURU_A)
    for jalur, isi in _buka_semua(server, DAFTAR, AKUN_B).items():
        bocor = [teks for teks in NAMA_GURU_A + (jadwal["kid_a"], jadwal["ord_alfa"], jadwal["ord_beta"]) if teks in isi]
        assert not bocor, (jalur, bocor)
        assert '"/guru/pertemuan/%d"' % _sesi_kelompok(jadwal["kid_a"], 1)["id"] not in isi, jalur


def test_pertemuan_dibatalkan_tidak_tampil_sebagai_pertemuan_aktif_di_detail_kelas(server, jadwal):
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        js.batalkan_pertemuan(kon, ADMIN, _sesi_kelompok(jadwal["kid_a"], 2)["id"], batal=True, sekarang=kelas_kit.KINI)
        kon.commit()
    jalur = "/guru/kelas/" + jadwal["kid_a"]
    isi = _buka_semua(server, (jalur,))[jalur]
    assert "Pertemuan 2 · " not in isi and "Pertemuan 1 · " in isi and "Pertemuan 3 · " in isi

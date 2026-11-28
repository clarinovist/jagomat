"""Pembaca catatan sesi untuk orang tua (D1): hanya terkirim, hanya anak itu, tanpa id. Data sintetis."""
from __future__ import annotations

import sqlite3

import pytest

import guru_catatan_dasar as dasar
import guru_catatan_ortu as ortu

KUNCI = "kor_" + "c" * 32 + ":4"
GURU = "akun_" + "d" * 32
MULAI = "2026-12-10T09:00:00"
KUNCI_ANAK = {"ke", "mulai", "materi", "catatan", "catatan_kelompok", "nama_guru"}


@pytest.fixture()
def berkas(tmp_path, monkeypatch):
    tujuan = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(dasar.ENV_DB, str(tujuan))
    return tujuan


def _catat(siswa_ids_catatan, status, kelompok=None, mulai=MULAI, ke=4):
    baris = dasar.bentuk_baris(pertemuan_ref=KUNCI, mulai=mulai, pertemuan_ke=ke, guru_akun=GURU,
                               materi=["Membandingkan bilangan 4 angka"], catatan_anak_ortu=siswa_ids_catatan,
                               catatan_kelompok=kelompok, status=status, dibuat="2026-12-10T10:00:00")
    return dasar.catat(baris)


def test_tanpa_catatan_terkirim_hasilnya_none(berkas):
    _catat({1: "Masih draf"}, status="draf")

    assert ortu.catatan_terakhir(1) is None


def test_tanpa_berkas_hasilnya_none_dan_berkas_tidak_dibuat(berkas):
    assert ortu.catatan_terakhir(1) is None
    assert not berkas.exists()


def test_catatan_terkirim_dikembalikan_tanpa_id_dan_berisi_isi_anak(berkas):
    _catat({1: "Sudah bisa membandingkan dengan melihat ribuan dulu."}, status="terkirim", ke=4)

    hasil = ortu.catatan_terakhir(1)

    assert set(hasil) == KUNCI_ANAK
    assert hasil["ke"] == 4
    assert hasil["mulai"] == MULAI
    assert hasil["materi"] == ["Membandingkan bilangan 4 angka"]
    assert hasil["catatan"] == "Sudah bisa membandingkan dengan melihat ribuan dulu."
    assert hasil["catatan_kelompok"] is None
    assert hasil["nama_guru"] is None


def test_draf_tidak_pernah_tampil_ke_orang_tua(berkas):
    _catat({1: "Catatan draf belum dikirim"}, status="draf")

    assert ortu.catatan_terakhir(1) is None


def test_kirim_terakhir_tetap_tampil_saat_draf_baru_ditulis(berkas):
    _catat({1: "A"}, status="terkirim")
    _catat({1: "B draf"}, status="draf")

    assert ortu.catatan_terakhir(1)["catatan"] == "A"


def test_kirim_baru_menggantikan_yang_sebelumnya(berkas):
    _catat({1: "A"}, status="terkirim")
    _catat({1: "C"}, status="terkirim")

    assert ortu.catatan_terakhir(1)["catatan"] == "C"


def test_mini_orang_tua_hanya_melihat_kalimat_anaknya_dan_materi_kelompok(berkas):
    # Arrange: dua anak di satu kelompok; masing-masing punya kalimat sendiri.
    _catat({1: "Kalimat Alfa", 2: "Kalimat Beta"}, status="terkirim", kelompok="Materi kelompok bersama")

    # Act
    hasil = ortu.catatan_terakhir(1)

    # Assert
    assert hasil["catatan"] == "Kalimat Alfa"
    assert hasil["catatan_kelompok"] == "Materi kelompok bersama"
    assert "Kalimat Beta" not in str(hasil)


def test_siswa_lain_tanpa_catatan_tidak_mendapat_isi_orang_lain(berkas):
    _catat({1: "Hanya untuk Alfa"}, status="terkirim")

    assert ortu.catatan_terakhir(2) is None


@pytest.mark.parametrize("siswa_id", [0, -1, "1", True, None])
def test_siswa_id_tidak_sah_ditolak(berkas, siswa_id):
    with pytest.raises(ValueError):
        ortu.catatan_terakhir(siswa_id)


def test_versi_skema_asing_menjadi_galat_catatan(berkas):
    _catat({1: "A"}, status="terkirim")
    kon = sqlite3.connect(str(berkas))
    try:
        kon.execute("PRAGMA user_version = 99")
        kon.commit()
    finally:
        kon.close()

    with pytest.raises(dasar.GalatCatatanSesi):
        ortu.catatan_terakhir(1)

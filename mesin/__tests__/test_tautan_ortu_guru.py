"""Kirim ulang tautan oleh guru: hanya anak yang diampu, tanpa putar, dan respons sama untuk tak berhak (data sintetis)."""

import types

import pytest

import database
import tautan_ortu_dasar as dasar
import tautan_ortu_guru as guru
import tautan_ortu_token as tok

OLEH_ADMIN = "akun_" + "3" * 32
GURU = types.SimpleNamespace(id_akun="akun_" + "4" * 32, pengguna="guru-uji", peran="guru", revisi_auth=1)
GURU_LAIN = types.SimpleNamespace(id_akun="akun_" + "5" * 32, pengguna="guru-lain", peran="guru", revisi_auth=1)
ADMIN = types.SimpleNamespace(id_akun=OLEH_ADMIN, pengguna="admin-uji", peran="admin", revisi_auth=1)


@pytest.fixture
def lingkungan(tmp_path, monkeypatch):
    monkeypatch.setenv(tok.ENV_KUNCI, "ef" * 32)
    path_tautan = tmp_path / "tautan-ortu.db"
    monkeypatch.setenv(dasar.ENV_DB, str(path_tautan))
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    with database.buka(utama) as kon:
        anak = database.tambah_siswa(kon, "Raka Sintetis", pemilik="guru-uji")
        anak_orang_lain = database.tambah_siswa(kon, "Sari Sintetis", pemilik="guru-lain")
    return types.SimpleNamespace(utama=utama, tautan=path_tautan, anak=anak, anak_lain=anak_orang_lain)


def _kirim_ulang(lg, principal, siswa_id):
    return guru.tautan_untuk_kirim_ulang(principal, siswa_id, path_db=lg.utama, path_tautan=lg.tautan,
                                         kini="2026-11-28T10:00:00")


def test_guru_pengampu_mendapat_tautan_tetap_dan_tidak_memutar(lingkungan):
    # Arrange
    lama = dasar.pastikan_tautan(lingkungan.anak, OLEH_ADMIN, path=lingkungan.tautan, kini="2026-11-28T09:00:00")

    # Act
    pertama = _kirim_ulang(lingkungan, GURU, lingkungan.anak)
    kedua = _kirim_ulang(lingkungan, GURU, lingkungan.anak)

    # Assert
    assert pertama == lama == kedua
    assert dasar.siswa_dari_token(lama, path=lingkungan.tautan) == lingkungan.anak


def test_guru_pengampu_tanpa_tautan_mendapat_yang_pertama_secara_idempoten(lingkungan):
    # Act
    pertama = _kirim_ulang(lingkungan, GURU, lingkungan.anak)
    kedua = _kirim_ulang(lingkungan, GURU, lingkungan.anak)

    # Assert
    assert pertama == kedua
    assert dasar.siswa_dari_token(pertama, path=lingkungan.tautan) == lingkungan.anak


def test_guru_bukan_pengampu_ditolak_tanpa_membuat_tautan(lingkungan):
    # Act
    hasil = _kirim_ulang(lingkungan, GURU, lingkungan.anak_lain)

    # Assert
    assert hasil is None
    assert dasar.tautan_aktif(lingkungan.anak_lain, path=lingkungan.tautan) is None


def test_anak_tidak_ada_sama_dengan_bukan_pengampu(lingkungan):
    # Act / Assert
    assert _kirim_ulang(lingkungan, GURU, lingkungan.anak + 999) is None


def test_peran_bukan_guru_ditolak_meski_pemilik_cocok(lingkungan):
    # Act / Assert
    assert _kirim_ulang(lingkungan, ADMIN, lingkungan.anak) is None
    assert dasar.tautan_aktif(lingkungan.anak, path=lingkungan.tautan) is None


def test_guru_lain_dengan_nama_berbeda_tidak_berhak(lingkungan):
    # Act / Assert
    assert _kirim_ulang(lingkungan, GURU_LAIN, lingkungan.anak) is None

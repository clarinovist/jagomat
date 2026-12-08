"""Riwayat status guru di detail guru tampil sebagai garis waktu (aksi, waktu, oleh, revisi), bukan tabel."""

import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_guru_rumah_pages as rumah  # noqa: E402


def test_riwayat_guru_tampil_sebagai_garis_waktu_tanpa_tabel():
    # Arrange
    jurnal = (SimpleNamespace(aksi="nonaktifkan", oleh="admin-contoh", pada=datetime(2026, 12, 1, 14, 0), revisi=2),)
    data = SimpleNamespace(jurnal=jurnal, gagal_jurnal=False, riwayat_tambahan=(), guru=SimpleNamespace(id_akun="akun_contoh"))

    # Act
    isi = rumah._riwayat(data, {})

    # Assert
    assert '<ol class="admin-perjalanan">' in isi
    assert "Nonaktifkan" in isi and "revisi 2" in isi
    assert "<table" not in isi


def test_riwayat_guru_kosong_tetap_menampilkan_keadaan_kosong():
    # Arrange
    data = SimpleNamespace(jurnal=(), gagal_jurnal=False, riwayat_tambahan=(), guru=SimpleNamespace(id_akun="akun_contoh"))

    # Act
    isi = rumah._riwayat(data, {})

    # Assert
    assert "Belum ada riwayat" in isi and "<dl" not in isi


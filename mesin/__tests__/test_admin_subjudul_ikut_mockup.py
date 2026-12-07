"""Subjudul halaman admin ikut mockup: Riwayat admin, Langganan lama, dan Sakelar fitur."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pages  # noqa: E402

SUBJUDUL_RIWAYAT = "Semua tindakan pengelola yang tercatat sejak fitur riwayat aktif."
SUBJUDUL_LANGGANAN = "Model berlangganan lama. Baca-saja sampai langganan aktif terakhir habis."
SUBJUDUL_SAKELAR = "Semua sakelar dalam satu halaman, dikelompokkan per area. Mati = fitur tersembunyi, data tidak dihapus."


def test_subjudul_riwayat_admin_mengikuti_mockup():
    # Arrange
    seksi = "riwayat"

    # Act
    judul, subjudul = admin_pages._judul_section(seksi)

    # Assert
    assert judul == "Riwayat admin"
    assert subjudul == SUBJUDUL_RIWAYAT


def test_subjudul_langganan_lama_mengikuti_mockup():
    # Arrange
    seksi = "langganan"

    # Act
    judul, subjudul = admin_pages._judul_section(seksi)

    # Assert
    assert judul == "Langganan lama"
    assert subjudul == SUBJUDUL_LANGGANAN


def test_subjudul_sakelar_fitur_operasional_mengikuti_mockup():
    # Arrange
    seksi = "operasional"

    # Act
    judul, subjudul = admin_pages._judul_section(seksi)

    # Assert
    assert judul == "Sakelar fitur"
    assert subjudul == SUBJUDUL_SAKELAR


def test_subjudul_sakelar_fitur_seksi_sakelar_mengikuti_mockup():
    # Arrange
    seksi = "sakelar"

    # Act
    judul, subjudul = admin_pages._judul_section(seksi)

    # Assert
    assert judul == "Sakelar fitur"
    assert subjudul == SUBJUDUL_SAKELAR


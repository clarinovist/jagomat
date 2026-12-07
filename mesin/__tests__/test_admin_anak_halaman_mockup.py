"""Daftar Anak & orang tua: jumlah baris per halaman ikut mockup admin (10 baris)."""

import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_baca as B  # noqa: E402

BARIS_PER_HALAMAN_MOCKUP = 10


def test_daftar_anak_tampil_sepuluh_baris_per_halaman_bawaan():
    # Arrange
    bawaan = inspect.signature(B.baca_daftar).parameters["per_halaman"].default

    # Act / Assert
    assert bawaan == BARIS_PER_HALAMAN_MOCKUP
    assert B.BATAS_BARIS == BARIS_PER_HALAMAN_MOCKUP

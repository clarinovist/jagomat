"""Pemakaian guru di detail guru: batang sesi dibuat per minggu, tinggi relatif terhadap minggu terbanyak."""

import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_guru_rumah_pages as rumah  # noqa: E402


def test_batang_pemakaian_tinggi_relatif_terhadap_minggu_terbanyak():
    # Arrange
    minggu = [
        SimpleNamespace(senin=date(2026, 11, 2), sesi_dibuat=0),
        SimpleNamespace(senin=date(2026, 11, 9), sesi_dibuat=2),
        SimpleNamespace(senin=date(2026, 11, 16), sesi_dibuat=4),
    ]

    # Act
    isi = rumah._batang_pemakaian(minggu)

    # Assert
    assert isi.count('class="admin-batang-isi"') == 3
    assert 'style="height:0%"' in isi and 'style="height:50%"' in isi and 'style="height:100%"' in isi


def test_batang_pemakaian_tanpa_sesi_tidak_membagi_nol():
    # Arrange
    minggu = [SimpleNamespace(senin=date(2026, 11, 2), sesi_dibuat=0)]

    # Act
    isi = rumah._batang_pemakaian(minggu)

    # Assert
    assert 'style="height:0%"' in isi


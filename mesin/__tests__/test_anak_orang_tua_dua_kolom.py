"""Kartu Kontak orang tua dan Halaman orang tua berdampingan dua kolom (mockup grid2), tanpa render data nyata."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_pages as ap  # noqa: E402


def test_kontak_dan_halaman_ortu_dibungkus_dua_kolom(monkeypatch):
    # Arrange
    monkeypatch.setattr(ap, "_kontak_orang_tua", lambda data, boleh_aksi, form_kontak: "KONTAK")
    monkeypatch.setattr(ap, "_halaman_ortu", lambda data, kartu_tautan, boleh_aksi, form_pin: "HALAMAN")

    # Act
    html = ap._orang_tua(None, "", False)

    # Assert
    assert html == ('<div class="admin-dua-kolom"><section class="admin-kartu"><h2>Kontak orang tua</h2>KONTAK</section>'
                    '<section class="admin-kartu"><h2>Halaman orang tua</h2>HALAMAN</section></div>')

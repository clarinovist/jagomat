"""Cari jam kosong: pil kelas dan hari mencari saat berubah lewat skrip kecil; tombol tetap ada tanpa JS."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_kapasitas_cari as kc  # noqa: E402


def test_form_cari_punya_penanda_skrip_dan_tombol_cari_tetap_ada():
    # Act
    html = kc._form(None, {})

    # Assert
    assert "data-cari-jam" in html
    assert ">Cari jam kosong</button>" in html


def test_skrip_cari_memakai_penanda_form_yang_sama_dan_kirim_saat_berubah():
    # Assert
    assert "form[data-cari-jam]" in kc.SKRIP_CARI
    assert "'change'" in kc.SKRIP_CARI and "requestSubmit" in kc.SKRIP_CARI

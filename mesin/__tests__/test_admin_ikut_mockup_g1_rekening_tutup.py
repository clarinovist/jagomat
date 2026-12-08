"""G1-34: tombol lipat rekening berganti "Tutup" saat terbuka (mockup Harga & rekening). Murni render, data SINTETIS."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_rekening_pages as R  # noqa: E402
import design_tokens as T  # noqa: E402
from admin_style_features import gaya_fitur  # noqa: E402


def test_label_lipat_memuat_ubah_dan_tutup_dipilih_lewat_open():
    for status, label in ((R.KEADAAN_TERISI, "Ubah rekening"), ("kosong", "Isi rekening")):
        isi = R._label_ubah_tutup({"status": status})
        assert '<span class="admin-label-tertutup">%s</span>' % label in isi
        assert '<span class="admin-label-terbuka">Tutup</span>' in isi


def test_css_menyembunyikan_label_sesuai_keadaan_lipatan():
    css = gaya_fitur(T)
    assert ".admin-rekening-ubah:not([open]) .admin-label-terbuka" in css
    assert ".admin-rekening-ubah[open] .admin-label-tertutup" in css

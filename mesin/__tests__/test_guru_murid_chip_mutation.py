"""Mutation guard chip daftar Murid v2 (P6e): tiap guard yang dimatikan harus membuat tes merah.

Tes terarah pada salinan source terisolasi (lihat `harian_mutasi_kit`). Merah karena ImportError/SyntaxError tidak sah.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_guru_murid_chip_v2.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", "test_guru_anak_v2.py", TES)

KASUS = (
    ("anak_tanpa_filter_pemilik", "guru_murid_baca.py", [
        ("FROM siswa WHERE pemilik = ? ORDER BY", "FROM siswa WHERE pemilik = ? OR 1 ORDER BY"),
    ], "test_chip_anak_saya_hanya_anak_pemilik_akun"),
    ("tinjau_tanpa_saring", "guru_murid_http.py", [
        ('[m for m in daftar if int(m["siswa_id"]) in perlu]', "list(daftar)"),
    ], "test_chip_perlu_ditinjau_hanya_milik_guru_sesi"),
    ("jenis_tanpa_allow_list", "guru_murid_saring.py", [
        ('return teks if teks in _KODE else ""', "return teks"),
    ], "test_jenis_asing_sama_dengan_semua"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_chip_murid_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)

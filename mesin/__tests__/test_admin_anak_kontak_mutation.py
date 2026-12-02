"""Mutation guard form kontak orang tua admin (admin_anak_kontak_http): ikatan tinjauan->anak dan validasi nomor.

Memakai harian_mutasi_kit.uji_mutasi: salinan source terisolasi, hijau awal -> mutan merah -> pulih hijau.
Workspace asli tidak disentuh. Salinan tes ikut `test_admin_http_c.py` karena tes HTTP mengimpor harness itu.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

BERKAS_HTTP = "admin_anak_kontak_http.py"
TES_HTTP = "test_admin_anak_kontak_http.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES_HTTP, "test_admin_http_c.py")

KASUS = (
    ("ikatan_tinjauan_anak_dimatikan", [
        ('        _periksa_ikatan(siswa_id, tinjauan["data"], akun_murid)\n', "        pass\n"),
    ], "tinjauan_anak_lain"),
    ("validasi_nomor_dimatikan", [
        ('    if wa is None:\n        raise ValueError("nomor wa tidak sah")\n', "    pass\n"),
    ], "validasi_nomor"),
    ("normalisasi_nomor_dimatikan", [
        ("    wa = kontak_akun.normalisasi_wa(mentah)\n", "    wa = mentah\n"),
    ], "sunting_nomor"),
)


@pytest.mark.parametrize("ganti,tes", [(k[1], k[2]) for k in KASUS], ids=[k[0] for k in KASUS])
def test_guard_kontak_ortu_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, BERKAS_HTTP, ganti, TES_HTTP, tes, SALIN_TES)

"""Mutation guard hapus PIN tirai admin (pin_admin_http): tiap gerbang yang dimatikan harus membuat test target merah.

Memakai harian_mutasi_kit.uji_mutasi: salinan source terisolasi, hijau awal -> mutan merah -> pulih hijau.
Workspace asli tidak disentuh.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

BERKAS_HTTP = "pin_admin_http.py"
TES_HTTP = "test_pin_admin_http.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES_HTTP)

KASUS = (
    ("centang_dimatikan", [
        ('    if data.get(KUNCI_VERIFIKASI) != "1":\n        raise ValueError("verifikasi belum dicentang")\n',
         "    pass\n"),
    ], "tanpa_centang"),
    ("sandi_ulang_dimatikan", [
        ("    _periksa_sandi(principal, data)\n    terhapus", "    terhapus"),
    ], "sandi_salah"),
    ("tutup_tirai_dimatikan", [
        ("        tirai.tutup_siswa(siswa_id)\n", "        pass\n"),
    ], "sukses_menghapus_pin"),
    ("token_diabaikan", [
        ("    _periksa_token(principal, penangan, data, siswa_id)\n", ""),
    ], "token_untuk_anak_lain"),
)


@pytest.mark.parametrize("ganti,tes", [(k[1], k[2]) for k in KASUS], ids=[k[0] for k in KASUS])
def test_guard_hapus_pin_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, BERKAS_HTTP, ganti, TES_HTTP, tes, SALIN_TES)

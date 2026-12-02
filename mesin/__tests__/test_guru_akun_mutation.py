"""Mutation guard layar Akun v2 (P6c): tiap guard yang dimatikan harus membuat tes merah.

Tes terarah pada salinan source terisolasi (lihat `harian_mutasi_kit`). Merah karena ImportError/SyntaxError tidak sah.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_guru_akun_v2.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES)

KASUS = (
    ("anak_tanpa_filter_pemilik", "guru_akun_http.py", [
        ("database.daftar_siswa(kon, pengguna)", "database.daftar_siswa(kon, None)"),
    ], "test_akun_v2_satu_halaman_hanya_anak_sendiri"),
    ("pesan_tanpa_allow_list", "guru_akun_http.py", [
        ('if "pesan" in q and q["pesan"] not in ui.PESAN:', "if False:"),
    ], "test_akun_v2_query_asing_tetap_404_dan_section_lain_halaman_lama"),
    ("wa_dari_akun_lain", "guru_akun_http.py", [
        ("kontak_akun.ambil(kon, principal.id_akun)",
         "(kontak_akun.ambil(kon, principal.id_akun) or kon.execute('SELECT wa FROM kontak_akun').fetchone())"),
    ], "test_akun_v2_tidak_menampilkan_nomor_akun_lain"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_akun_v2_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)

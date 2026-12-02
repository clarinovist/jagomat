"""Mutation guard profil anak K2 (`/guru/anak/`, P3 tahap 3b): tiap cabang yang dimatikan harus membuat tes merah.

Tes terarah pada salinan source terisolasi (lihat `harian_mutasi_kit`). Merah karena ImportError/SyntaxError tidak sah.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_guru_anak_v2.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES)
HTTP = "guru_murid_http.py"
BACA = "guru_murid_baca.py"

KASUS = (
    ("guard_pemilik_penugasan_dilewati", HTTP, [
        ("if not guru_akses.boleh_siswa(kon_b, principal, siswa_id):", "if not True:"),
    ], "test_guru_lain_404_identik_tanpa_efek"),
    ("regex_id_dilonggarkan", HTTP, [
        ("or not _POLA_SID.fullmatch(siswa_teks):", "or not siswa_teks.isdigit():"),
    ], "test_id_cacat_404_identik_tanpa_efek"),
    ("pengecualian_private_dihapus", BACA, [
        ('if int(b["id"]) not in kecuali]', "if int(b[\"id\"]) not in ()]"),
    ], "test_daftar_bagian_anak_akun_tanpa_duplikat_private"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_profil_anak_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)

"""Mutation guard tab Latihan & Diagnosis Panel Guru v2 (P3 tahap 3c): tiap guard yang dimatikan harus membuat tes merah.

Tes terarah pada salinan source terisolasi (lihat `harian_mutasi_kit`). Merah karena ImportError/SyntaxError tidak sah.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_guru_diagnosis_v2.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", "test_guru_anak_v2.py", TES)
SESI_HTTP = "guru_sesi_v2_http.py"
DIAGNOSIS = "diagnosis_bulanan.py"

KASUS = (
    ("guard_pemilik_penugasan_dilewati", SESI_HTTP, [
        ("return guru_akses.boleh_siswa(kon_b, principal, siswa_id)",
         "return True or guru_akses.boleh_siswa(kon_b, principal, siswa_id)"),
    ], "test_post_guru_lain_404_identik_tanpa_efek"),
    ("token_sah_dilewati", SESI_HTTP, [
        ("if not form_token.token_sah(", "if False and not form_token.token_sah("),
    ], "test_token_salah_kedaluwarsa_atau_aksi_sid_lain_403_tanpa_efek"),
    ("allow_list_kembali_dilonggarkan", SESI_HTTP, [
        ("    if teks == bawaan:\n        return bawaan",
         '    if teks == bawaan or teks.startswith("/"):\n        return teks'),
    ], "test_post_kembali_jahat_jatuh_ke_profil_anak"),
    ("join_snapshot_tanpa_konfirmasi_aktif", DIAGNOSIS, [
        ("JOIN snapshot_outcome o ON o.konfirmasi_id = kh.id AND o.sesi_soal_id = ss.id",
         "JOIN snapshot_outcome o ON o.sesi_soal_id = ss.id"),
    ], "test_kode_bulan_hanya_konfirmasi_aktif_dan_tidak_ganda"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_tab_diagnosis_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)

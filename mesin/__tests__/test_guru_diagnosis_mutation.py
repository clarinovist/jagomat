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
ATURAN = "guru_sesi_aturan.py"
TES_ATURAN = "test_guru_sesi_aturan.py"
SALIN_ATURAN = KIT + ("conftest.py", TES_ATURAN)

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
    ("level_literal_diterima_sebagai_sesuai", ATURAN, [
        ("    selisih = LEVEL_RELATIF.get(kode)", "    selisih = LEVEL_RELATIF.get(kode, 0)"),
    ], "test_level_literal_dari_klien_ditolak_tanpa_sesi"),
    ("level_tak_didukung_tanpa_profil_terdekat", SESI_HTTP, [
        ("    return question_context.profil_otomatis([rencana.topik], rencana.level)",
         "    return rencana.level"),
    ], "test_level_tak_didukung_materi_memakai_profil_terdekat"),
    ("level_didukung_materi_diganti_acuan", SESI_HTTP, [
        ("    if rencana.level in topics.ambil(rencana.topik).komposisi:",
         "    if False:"),
    ], "test_level_p2_didukung_materi_dipakai_apa_adanya"),
)

KASUS_ATURAN = (
    ("literal_diterima_sebagai_sesuai_unit", [
        ("    selisih = LEVEL_RELATIF.get(kode)", "    selisih = LEVEL_RELATIF.get(kode, 0)"),
    ], "test_level_bukan_pilihan_relatif_ditolak"),
    ("range_kelas_1_sampai_6_dimatikan", [
        ("    if not 0 <= indeks < len(templates.LEVEL):", "    if False:"),
    ], "test_level_di_luar_kelas_1_sampai_6_ditolak"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_tab_diagnosis_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)


@pytest.mark.parametrize("nama,ganti,tes", KASUS_ATURAN, ids=[k[0] for k in KASUS_ATURAN])
def test_guard_aturan_level_merah_saat_dimatikan(tmp_path, nama, ganti, tes):
    uji_mutasi(tmp_path, ATURAN, ganti, TES_ATURAN, tes, SALIN_ATURAN)

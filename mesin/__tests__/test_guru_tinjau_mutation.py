"""Mutation guard tinjau sesi v2 (P3 tahap 3d): tiap cabang yang dimatikan harus membuat tes merah.

Tes terarah pada salinan source terisolasi (lihat `harian_mutasi_kit`). Merah karena ImportError/SyntaxError tidak sah.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_guru_tinjau_v2.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES, "test_teacher_corrections.py")
TINJAU = "guru_kembali.py"
SESI = "session_http.py"
BELAJAR = "learning_cycle_http.py"
BAGI = "share_http.py"
RENDER = "teacher_session_pages.py"

# Tidak disertakan: flag `privat` untuk halaman v2 setara secara perilaku. `_kirim` sudah mengalihkan halaman
# dengan penanda `memiliki_*` ke `_kirim_privat`, sehingga mutasi itu tetap lolos test perilaku
# `test_sesi_belum_dikirim_di_shell_v2_tetap_privat`. Flag dipertahankan sebagai lapisan cadangan.
KASUS = (
    ("peran_guru_tidak_dicek", TINJAU, [
        ("if principal is None or principal.peran != PERAN_GURU:", "if principal is None:"),
    ], "test_admin_tetap_tampilan_lama_saat_v2_hidup"),
    ("sakelar_v2_diabaikan", TINJAU, [
        ("if not guru_panel_http.v2_aktif():", "if False:"),
    ], "test_v2_mati_keluaran_identik_dengan_tampilan_lama"),
    ("paket_private_diabaikan", TINJAU, [
        ('and m["paket"] == schema_jadwal.KODE_PAKET_PRIVATE', "and True"),
    ], "test_profil_v2_memilih_order_private_milik_anak_ini"),
    ("pembungkus_v2_dilewati", RENDER, [
        ("    if bungkus_v2 is not None:\n        hasil_v2 = bungkus_v2(",
         "    if False:\n        hasil_v2 = bungkus_v2("),
    ], "test_guru_pemilik_tanpa_order_melihat_tinjauan_di_shell_v2"),
    ("hapus_selalu_url_lama", SESI, [
        ("    return guru_kembali.tujuan(penangan._principal(), baris_sesi[\"siswa_id\"], pesan=pesan)",
         "    return None"),
    ], "test_hapus_v2_mengarah_ke_tab_diagnosis_dengan_pesan"),
    ("batalkan_selalu_url_lama", BELAJAR, [
        ("    return guru_kembali.tujuan(principal, siswa_id, pesan=pesan) or lama", "    return lama"),
    ], "test_batalkan_v2_mengarah_ke_tab_diagnosis"),
    ("cabut_selalu_url_lama", BAGI, [
        ('guru_kembali.tujuan(penangan._principal(), info["siswa_id"], pesan="tautan-dicabut", sorot=sesi_id)',
         "None"),
    ], "test_cabut_v2_mengarah_ke_tab_diagnosis_dengan_sorot"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_tinjau_v2_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)

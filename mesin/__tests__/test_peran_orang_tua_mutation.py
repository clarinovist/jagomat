"""Mutation guard peran `orang_tua`: tiap guard yang dimatikan harus membuat tes merah (salinan terisolasi)."""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_peran_orang_tua.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES)

_GUARD_SESI = '    return entri.get("peran") == "murid" and auth.id_akun_sah(entri["mode_anak_oleh"])'

KASUS = (
    ("siswa_tanpa_cek_peran", "students.py", [
        ('    if akun is None or akun.get("peran") != "murid":\n        return None\n    if akun.get("siswa_id")',
         '    if False:\n        return None\n    if akun.get("siswa_id")'),
    ], "test_siswa_dari_akun_menolak_peran_lain"),
    ("mode_anak_tanpa_cek_peran", "sessions.py", [
        (_GUARD_SESI, '    return auth.id_akun_sah(entri["mode_anak_oleh"])'),
    ], "test_berkas_sesi_dengan_mode_anak_pada_bukan_murid_tidak_sah"),
    ("mode_anak_tanpa_cek_peran_saat_buat", "sessions.py", [
        (_GUARD_SESI, '    return auth.id_akun_sah(entri["mode_anak_oleh"])'),
    ], "test_mode_anak_ditolak_pada_peran_bukan_murid"),
    ("mode_anak_tanpa_cek_id", "sessions.py", [
        (_GUARD_SESI, '    return entri.get("peran") == "murid"'),
    ], "test_berkas_sesi_dengan_mode_anak_cacat_tidak_sah"),
    ("berkas_sesi_tanpa_cek_mode_anak", "sessions.py", [
        ("            or not _mode_anak_sah(entri)\n", ""),
    ], "test_berkas_sesi_dengan_mode_anak"),
    ("asal_tanpa_cek_principal", "sessions.py", [
        ("    if ambil_principal(token, path, sekarang, path_akun) is None:\n        return None",
         "    if token is None:\n        return None"),
    ], "test_asal_mode_anak_hilang_setelah_revisi_akun_naik"),
    ("peran_tak_dikenal_ke_guru", "auth_http.py", [
        ('return BERANDA_PER_PERAN.get(peran, "/")', 'return BERANDA_PER_PERAN.get(peran, "/guru")'),
    ], "test_peran_tanpa_pemetaan_tidak_jatuh_ke_guru"),
    ("orang_tua_berakun_siswa", "auth.py", [
        ("    if peran == PERAN_ORANG_TUA and siswa_id is not None:", "    if False:"),
    ], "test_akun_orang_tua_tidak_boleh_punya_siswa_id"),
    ("panel_admin_tanpa_peran_orang_tua", "admin_queries.py", [
        ('frozenset(("admin", "guru", "murid", "orang_tua"))', 'frozenset(("admin", "guru", "murid"))'),
    ], "test_panel_admin_tetap_terbuka"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_peran_orang_tua_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)

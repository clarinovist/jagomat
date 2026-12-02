"""Mutation terarah F: syarat anggota, syarat aktif, pemindahan `siswa.pemilik`, revisi tinjauan.

Tiap palang dimatikan satu per satu di salinan source terisolasi; tes terkait harus
merah karena perilaku, lalu hijau lagi setelah sumber dipulihkan.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
TES_INT = "test_lembaga_koordinator.py"
TES_HTTP = "test_lembaga_koordinator_http.py"
SALIN_TES = KIT + ("conftest.py", TES_INT, TES_HTTP, "test_admin_http_c.py")
INTI = "lembaga_koordinator.py"
HTTP = "admin_lembaga_http.py"

KASUS = (
    ("syarat_anggota_dibalik", INTI, [
        ("    if baru not in anggota:\n", "    if baru in anggota:\n"),
    ], TES_INT, "test_sukses_memindah_pemilik_dan_anak_serta_jejak"),
    ("syarat_aktif_dimatikan", INTI, [
        ('    if akun is None or akun.get("peran", "guru") != "guru" or akun.get("dinonaktifkan"):',
         "    if False:"),
    ], TES_INT, "test_calon_nonaktif_ditolak"),
    ("pemindahan_pemilik_anak_dilewati", INTI, [
        ("        for siswa_id, nama_baru in rencana:\n            lembaga_store._tulis_pindah(",
         "        for siswa_id, nama_baru in ():\n            lembaga_store._tulis_pindah("),
    ], TES_INT, "test_sukses_memindah_pemilik_dan_anak_serta_jejak"),
    ("revisi_tinjauan_dimatikan", HTTP, [
        ('        if meta.get("sidik") != _sidik_koordinator(baris["pemilik"]):', "        if False:"),
    ], TES_HTTP, "test_tinjauan_basi_koordinator_sudah_berubah_409"),
)


@pytest.mark.parametrize("nama,berkas,ganti,berkas_tes,tes", KASUS, ids=[k[0] for k in KASUS])
def test_palang_koordinator_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, berkas_tes, tes):
    uji_mutasi(tmp_path, berkas, ganti, berkas_tes, tes, SALIN_TES)

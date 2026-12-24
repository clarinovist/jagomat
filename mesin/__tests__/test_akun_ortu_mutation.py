"""Mutation guard akun orang tua: cek dicabut, batas 5 kali salah PIN, dan penolakan wali kedua.

Memakai harian_mutasi_kit.uji_mutasi: salinan source terisolasi, hijau awal -> mutan merah -> pulih hijau.
Workspace asli tidak disentuh.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

BERKAS_STORE = "akun_ortu_store.py"
BERKAS_SKEMA = "schema_akun_ortu.py"
TES = "test_akun_ortu_store.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES)

KASUS = (
    ("cek_dicabut_wali_dimatikan", BERKAS_STORE, [
        ('WHERE siswa_id = ? AND dicabut IS NULL",\n        (siswa_id,)', 'WHERE siswa_id = ?",\n        (siswa_id,)'),
    ], "sesudah_dicabut"),
    ("cek_dicabut_daftar_anak_dimatikan", BERKAS_STORE, [
        ("WHERE id_akun = ? AND dicabut IS NULL ORDER BY", "WHERE id_akun = ? ORDER BY"),
    ], "sesudah_dicabut"),
    ("batas_lima_dimatikan", BERKAS_STORE, [
        ("    if not _klaim_percobaan(kon, id_akun, waktu):\n",
         "    if not _klaim_percobaan(kon, id_akun, waktu) and not ada_pin(kon, id_akun):\n"),
    ], "pin_benar_pun_ditolak"),
    ("wali_kedua_diizinkan", BERKAS_SKEMA, [
        ("CREATE UNIQUE INDEX IF NOT EXISTS idx_wali_anak_aktif", "CREATE INDEX IF NOT EXISTS idx_wali_anak_aktif"),
    ], "wali_kedua"),
    ("hapus_akun_tersambung_diizinkan", BERKAS_SKEMA, [
        ("WHERE id_akun = OLD.id_akun AND dicabut IS NULL)", "WHERE id_akun = OLD.id_akun AND 0)"),
    ], "masih_tersambung"),
)


@pytest.mark.parametrize("berkas,ganti,tes", [k[1:] for k in KASUS], ids=[k[0] for k in KASUS])
def test_guard_akun_ortu_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)

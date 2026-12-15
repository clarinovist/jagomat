"""Mutation guard primitive penghapusan keluarga pada salinan repo terisolasi."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


AKAR = Path(__file__).resolve().parents[2]
SUMBER = AKAR / "mesin" / "family_deletion.py"
TEST = AKAR / "mesin" / "__tests__" / "test_family_deletion.py"


@pytest.mark.parametrize("nama,lama,baru,test", (
    ("verifikasi", 'if perintah.verifikasi_independen is not True:', 'if False:',
     "test_verifikasi_independen_dan_backup_exact_wajib"),
    ("snapshot", 'or awal.sidik != perintah.inventaris_sidik', 'or False',
     "test_verifikasi_independen_dan_backup_exact_wajib"),
    ("arsip", 'if sesi_id not in terlindungi:', 'if True:',
     "test_bundle_hasil_memutus_data_aktif_menjaga_arsip_dan_isolasi"),
    ("kontak_murid", '_ubah_kontak_murid(paths["belajar"], id_murid)', 'pass',
     "test_bundle_hasil_menghapus_kontak_akun_murid_anak_target_saja"),
    ("kontak", 'kontak_akun.hapus(kon, target_id)', 'pass',
     "test_bundle_hasil_menghapus_kontak_keluarga_target_dan_tidak_menyentuh_lain"),
    ("cek", 'cek_gratis.hapus_cek_keluarga(kon, target_id, siswa_ids)', 'pass',
     "test_bundle_hasil_menghapus_cek_gratis_keluarga_target_dan_tidak_menyentuh_lain"),
    ("lomba", '        _hapus_lomba(kon, siswa_ids)', '        pass',
     "test_bundle_hasil_menghapus_data_latihan_lomba_anak_target_dan_tidak_menyentuh_lain"),
    ("penugasan_lomba", '        kon.execute("DELETE FROM lomba_penugasan WHERE siswa_id IN (%s)" % q, siswa_ids)', '        pass',
     "test_bundle_hasil_menghapus_data_latihan_lomba_anak_target_dan_tidak_menyentuh_lain"),
    ("hasil_resmi_lomba", '        kon.execute("DELETE FROM lomba_hasil_resmi WHERE siswa_id IN (%s)" % q, siswa_ids)', '        pass',
     "test_bundle_hasil_menghapus_hasil_resmi_lomba_anak_target_dan_tidak_menyentuh_lain"),
    ("akses_lomba_manual", '        kon.execute("DELETE FROM lomba_akses_manual WHERE siswa_id IN (%s)" % q, siswa_ids)', '        pass',
     "test_bundle_hasil_menghapus_akses_lomba_manual_anak_target_dan_tidak_menyentuh_lain"),
    ("rekonsiliasi_admin", '    if ringkasan.operasi_admin_pending or ringkasan.operasi_admin_uncertain:',
     '    if False:',
     "test_bundle_dengan_operasi_admin_menggantung_tetap_ditolak"),
    ("rekonsiliasi_registrasi", '    if ringkasan.operasi_registrasi_profil_pending:', '    if False:',
     "test_bundle_dengan_registrasi_profil_menggantung_tetap_ditolak"),
    ("rekonsiliasi_tagihan", '    penghalang = _penghalang_rekonsiliasi(ringkasan)',
     '    penghalang = "operasi yang perlu direkonsiliasi" if ringkasan.perlu_rekonsiliasi else ""',
     "test_bundle_dengan_tagihan_saja_tetap_boleh_dihapus"),
    ("registrasi_anak_db", '            registrasi_db_dihapus = _hapus_registrasi_anak(paths["belajar"], siswa_ids)',
     '            registrasi_db_dihapus = 0',
     "test_bundle_keluarga_dengan_pendaftaran_anak_ikut_dilepas"),
    ("registrasi_anak_intent", '                     if isinstance(item, dict) and "pemilik_sidik" in item',
     '                     if False',
     "test_bundle_keluarga_dengan_pendaftaran_anak_ikut_dilepas"),
    ("registrasi_anak_trigger", '        for sql in trigger:\n            kon.execute(sql)',
     '        for sql in []:\n            kon.execute(sql)',
     "test_bundle_keluarga_dengan_pendaftaran_anak_ikut_dilepas"),
), ids=("verifikasi", "snapshot", "arsip", "kontak_murid", "kontak", "cek", "lomba", "penugasan_lomba", "hasil_resmi_lomba", "akses_lomba_manual",
        "rekonsiliasi_admin", "rekonsiliasi_registrasi", "rekonsiliasi_tagihan",
        "registrasi_anak_db", "registrasi_anak_intent", "registrasi_anak_trigger"))
def test_guard_penghapusan_menangkap_mutasi(tmp_path, nama, lama, baru, test):
    del nama
    salinan = tmp_path / "repo"
    shutil.copytree(AKAR / "mesin", salinan / "mesin", ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", ".pytest_cache", "cadangan", "*.db", "*.json"))
    target = salinan / "mesin" / "family_deletion.py"
    sumber = target.read_text(encoding="utf-8")
    assert sumber.count(lama) == 1
    target.write_text(sumber.replace(lama, baru), encoding="utf-8")
    env = dict(os.environ, PYTHONPATH=str(salinan / "mesin"),
               PYTHONDONTWRITEBYTECODE="1", OSN_PBKDF2_ITERASI="1000")
    hasil = subprocess.run([
        sys.executable, "-m", "pytest",
        str(salinan / "mesin" / "__tests__" / TEST.name) + "::" + test,
        "-q", "-W", "error", "-p", "no:cacheprovider",
    ], cwd=salinan, env=env, text=True, capture_output=True, timeout=90)
    assert hasil.returncode == 1, hasil.stdout + hasil.stderr
    assert "failed" in hasil.stdout.lower()

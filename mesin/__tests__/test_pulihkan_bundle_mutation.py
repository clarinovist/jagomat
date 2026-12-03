"""Mutation guard pemulihan bundle: tiap guard yang dimatikan harus membuat tes merah (salinan terisolasi, tanpa jaringan)."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

AKAR = Path(__file__).resolve().parents[2]
TES = "test_pulihkan_bundle.py"
MUTASI = (
    ("hash_bundle", 'if sha256_berkas(jalur) != hash_harapan[nama]:', "if False:",
     "test_hash_salah_satu_berkas_menolak_semua_tanpa_menimpa_apa_pun"),
    ("integrity", 'if hasil != [("ok",)]:', "if False:", "test_integrity_check_bukan_ok_ditolak"),
    ("foreign_key", 'if kon.execute("PRAGMA foreign_key_check").fetchall():', "if False:",
     "test_pelanggaran_foreign_key_di_bundle_ditolak"),
    ("kontainer_hidup", "if keluar.strip() != STATUS_BERHENTI:", "if False:",
     "test_kontainer_masih_hidup_ditolak_tanpa_menulis"),
    ("status_tidak_pasti", 'elif "no such object" not in (keluar + galat).lower():', "elif False:",
     "test_status_kontainer_tidak_pasti_ditolak"),
    ("penulis_lain", 'if any(_menyentuh(m.get("Source", ""), data) for c in info for m in c.get("Mounts", [])):',
     "if False:", "test_kontainer_lain_yang_memegang_data_ditolak"),
    ("kunci", 'raise Ditolak("sandi_terkunci_penulis_lain")', "pass", "test_kunci_sandi_dipegang_penulis_lain_ditolak"),
    ("dry_run", '    if not terapkan:\n        lapor("[pulih] DRY-RUN', '    if False:\n        lapor("[pulih] DRY-RUN', "test_dry_run_bawaan_memverifikasi_tanpa_menulis_apa_pun"),
    ("sidecar_wal", "os.unlink(target.with_name(target.name + ekor))", "pass",
     "test_terapkan_memulihkan_kelima_berkas_dan_membuang_sidecar_wal"),
    ("hash_tmp", "if sha256_berkas(tmp) != hash_harapan:", "if False:",
     "test_salinan_tmp_yang_hash_berubah_tidak_pernah_menjadi_berkas_live"),
    ("arsip", 'as masuk, open(tujuan / sumber.name, "xb") as keluar:\n                shutil.copyfileobj(masuk, keluar)',
     'as masuk, open(tujuan / sumber.name, "xb") as keluar:\n                pass',
     "test_berkas_live_lama_diarsipkan_sebelum_ditimpa"),
    ("backup_json_berkas", "or set(berkas) != set(BERKAS)", "or False", "test_backup_json_tidak_sah_ditolak"),
    ("arsip_ikut_symlink", "fd = os.open(sumber, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)", "fd = os.open(sumber, os.O_RDONLY)",
     "test_sidecar_live_symlink_tidak_diikuti_isi_luar_tidak_masuk_arsip"),
    ("kunci_dibuat", "bendera = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK\n",
     "bendera = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CREAT\n", "test_terapkan_tidak_membuat_berkas_kunci_yang_belum_ada"),
    ("journal_panas", 'if nama != "sandi.json" and os.path.lexists(data / (nama + "-journal")):', "if False:",
     "test_journal_panas_di_target_ditolak_fail_closed_dengan_pesan_jelas"),
    ("tmp_yatim", "            os.unlink(jalur)\n", "            pass\n",
     "test_tmp_yatim_milik_skrip_dilaporkan_saat_dry_run_dan_dibersihkan_saat_terapkan"),
    ("symlink", 'raise Ditolak(alasan + "_bukan_berkas_biasa")', "pass", "test_berkas_bundle_symlink_ditolak"),
)


def _jalankan(folder, tes):
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", str(folder / "mesin" / "__tests__" / TES), "-k", tes, "-q",
         "-W", "error", "-p", "no:cacheprovider"],
        cwd=folder, env={"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("nama,lama,baru,tes", MUTASI, ids=[m[0] for m in MUTASI])
def test_guard_pemulihan_merah_saat_dimatikan(tmp_path, nama, lama, baru, tes):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "mesin" / "__tests__").mkdir(parents=True)
    shutil.copy2(Path(__file__).with_name(TES), tmp_path / "mesin" / "__tests__" / TES)
    asli = (AKAR / "scripts" / "pulihkan_bundle.py").read_text()
    assert asli.count(lama) == 1, "anchor mutasi harus tepat satu kali: " + lama
    skrip = tmp_path / "scripts" / "pulihkan_bundle.py"
    skrip.write_text(asli)
    hijau_awal = _jalankan(tmp_path, tes)
    assert hijau_awal.returncode == 0, hijau_awal.stdout + hijau_awal.stderr
    skrip.write_text(asli.replace(lama, baru))
    merah = _jalankan(tmp_path, tes)
    assert merah.returncode == 1 and " failed" in merah.stdout, merah.stdout + merah.stderr
    assert "ImportError" not in merah.stdout and "SyntaxError" not in merah.stdout and "NameError" not in merah.stdout
    skrip.write_text(asli)
    pulih = _jalankan(tmp_path, tes)
    assert pulih.returncode == 0, pulih.stdout + pulih.stderr

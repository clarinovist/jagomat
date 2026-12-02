"""Mutation guard snapshot/pemulihan pelengkap: tiap guard yang dimatikan harus membuat tes merah (salinan terisolasi)."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

AKAR = Path(__file__).resolve().parents[2]
TES = "test_pulihkan_pelengkap.py"
MUTASI = (
    ("hash_pelengkap", "if sha256_berkas(jalur) != hash_harapan[nama]:", "if False:",
     "test_hash_snapshot_berubah_menolak_semua_tanpa_menimpa_apa_pun"),
    ("fk_pelengkap", 'if kon.execute("PRAGMA foreign_key_check").fetchall():', "if False:",
     "test_pelanggaran_foreign_key_di_snapshot_ditolak_walau_hash_cocok"),
    ("manifest_nama_bundle", "and nama not in BERKAS and nama not in DB_DIKECUALIKAN", "and nama not in DB_DIKECUALIKAN",
     "test_manifest_dengan_nama_berkas_berbahaya_ditolak"),
    ("manifest_nama_path", "POLA_NAMA_DB.fullmatch(nama) is not None", "True",
     "test_manifest_path_traversal_dengan_berkas_dan_hash_sah_tetap_ditolak"),
    ("manifest_nama_riset", "and nama not in DB_DIKECUALIKAN)", ")", "test_manifest_dengan_nama_berkas_berbahaya_ditolak"),
    ("daftar_riset", "\n                     and p.name not in DB_DIKECUALIKAN)", ")",
     "test_riset_konsumen_db_tidak_ikut_snapshot_dan_dilaporkan_tidak_tercakup"),
    ("hanya_riset_cli", "not all(nama_pelengkap_sah(n) for n in nama)", "not all(True for n in nama)",
     "test_cli_hanya_menolak_riset_konsumen"),
    ("db_symlink", '_berkas_biasa(data / nama, "db_" + nama)', "pass", "test_db_symlink_di_data_ditolak_dan_tidak_diikuti"),
    ("nama_db_aneh", "if not POLA_NAMA_DB.fullmatch(nama):", "if False:", "test_nama_db_tidak_didukung_ditolak"),
    ("journal_pelengkap", 'if os.path.lexists(data / (nama + "-journal")):', "if False:",
     "test_journal_panas_di_db_non_bundle_ditolak"),
    ("pelengkap_sudah_ada", "if os.path.lexists(root / DIR_PELENGKAP):", "if False:",
     "test_folder_pelengkap_yang_sudah_ada_tidak_ditimpa"),
    ("kontainer_buat_dry_run", "        nama_db = daftar_db_pelengkap(data)\n        periksa_penulis(runner, kontainer, data)\n",
     "        nama_db = daftar_db_pelengkap(data)\n", "test_kontainer_hidup_ditolak_saat_dry_run_dan_terapkan"),
    ("kontainer_buat_tengah", "            periksa_penulis(runner, kontainer, data)\n            for nama in nama_db:",
     "            for nama in nama_db:", "test_kontainer_yang_hidup_di_tengah_proses_menggagalkan_dan_membuang_folder"),
    ("buang_folder_gagal", "shutil.rmtree(folder, ignore_errors=True)", "pass", "test_db_sumber_rusak_membuang_folder_dan_tidak_menyentuh_data"),
    ("verifikasi_ulang_snapshot", "periksa_himpunan(root, DIR_PELENGKAP, hasil, tuple(nama_db))", "pass",
     "test_hash_salinan_yang_tidak_cocok_membatalkan_snapshot"),
    ("arsip_awalan", '"pelengkap-" if rencana["pelengkap"] else ""', '""',
     "test_restore_pelengkap_dan_bundle_dengan_jam_sama_tidak_bertabrakan_arsip"),
    ("dry_run_buat", '    if not terapkan:\n        lapor("[pelengkap] DRY-RUN', '    if False:\n        lapor("[pelengkap] DRY-RUN',
     "test_dry_run_membuat_daftar_db_non_bundle_tanpa_menulis_apa_pun"),
    ("dry_run_restore", '    if not terapkan:\n        lapor("[pulih] DRY-RUN', '    if False:\n        lapor("[pulih] DRY-RUN',
     "test_dry_run_restore_memverifikasi_tanpa_menulis"),
    ("tmp_yatim_pelengkap", "            os.unlink(jalur)\n", "            pass\n",
     "test_tmp_yatim_hanya_untuk_himpunan_pelengkap_yang_dibersihkan"),
    ("hanya_membatasi", "    return tuple(sorted(hanya))", "    return tuple(sorted(semua))",
     "test_hanya_memulihkan_db_terpilih_dan_tidak_menyentuh_yang_lain"),
    ("hanya_nama_tak_ada", "        if nama not in semua:", "        if False:",
     "test_hanya_dengan_nama_yang_tidak_ada_di_snapshot_ditolak_tanpa_efek"),
    ("hanya_nama_cli", "if not nama or not all(nama_pelengkap_sah(n) for n in nama):", "if False:",
     "test_cli_hanya_ditolak_bila_tidak_sah"),
    ("arsip_restore", 'as masuk, open(tujuan / sumber.name, "xb") as keluar:\n                shutil.copyfileobj(masuk, keluar)',
     'as masuk, open(tujuan / sumber.name, "xb") as keluar:\n                pass',
     "test_terapkan_memulihkan_isi_snapshot_mengarsipkan_live_dan_tidak_menyentuh_bundle"),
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

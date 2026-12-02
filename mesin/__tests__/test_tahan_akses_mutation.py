"""Mutation guard tahan/buka akses: tiap guard yang dimatikan harus membuat tes merah (salinan terisolasi, tanpa jaringan)."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

AKAR = Path(__file__).resolve().parents[2]
TES = "test_tahan_akses.py"
MUTASI = (
    ("pola_caddy", "if teks.count(PROXY) != 1 or DOMAIN not in teks:", "if False:",
     "test_caddy_tidak_sesuai_pola_ditolak_tanpa_menulis"),
    ("validate", "        _validasi_caddy(runner, jalur)\n", "        pass\n",
     "test_caddy_validate_gagal_menolak_sebelum_menulis"),
    ("dry_run", '        if not terapkan:\n            lapor(f"[akses] DRY-RUN: akan menahan', '        if False:\n            lapor(f"[akses] DRY-RUN: akan menahan',
     "test_dry_run_bawaan_tidak_menulis_apa_pun_dan_hanya_memvalidasi_salinan"),
    ("koneksi", "if rc != 0 or keluar.strip():", "if False:",
     "test_koneksi_masih_ada_gagal_lalu_ulangan_idempoten_selesai_tanpa_siklus_baru"),
    ("stop_container", 'runner(["docker", "stop", kontainer])', "pass",
     "test_tahan_mengganti_proxy_dengan_503_mengosongkan_cron_dan_menghentikan_container_tanpa_bundle"),
    ("tahan_berubah", 'raise Ditolak("konfigurasi_berubah_sejak_tahan")', "pass",
     "test_tahan_ulang_menolak_bila_berkas_berubah_di_luar_skrip"),
    ("buka_berubah", 'raise Ditolak("berubah_di_luar_skrip_" + p.name)', "continue",
     "test_buka_menolak_bila_berkas_berubah_di_luar_skrip"),
    ("salinan_rusak", 'if sha(salinan) != awal["sha"]:', "if False:", "test_buka_menolak_bila_salinan_sebelum_rusak"),
    ("hash_setelah_pulih", 'if sha(p) != state["sebelum"][str(p)]["sha"]:', "if False:",
     "test_hasil_pulih_yang_hash_nya_tidak_cocok_dilaporkan_gagal"),
)


def _jalankan(folder, tes):
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", str(folder / "mesin" / "__tests__" / TES), "-k", tes, "-q",
         "-W", "error", "-p", "no:cacheprovider"],
        cwd=folder, env={"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("nama,lama,baru,tes", MUTASI, ids=[m[0] for m in MUTASI])
def test_guard_tahan_akses_merah_saat_dimatikan(tmp_path, nama, lama, baru, tes):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "mesin" / "__tests__").mkdir(parents=True)
    shutil.copy2(Path(__file__).with_name(TES), tmp_path / "mesin" / "__tests__" / TES)
    asli = (AKAR / "scripts" / "tahan_akses.py").read_text()
    assert asli.count(lama) == 1, "anchor mutasi harus tepat satu kali: " + lama
    skrip = tmp_path / "scripts" / "tahan_akses.py"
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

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
    ("pascatulis_tahan", "    runner = _pascatulis(runner)\n    try:\n        for p in (*crons, caddy):",
     "    try:\n        for p in (*crons, caddy):", "test_galat_perintah_setelah_berkas_ditulis_jadi_gagal_exit_2_dengan_petunjuk_buka"),
    ("pascatulis_buka", "    runner = _pascatulis(runner)\n    try:\n        if caddy in aksi:", "    try:\n        if caddy in aksi:",
     "test_galat_perintah_saat_buka_setelah_berkas_ditulis_jadi_gagal_dan_state_belum_terbuka"),
    ("reload_tanpa_syarat", "        _reload(runner)  # tanpa syarat, seperti buka: lanjutan dari siklus yang berhenti sesudah tulis tetap me-reload",
     "        if rencana:\n            _reload(runner)", "test_koneksi_masih_ada_gagal_lalu_ulangan_idempoten_selesai_tanpa_siklus_baru"),
    ("kit_aman", '    _dir_aman(root, uid, "kit")\n', "    pass\n", "test_folder_kit_bisa_ditulis_group_atau_other_ditolak_tanpa_menulis"),
    ("akses_aman", '        _dir_aman(root / "akses", uid, "akses")', "        pass", "test_folder_akses_bisa_ditulis_orang_lain_ditolak"),
    ("pemilik_kit", "return info.st_uid != uid or bool(", "return bool(", "test_pemilik_kit_bukan_uid_yang_diharapkan_ditolak"),
    ("berkas_aman", "if uid is not None and _tidak_aman(info, uid):", "if False:",
     "test_salinan_atau_state_yang_bisa_ditulis_orang_lain_ditolak_saat_buka"),
    ("siklus_aman_tahan", '_dir_aman(siklus, uid, "siklus")', "pass",
     "test_folder_siklus_bisa_ditulis_orang_lain_ditolak_saat_buka_dan_tahan_lanjutan"),
    ("siklus_aman_buka", '_dir_aman(siklus, uid_kit, "siklus")', "pass",
     "test_folder_siklus_bisa_ditulis_orang_lain_ditolak_saat_buka_dan_tahan_lanjutan"),
    ("cakupan_state", 'if set(state["sebelum"]) != kunci or set(state["tertahan"]) != kunci:', "if False:",
     "test_state_dengan_nama_jalur_atau_bentuk_tidak_sah_ditolak"),
    ("state_sah", "if not _state_sah(state):", "if False:", "test_state_dengan_nama_jalur_atau_bentuk_tidak_sah_ditolak"),
    ("cron_cek", ',\n         Path("/etc/cron.d/osn-cek-retensi"))', ")", "test_ketiga_cron_termasuk_cek_retensi_ikut_ditahan_dan_dikembalikan"),
    ("hash_setelah_pulih", 'if sha(p) != state["sebelum"][str(p)]["sha"]:', "if False:",
     "test_hasil_pulih_yang_hash_nya_tidak_cocok_dilaporkan_gagal"),
    ("hold_galat_mati", "    hold = HOLD_GALAT if PENANDA_GALAT in teks else HOLD", "    hold = HOLD",
     "test_tahan_dengan_penanda_halaman_galat_memakai_error_503"),
    ("hold_galat_selalu", "    hold = HOLD_GALAT if PENANDA_GALAT in teks else HOLD", "    hold = HOLD_GALAT",
     "test_tahan_tanpa_penanda_tetap_memakai_respon_503_lama"),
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

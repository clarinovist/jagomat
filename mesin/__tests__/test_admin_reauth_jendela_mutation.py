"""Mutation terarah FK sandi 15 menit (slice sintetis terisolasi, tanpa jaringan).

Tiap mutasi mematikan satu palang lalu memastikan tes FK tertentu MERAH karena asersi, bukan karena
galat impor/fixture. Palang yang diuji: daftar putih aksi rutin, ikatan revisi_auth, durasi non-sliding,
jendela hanya dibuka oleh reauth sukses, dan kedaluwarsa.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
JENDELA = "admin_reauth_jendela.py"
ADMIN = "admin_http.py"
TES = "test_admin_reauth_jendela.py"
TANDA_MERAH = ("AssertionError", "assert ")

MUTASI = (
    ("putih-aksi-berat", JENDELA,
     "AKSI_DIINGATKAN = AKSI_BUKTI | AKSI_JADWAL",
     'AKSI_DIINGATKAN = AKSI_BUKTI | AKSI_JADWAL | {"ubah_rekening"}',
     "test_daftar_putih_hanya_aksi_rutin"),
    ("cek-revisi-dihapus", JENDELA,
     '            and entri["revisi_auth"] == principal.revisi_auth\n',
     "            and True\n",
     "test_revisi_auth_berubah_membatalkan_jendela"),
    ("durasi-menjadi-sliding", JENDELA,
     "        entri = _JENDELA.get(kunci)\n        if entri is None:\n            return False\n",
     "        entri = _JENDELA.get(kunci)\n        if entri is None:\n            return False\n"
     "        entri[\"berlaku_sampai\"] = saat + DURASI_DETIK\n",
     "test_durasi_tidak_sliding_walau_dibaca_berkali_kali"),
    ("jendela-dibuka-saat-gagal", ADMIN,
     "    if sandi or not _jendela_sah(penangan, principal, aksi):\n        try:\n",
     "    if sandi or not _jendela_sah(penangan, principal, aksi):\n"
     "        jendela.buka(token_sesi, principal)\n        try:\n",
     "test_reauth_gagal_tidak_membuka_jendela"),
    ("kedaluwarsa-diterima", JENDELA,
     '        if entri["berlaku_sampai"] <= saat:\n',
     "        if False:\n",
     "test_jendela_habis_saat_kirim_menolak_tanpa_efek"),
)


def _salin_aplikasi(tujuan: Path) -> Path:
    mesin = tujuan / "mesin"
    shutil.copytree(ROOT / "mesin", mesin, ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", "cadangan", "__tests__"))
    tests = mesin / "__tests__"
    tests.mkdir()
    for p in (ROOT / "mesin/__tests__").iterdir():
        if p.is_file() and not p.name.startswith("test_"):
            shutil.copy2(p, tests / p.name)
    shutil.copy2(ROOT / "mesin/__tests__" / TES, tests / TES)
    return mesin


@pytest.mark.parametrize("nama,berkas,old,new,uji", MUTASI, ids=[m[0] for m in MUTASI])
def test_mutation_fk_tertangkap(tmp_path, nama, berkas, old, new, uji):
    mesin = _salin_aplikasi(tmp_path)
    sumber = (ROOT / "mesin" / berkas).read_text()
    assert sumber.count(old) == 1, "%s: pola mutasi harus unik di %s" % (nama, berkas)
    (mesin / berkas).write_text(sumber.replace(old, new))
    hasil = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", str(mesin / "__tests__" / TES) + "::" + uji,
         "-q", "-W", "error", "-p", "no:cacheprovider"],
        cwd=tmp_path, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        capture_output=True, text=True, timeout=280)
    keluaran = hasil.stdout + hasil.stderr
    assert hasil.returncode == 1, keluaran
    assert any(tanda in keluaran for tanda in TANDA_MERAH), keluaran
    assert " error" not in keluaran.splitlines()[-1], keluaran
    assert "failed" in keluaran.splitlines()[-1], keluaran

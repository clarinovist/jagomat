"""Mutation guard refund Paket Belajar (kelas) lewat HTTP pada SALINAN terisolasi, pola test_harian_refund_mutation.py.

Tiap kasus menonaktifkan satu guard di salinan lalu menjalankan tes penjaganya: hasil harus MERAH karena asersi
(bukan import/fixture rusak). Kontrol: tanpa mutasi, tes yang sama HIJAU di salinan yang sama.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

AKAR = Path(__file__).resolve().parents[2]
H = "mesin/__tests__/test_pengembalian_kelas_http.py::"
HTTP_PY = "mesin/admin_pesanan_http.py"
ADMIN_HTTP_PY = "mesin/admin_http.py"

KASUS = (
    ("centang-transfer-balik-dimatikan",
     ((HTTP_PY, 'if data.get("transfer_balik") != TANDA_CENTANG:', "if False:"),),
     (H + "test_centang_tidak_ada_ditolak_400_tanpa_tulis",)),
    ("nominal-kelas-melebihi-tagihan-diterima",
     ((HTTP_PY, '    if not 0 < nominal < tagihan["tagihan"]:', "    if nominal <= 0:"),),
     (H + "test_nominal_melebihi_tagihan_ditolak_400_tanpa_tulis",)),
    # Sandi ulang dilewati di jalur tinjauan bersama (dipakai refund kor_): tanpa sandi tetap menulis.
    ("sandi-tidak-diperiksa",
     ((ADMIN_HTTP_PY, "    if sandi or not _jendela_sah(penangan, principal, aksi):", "    if False:"),),
     (H + "test_sandi_salah_atau_kosong_ditolak_403_tanpa_tulis",
      H + "test_sandi_diminta_setiap_kali_meski_baru_dipakai")),
)


@pytest.fixture(scope="module")
def salinan(tmp_path_factory):
    akar = tmp_path_factory.mktemp("pengembalian-kelas-http-mutasi") / "repo"
    shutil.copytree(AKAR / "mesin", akar / "mesin", ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", ".pytest_cache", "cadangan", "*.db"))
    return akar


def _jalankan(akar: Path, sasaran):
    env = dict(os.environ, PYTHONPATH=str(akar / "mesin"),
               PYTHONDONTWRITEBYTECODE="1", OSN_PBKDF2_ITERASI="1000")
    return subprocess.run(
        [sys.executable, "-m", "pytest", *sasaran, "-q", "-W", "error", "-p", "no:cacheprovider"],
        cwd=akar, env=env, text=True, capture_output=True, timeout=300)


def test_kontrol_tanpa_mutasi_hijau_di_salinan(salinan):
    sasaran = sorted({t.split("::")[0] for _, _, ts in KASUS for t in ts})
    hasil = _jalankan(salinan, sasaran)
    assert hasil.returncode == 0, hasil.stdout + hasil.stderr


@pytest.mark.parametrize("nama,suntingan,sasaran", KASUS, ids=[k[0] for k in KASUS])
def test_guard_refund_kelas_menangkap_mutasi(salinan, nama, suntingan, sasaran):
    asli = {}
    try:
        for rel, lama, baru in suntingan:
            berkas = salinan / rel
            sumber = asli.setdefault(rel, berkas.read_text(encoding="utf-8"))
            terkini = berkas.read_text(encoding="utf-8")
            assert terkini.count(lama) == 1, "%s: pola mutasi harus unik di %s" % (nama, rel)
            berkas.write_text(terkini.replace(lama, baru), encoding="utf-8")
            assert sumber != berkas.read_text(encoding="utf-8")
        hasil = _jalankan(salinan, sasaran)
    finally:
        for rel, sumber in asli.items():
            (salinan / rel).write_text(sumber, encoding="utf-8")
    keluaran = hasil.stdout + hasil.stderr
    assert hasil.returncode == 1, keluaran
    assert re.search(r"\b\d+ failed", keluaran), keluaran
    assert not re.search(r"\b\d+ error", keluaran), keluaran

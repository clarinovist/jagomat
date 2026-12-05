"""Mutation guard nominal refund sebagian (K1a) pada SALINAN terisolasi.

Tiap kasus menonaktifkan satu guard di salinan lalu menjalankan tes penjaganya: hasil harus MERAH karena asersi (bukan
import/fixture rusak). Kontrol: tanpa mutasi, tes yang sama HIJAU di salinan yang sama. Pola mutasi harus unik di berkasnya.
Pola salinan sama dengan test_refund_alasan_mutation.py.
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
D = "mesin/__tests__/test_refund_nominal.py::"
DOMAIN, SKEMA = "mesin/pesanan_refund_nominal.py", "mesin/schema_refund_nominal.py"

KASUS = (
    ("trigger-wajib-refund-induk-dimatikan",
     ((SKEMA, "WHEN {tanpa_induk}\n", "WHEN 0\n"),),
     (D + "test_trigger_menolak_nominal_tanpa_refund_induk",)),
    ("trigger-nominal-tidak-kurang-tagihan-dimatikan",
     ((SKEMA, "WHEN {tidak_sebagian}\n", "WHEN 0\n"),),
     (D + "test_trigger_menolak_nominal_sama_atau_melebihi_tagihan",)),
    ("pastikan-terpasang-dilewati",
     ((DOMAIN, "    if not srn.terpasang(kon):\n        raise d.PesananError", "    if False:\n        raise d.PesananError"),),
     (D + "test_refund_sebagian_saat_tabel_absen_ditolak_tanpa_refund",)),
    ("domain-nominal-melebihi-tagihan-diterima",
     ((DOMAIN, "not 0 < nominal <= rupiah", "not 0 < nominal"),),
     (D + "test_periksa_menolak_nominal_tidak_sah", D + "test_nominal_melebihi_tagihan_ditolak_tanpa_tulis")),
)


@pytest.fixture(scope="module")
def salinan(tmp_path_factory):
    akar = tmp_path_factory.mktemp("nominal-refund-mutasi") / "repo"
    shutil.copytree(AKAR / "mesin", akar / "mesin", ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", ".pytest_cache", "cadangan", "*.db"))
    return akar


def _jalankan(akar: Path, sasaran):
    env = dict(os.environ, PYTHONPATH=str(akar / "mesin"),
               PYTHONDONTWRITEBYTECODE="1", OSN_PBKDF2_ITERASI="1000")
    return subprocess.run(
        [sys.executable, "-m", "pytest", *sasaran, "-q", "-W", "error", "-p", "no:cacheprovider"],
        cwd=akar, env=env, text=True, capture_output=True, timeout=240)


def test_kontrol_tanpa_mutasi_hijau_di_salinan(salinan):
    sasaran = sorted({t.split("::")[0] for _, _, ts in KASUS for t in ts})
    hasil = _jalankan(salinan, sasaran)
    assert hasil.returncode == 0, hasil.stdout + hasil.stderr


@pytest.mark.parametrize("nama,suntingan,sasaran", KASUS, ids=[k[0] for k in KASUS])
def test_guard_nominal_refund_menangkap_mutasi(salinan, nama, suntingan, sasaran):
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

"""Mutation guard refund kelas (pengembalian_kelas) pada SALINAN terisolasi, pola test_refund_nominal_mutation.py.

Tiap kasus menonaktifkan satu guard di salinan lalu menjalankan tes penjaganya: hasil harus MERAH karena asersi (bukan
import/fixture rusak). Kontrol: tanpa mutasi, tes yang sama HIJAU di salinan yang sama. Pola mutasi harus unik per berkas.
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
SKEMA = "mesin/__tests__/test_pengembalian_kelas_schema.py::"
DOMAIN = "mesin/__tests__/test_pengembalian_kelas_domain.py::"
HTTP = "mesin/__tests__/test_pengembalian_kelas_http.py::"
SRC_DOMAIN, SRC_SKEMA = "mesin/pengembalian_kelas.py", "mesin/schema_pengembalian_kelas.py"

KASUS = (
    ("trigger-nominal-tidak-dijaga",
     ((SRC_SKEMA, "WHEN {tidak_sebagian}\n", "WHEN 0\n"),),
     (SKEMA + "test_nominal_positif_dan_kurang_dari_tagihan",)),
    ("domain-nominal-tidak-dijaga",
     ((SRC_DOMAIN, "    if jumlah is not None and jumlah >= tagihan:\n", "    if False:\n"),),
     (DOMAIN + "test_nominal_sama_atau_melebihi_tagihan_ditolak_tanpa_tulis",)),
    ("form-refund-tampil-lagi-sesudah-refund",
     (("mesin/admin_tagihan_baca.py",
       '"bisa_refund": detail["status"] == kd.STATUS_AKTIF and refund is None}',
       '"bisa_refund": detail["status"] == kd.STATUS_AKTIF}'),),
     (HTTP + "test_detail_tagihan_setelah_refund_menampilkan_uang_kembali_tanpa_form",)),
    ("pembukuan-abaikan-refund-kelas",
     (("mesin/admin_pembayaran_semua.py",
       'S_DIREFUND if b["id"] in direfund else _KELAS.get(',
       '_KELAS.get('),),
     (HTTP + "test_pembayaran_memisahkan_kelas_direfund_dari_lunas_dan_pemasukan",)),
)


@pytest.fixture(scope="module")
def salinan(tmp_path_factory):
    akar = tmp_path_factory.mktemp("pengembalian-kelas-mutasi") / "repo"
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

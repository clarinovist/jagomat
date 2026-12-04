"""Mutation guard alasan refund tulis sendiri (K5b) pada SALINAN terisolasi.

Tiap kasus menonaktifkan satu guard di salinan lalu menjalankan tes penjaganya: hasil harus MERAH karena asersi (bukan
import/fixture rusak). Kontrol: tanpa mutasi, tes yang sama HIJAU di salinan yang sama. Pola mutasi harus unik di berkasnya.
Pola salinan sama dengan test_admin_pesanan_keamanan_mutation.py.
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
D = "mesin/__tests__/test_refund_alasan.py::"
H = "mesin/__tests__/test_refund_alasan_http.py::"
DOMAIN, HTTP = "mesin/pesanan_refund_alasan.py", "mesin/admin_pesanan_http.py"
SKEMA, TRANSFER = "mesin/schema_refund.py", "mesin/pesanan_transfer.py"

KASUS = (
    ("lainnya-tanpa-teks-diterima-domain",
     ((DOMAIN, "        return normalisasi(keterangan)\n", "        return keterangan\n"),),
     (D + "test_lainnya_tanpa_teks_ditolak_tanpa_tulis",)),
    ("teks-dengan-kode-lain-diterima-domain",
     ((DOMAIN, "    if keterangan is not None:\n", "    if False:\n"),),
     (D + "test_kode_lain_dengan_teks_ditolak_tanpa_tulis",)),
    ("teks-dengan-kode-lain-diabaikan-http",
     ((HTTP, "        if teks is not None and teks.strip():\n", "        if False:\n"),),
     (H + "test_alasan_tidak_sah_400_dengan_copy_khusus_tanpa_efek",)),
    ("pola-kontak-tidak-diperiksa",
     ((DOMAIN, "    if _EMAIL.search(rapat) or _HP.search(rapat):\n", "    if False:\n"),),
     (D + "test_normalisasi_menolak_email_dan_nomor_hp", H + "test_alasan_tidak_sah_400_dengan_copy_khusus_tanpa_efek")),
    ("batas-panjang-tidak-diperiksa",
     ((DOMAIN, "    if not TEKS_MIN <= len(rapat) <= TEKS_MAKS:\n", "    if False:\n"),),
     (D + "test_normalisasi_menolak_bukan_teks_atau_panjang_di_luar_batas",)),
    ("trigger-wajib-refund-lainnya-dimatikan",
     ((SKEMA, "WHEN {tanpa_refund}\n", "WHEN 0\n"),),
     (D + "test_trigger_menolak_alasan_tanpa_refund_lainnya", D + "test_trigger_menolak_operasi_atau_order_tidak_cocok")),
    ("replay-teks-beda-tidak-konflik",
     ((DOMAIN, "    if lama is None or lama[0] != teks:\n", "    if False:\n"),),
     (D + "test_replay_teks_beda_konflik_tanpa_ubah", D + "test_refund_lainnya_lama_tanpa_teks_tidak_pernah_diisi_belakangan")),
    ("fail-closed-tabel-belum-terpasang-dilewati",
     ((DOMAIN, "    if not sr.terpasang(kon):\n", "    if False:\n"),),
     (D + "test_lainnya_saat_tabel_alasan_belum_terpasang_ditolak_tanpa_refund",)),
    ("refund-transfer-langsung-menerima-lainnya",
     ((TRANSFER, " or catatan_kode == KODE_TEKS_REFUND:\n", ":\n"),),
     (D + "test_refund_transfer_langsung_menolak_lainnya",)),
)


@pytest.fixture(scope="module")
def salinan(tmp_path_factory):
    akar = tmp_path_factory.mktemp("refund-alasan-mutasi") / "repo"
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
def test_guard_alasan_refund_menangkap_mutasi(salinan, nama, suntingan, sasaran):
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

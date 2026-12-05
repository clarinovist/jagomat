"""Mutation guard refund Latihan Harian (5 Des 2026) pada SALINAN terisolasi.

Tiap kasus menonaktifkan satu guard di salinan lalu menjalankan tes penjaganya: hasil harus MERAH karena asersi
(bukan import/fixture rusak). Kontrol: tanpa mutasi, tes yang sama HIJAU di salinan yang sama.
Pola salinan sama dengan test_refund_nominal_mutation.py.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

AKAR = Path(__file__).resolve().parents[2]
H = "mesin/__tests__/test_harian_refund_http.py::"
D = "mesin/__tests__/test_harian_refund_domain.py::"
E = "mesin/__tests__/test_harian_refund_efek.py::"
HTTP_PY = "mesin/admin_pesanan_http.py"
DOMAIN_PY = "mesin/harian_refund.py"
AKSES_PY = "mesin/harian_langganan_akses.py"
SKEMA_PY = "mesin/schema_harian_langganan.py"

KASUS = (
    ("centang-transfer-balik-dimatikan",
     ((HTTP_PY, 'if data.get("transfer_balik") != TANDA_CENTANG:', "if False:"),),
     (H + "test_centang_tidak_ada_ditolak_400_tanpa_tulis",)),
    ("akses-pembaca-abaikan-refund",
     ((AKSES_PY, '"berakhir": berlaku if terpotong else berakhir,', '"berakhir": berakhir,'),),
     (E + "test_refund_penuh_menghentikan_akses_tepat_pada_waktu_refund",
      E + "test_akses_harian_jatuh_ke_gratis_setelah_refund")),
    ("nominal-melebihi-tagihan-lolos-http-dan-domain",
     ((HTTP_PY, "    if nominal is not None and not 0 < nominal <= harian_refund.rupiah_order(kon, order_id):",
       "    if False:"),
      (DOMAIN_PY, "if type(nominal) is not int or not 0 < nominal <= rupiah:",
       "if type(nominal) is not int or not 0 < nominal:")),
     (H + "test_nominal_melebihi_tagihan_ditolak_400_tanpa_tulis",
      D + "test_nominal_tidak_sah_ditolak_tanpa_tulis")),
    ("trigger-nominal-tidak-kurang-tagihan-dimatikan",
     ((SKEMA_PY, "NEW.nominal IS NOT NULL AND NEW.nominal>=(SELECT rupiah FROM harian_order WHERE id=NEW.order_id)",
       "0"),),
     (D + "test_db_tolak_nominal_tidak_kurang_dari_tagihan",)),
)


@pytest.fixture(scope="module")
def salinan(tmp_path_factory):
    akar = tmp_path_factory.mktemp("refund-harian-mutasi") / "repo"
    shutil.copytree(AKAR / "mesin", akar / "mesin", ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", ".pytest_cache", "cadangan", "*.db"))
    return akar


def _jalankan(akar: Path, sasaran):
    env = dict(os.environ, PYTHONPATH=str(akar / "mesin"),
               PYTHONDONTWRITEBYTECODE="1", OSN_PBKDF2_ITERASI="1000")
    return subprocess.run(
        [sys.executable, "-m", "pytest", *sasaran, "-q", "-W", "error", "-p", "no:cacheprovider"],
        cwd=akar, env=env, text=True, capture_output=True, timeout=300)


def _ringkasan(hasil) -> str:
    baris = (hasil.stdout + hasil.stderr).strip().splitlines()
    return baris[-1] if baris else ""


def test_kontrol_tanpa_mutasi_hijau_di_salinan(salinan):
    sasaran = sorted({t.split("::")[0] for _, _, ts in KASUS for t in ts})
    hasil = _jalankan(salinan, sasaran)
    assert hasil.returncode == 0, hasil.stdout + hasil.stderr


@pytest.mark.parametrize("nama,suntingan,sasaran", KASUS, ids=[k[0] for k in KASUS])
def test_guard_refund_harian_menangkap_mutasi(salinan, nama, suntingan, sasaran):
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
    resume = _ringkasan(hasil)
    assert hasil.returncode != 0 and "failed" in resume and "error" not in resume.lower(), \
        hasil.stdout + hasil.stderr

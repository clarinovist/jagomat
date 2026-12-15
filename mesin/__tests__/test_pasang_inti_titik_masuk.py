"""Titik masuk wajib memasang pembaca sakelar lewat pasang_inti; tanpa itu gerbang menolak (fail-loud).

Setiap kasus dijalankan di proses terpisah tanpa setelan tes (conftest), supaya yang diuji benar-benar impor titik masuk.
"""
import subprocess
import sys
from pathlib import Path

import pytest

AKAR_MESIN = Path(__file__).resolve().parents[1]
BATAS_DETIK = 120
TITIK_MASUK = (
    "serve",
    "backfill_presentations",
    "generate_worksheet",
    "cek_retensi",
    "launch_preview",
    "rekonsiliasi_langganan",
    "setup_db",
)


def _jalankan_python(kode: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", "-c", kode],
        cwd=AKAR_MESIN, capture_output=True, text=True, timeout=BATAS_DETIK,
    )


@pytest.mark.parametrize("modul", TITIK_MASUK)
def test_titik_masuk_memasang_pembaca_sakelar(modul):
    kode = ("import %s\nimport sakelar_port\n"
            "assert sakelar_port._pembaca is not None, 'pembaca sakelar belum dipasang'" % modul)
    hasil = _jalankan_python(kode)
    assert hasil.returncode == 0, hasil.stderr[-800:]


def test_gerbang_tanpa_pembaca_menolak_dengan_galat_jelas():
    kode = ("import sakelar_port\n"
            "sakelar_port.aktif('OSN_X', lambda: True)\n")
    hasil = _jalankan_python(kode)
    assert hasil.returncode != 0
    assert "pasang_inti" in hasil.stderr

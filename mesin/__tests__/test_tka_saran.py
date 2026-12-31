"""Saran materi hasil Tryout TKA: kelompok dengan porsi salah terbesar dulu, lalu materi di dalamnya (dijalankan di Node)."""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

import tka_soal
from tka_saran_browser import FUNGSI_SARAN
from tka_tryout_browser import SKRIP_TRYOUT

NODE = shutil.which("node")
BILANGAN, GEOMETRI, DATA = tka_soal.KELOMPOK
pytestmark = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")


def _saran(keliru: tuple, *, kosong: tuple = (), nomor: int = 1):
    """Hasil `saranMateri` untuk nomor soal yang keliru/kosong; sisanya benar."""
    butir = [{"materi": s.materi, "kelompok": s.kelompok} for s in tka_soal.tryout(nomor)]
    status = ["keliru" if n in keliru else "kosong" if n in kosong else "benar" for n in range(1, 31)]
    program = "%s\nconsole.log(JSON.stringify(saranMateri(%s, %s, %s)));" % (
        FUNGSI_SARAN, json.dumps(butir), json.dumps(status), json.dumps(list(tka_soal.KELOMPOK)))
    hasil = subprocess.run([NODE, "-e", program], capture_output=True, text=True, timeout=30)
    assert hasil.returncode == 0, hasil.stderr
    return json.loads(hasil.stdout)


def _materi(nomor_soal: int) -> str:
    return tka_soal.tryout(1)[nomor_soal - 1].materi


def test_porsi_salah_terbesar_menang_walau_nomornya_paling_belakang():
    # Lama: soal 1 dan 3 (Bilangan) menang karena nomornya paling awal, padahal Geometri salah 8 dari 17.
    hasil = _saran((1, 3, 14, 15, 17, 18, 20, 22, 24, 27))
    assert hasil["kelompok"] == GEOMETRI
    assert {m["materi"] for m in hasil["materi"]} <= {s.materi for s in tka_soal.tryout(1) if s.kelompok == GEOMETRI}


def test_porsi_bukan_jumlah_yang_dibandingkan():
    hasil = _saran((1, 3, 5, 7, 9, 12, 13, 15, 16, 17, 18))  # Bilangan 5/11 = 45%, Geometri 6/17 = 35%
    assert hasil["kelompok"] == BILANGAN


@pytest.mark.parametrize("keliru,menang", (
    ((29, 1, 3), BILANGAN),            # Data 1/2 = 50% tetapi hanya satu salah; Bilangan 2/11
    ((30, 12, 13, 14), GEOMETRI),
    ((29, 1), BILANGAN),               # semua hanya satu salah: kelompok yang soalnya paling banyak
    ((29, 1, 12), GEOMETRI),
))
def test_data_tidak_menang_hanya_karena_satu_salah(keliru, menang):
    assert _saran(keliru)["kelompok"] == menang


def test_data_menang_bila_keduanya_salah_dan_hanya_data_yang_salah():
    assert _saran((29, 30, 1, 3, 12))["kelompok"] == DATA
    assert _saran((29,)) == {"kelompok": DATA, "materi": [{"materi": _materi(29), "jumlah": 1, "porsi": 1}], "lain": 0}


def test_materi_yang_salah_lebih_banyak_disebut_dulu_dan_paling_banyak_tiga():
    hasil = _saran((12, 15, 16, 24, 25, 27))  # 24 dan 25 satu materi
    assert hasil["materi"][0] == {"materi": _materi(24), "jumlah": 2, "porsi": 1}
    assert len(hasil["materi"]) == 3 and hasil["lain"] == 2


def test_soal_kosong_bukan_salah_dan_semua_benar_tanpa_saran():
    assert _saran((), kosong=(1, 2, 3)) is None
    assert _saran((12, 13), kosong=tuple(range(1, 12)))["kelompok"] == GEOMETRI


def test_skrip_tryout_memakai_fungsi_ini():
    assert FUNGSI_SARAN in SKRIP_TRYOUT and "saranMateri(butir, status, data.kelompok)" in SKRIP_TRYOUT
    assert "materiDidahulukan" not in SKRIP_TRYOUT

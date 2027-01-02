"""Urutan topik yang paling menaikkan nilai pada hasil Tryout TKA (fungsi dan kotak saran, dijalankan di Node)."""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

import tka_soal
from test_tka_hasil_browser import BUTIR, _jalan, _simpanan
from tka_saran_browser import FUNGSI_SARAN
from tka_tryout_browser import SKRIP_TRYOUT

NODE = shutil.which("node")
BILANGAN, GEOMETRI, DATA = tka_soal.KELOMPOK
MATERI = list(tka_soal.MATERI)
pytestmark = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")


def _node(program: str):
    hasil = subprocess.run([NODE, "-e", FUNGSI_SARAN + program], capture_output=True, text=True, timeout=30)
    assert hasil.returncode == 0, hasil.stderr
    return json.loads(hasil.stdout)


def _soal(*kelompok_materi) -> list:
    return [{"kelompok": k, "materi": m} for k, m in kelompok_materi]


def _urutan(butir: list, keliru: tuple, *, kosong: tuple = ()) -> list:
    """Nama materi berurutan untuk soal (indeks dari 0) yang keliru; sisanya benar."""
    status = ["keliru" if i in keliru else "kosong" if i in kosong else "benar" for i in range(len(butir))]
    hasil = _node("console.log(JSON.stringify(urutanTopik(%s, %s, %s)));" % (
        json.dumps(butir), json.dumps(status), json.dumps(MATERI)))
    return [t["materi"] for t in hasil]


A, B, C = MATERI[0], MATERI[1], MATERI[2]          # Bilangan
G, H = MATERI[7], MATERI[8]                         # Geometri
D = MATERI[-1]                                      # Data


def test_jumlah_keliru_terbanyak_dulu_dari_semua_kelompok():
    butir = _soal((GEOMETRI, G), (GEOMETRI, H), (GEOMETRI, H), (DATA, D), (DATA, D), (DATA, D))
    assert _urutan(butir, (0, 1, 2, 3, 4, 5)) == [D, H, G]


def test_seri_dipecah_oleh_kelompok_yang_keliru_lebih_banyak():
    butir = _soal((BILANGAN, A), (GEOMETRI, G), (GEOMETRI, H))
    assert _urutan(butir, (0, 1, 2)) == [G, H, A]


def test_lalu_porsi_salah_terbesar():
    butir = _soal((BILANGAN, A), (BILANGAN, A), (BILANGAN, B))
    assert _urutan(butir, (0, 2)) == [B, A]


def test_lalu_urutan_materi():
    butir = _soal((BILANGAN, C), (BILANGAN, A), (BILANGAN, B))
    assert _urutan(butir, (0, 1, 2)) == [A, B, C]


def test_soal_kosong_tidak_dihitung_keliru():
    butir = _soal((BILANGAN, A), (BILANGAN, B), (BILANGAN, B))
    assert _urutan(butir, (0,), kosong=(1, 2)) == [A]
    assert _urutan(butir, (), kosong=(0, 1, 2)) == []


@pytest.mark.parametrize("jumlah,poin", ((1, 3), (2, 7), (3, 10), (5, 17)))
def test_poin_per_soal(jumlah, poin):
    assert _node("console.log(JSON.stringify(poinSoal(%d, 30)));" % jumlah) == poin


def test_ringkasan_berisi_kelompok_materi_pertama_dan_materinya_saja():
    topik = [{"materi": D, "kelompok": DATA}, {"materi": G, "kelompok": GEOMETRI}]
    assert _node("console.log(JSON.stringify(saranRingkas(%s)));" % json.dumps(topik)) == [DATA, D]
    banyak = [{"materi": m, "kelompok": BILANGAN} for m in (A, B, C, "lain")]
    assert _node("console.log(JSON.stringify(saranRingkas(%s)));" % json.dumps(banyak)) == [BILANGAN, A, B, C]
    assert _node("console.log(JSON.stringify(saranRingkas([])));") == []


# --- kotak saran di layar hasil ---------------------------------------------------

_KOTAK = """
const batang = semua('.tka-t-batang', $('tka-kelompok'));
const nama = Array.from(dunia.simpanan.keys()).find(k => k.endsWith('_hasil'));
return {label: $('tka-saran-label').hidden, judul: teks($('tka-saran-judul')), utama: teks($('tka-saran-utama')),
  tag: $('tka-saran').tagName, baris: semua('li', $('tka-saran')).map(li =>
    [teks(semua('span', li)[0]), teks(semua('small', li)[0])]),
  koral: batang.map(b => semua('i', b)[0].className), saran: JSON.parse(dunia.simpanan.get(nama)).saran};"""


def test_kotak_saran_bernomor_dan_grafik_mengikuti_materi_pertama(tmp_path):
    # Soal sintetis: materi = "Materi <no %% 7>". Data (29, 30) keliru dua-duanya; Bilangan satu materi dua kali.
    assert [BUTIR[n - 1]["materi"] for n in (1, 8, 29, 30)] == ["Materi 1", "Materi 1", "Materi 1", "Materi 2"]
    hasil = _jalan(tmp_path, _KOTAK, _simpanan(meleset=(1, 8, 12, 13, 14, 15, 16, 17)))
    assert hasil["label"] is False and hasil["tag"] == "ol"
    assert hasil["utama"] == "Urutan topik yang paling menaikkan nilai:"
    assert len(hasil["baris"]) == 5 and hasil["judul"] == hasil["baris"][0][0] == "Materi 1"
    assert hasil["baris"][0][1] == "3 soal, sekitar 10 poin"
    assert hasil["koral"] == ["", "tka-t-disarankan", ""] or hasil["koral"] == ["tka-t-disarankan", "", ""]
    kelompok_pertama = hasil["saran"][0]
    assert hasil["koral"][tka_soal.KELOMPOK.index(kelompok_pertama)] == "tka-t-disarankan"
    assert hasil["saran"][1] == hasil["judul"] and len(hasil["saran"]) <= 4


def test_tanpa_keliru_daftar_disembunyikan(tmp_path):
    hasil = _jalan(tmp_path, """
return [['tka-saran-label', 'tka-saran-judul', 'tka-saran-utama', 'tka-saran'].map(id => $(id).hidden),
  teks($('tka-saran-pesan'))];""", _simpanan())
    assert hasil[0] == [True] * 4 and hasil[1].startswith("Semua benar.")


def test_skrip_tryout_memakai_fungsi_ini():
    assert FUNGSI_SARAN in SKRIP_TRYOUT and "urutanTopik(butir, status, data.materi)" in SKRIP_TRYOUT
    assert "saranMateri" not in SKRIP_TRYOUT and "Terutama" not in SKRIP_TRYOUT

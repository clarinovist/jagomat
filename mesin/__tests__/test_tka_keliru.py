"""Blok "Yang keliru" pembahasan Tryout TKA: pemuat modul `tka_keliru_<n>`, kiriman kunci, dan kartu di peramban.

Modul data disuntikkan lewat `sys.modules`, jadi tes tidak bergantung pada isi modul asli. Soal kartu sintetis dipinjam
dari tes layar hasil: pg 1-20 (kunci pilihan ke-2), bs 21-25 (benar: 1 dan 3), pilih banyak 26-30 (kunci 1 dan 2).
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

import tka_keliru
import tka_soal
import tka_tryout_pages
from harian_mutasi_kit import uji_mutasi
from test_tka_hasil_browser import BUTIR, _jalan, _kunci, _simpanan
from tka_dom_kit import NODE

butuh_node = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")

PENANDA = "RAHASIA-KELIRU"
# Sama dengan test_tka_langkah. Berubah = jawaban di HP anak hilang.
SIDIK_TAYANG = {1: "5df45544aa5b", 2: "7e4ae363e9a9", 3: "d9bde744f2ee"}


def _salah(soal) -> int:
    return next(i for i in range(len(soal.opsi)) if i not in soal.kunci)


def _pasang(monkeypatch, keliru, *, sidik=None, nomor=1) -> None:
    modul = types.SimpleNamespace(SIDIK=tka_soal.sidik(nomor) if sidik is None else sidik, KELIRU=keliru)
    monkeypatch.setitem(sys.modules, "tka_keliru_%d" % nomor, modul)


def _soal(no: int):
    return tka_soal.tryout(1)[no - 1]


def _isian(no: int) -> dict:
    return {_salah(_soal(no)): (PENANDA, "6 x 6 = 36")}


# --- pemuat ----------------------------------------------------------------------

def test_entri_sah_dikirim_bersama_kunci(monkeypatch):
    _pasang(monkeypatch, {1: _isian(1), 5: _isian(5)})
    keliru = tka_soal.kunci(1)["keliru"]
    assert len(keliru) == 30
    assert keliru[0] == {str(_salah(_soal(1))): [PENANDA, "6 x 6 = 36"]}
    assert [i + 1 for i, isi in enumerate(keliru) if isi is not None] == [1, 5]


def test_modul_tidak_ada_semua_none(monkeypatch):
    monkeypatch.setitem(sys.modules, "tka_keliru_1", None)
    assert tka_soal.kunci(1)["keliru"] == [None] * 30


def test_sidik_beda_semua_none(monkeypatch):
    _pasang(monkeypatch, {1: _isian(1)}, sidik="sidiklain000")
    assert tka_soal.kunci(1)["keliru"] == [None] * 30


@pytest.mark.parametrize("keliru", (None, [], "teks"))
def test_susunan_modul_rusak_semua_none(monkeypatch, keliru):
    _pasang(monkeypatch, keliru)
    assert tka_soal.kunci(1)["keliru"] == [None] * 30


def test_modul_tanpa_keliru_semua_none(monkeypatch):
    monkeypatch.setitem(sys.modules, "tka_keliru_1", types.SimpleNamespace(SIDIK=tka_soal.sidik(1)))
    assert tka_soal.kunci(1)["keliru"] == [None] * 30


def test_entri_untuk_pilihan_yang_benar_ditolak(monkeypatch):
    for no in (1, 2, 8):  # pg, benar/salah, pilih banyak
        benar = _soal(no).kunci[0]
        _pasang(monkeypatch, {no: {**_isian(no), benar: ("ket", "1 + 1 = 2")}, 5: _isian(5)})
        keliru = tka_soal.kunci(1)["keliru"]
        assert keliru[no - 1] is None and keliru[4] is not None, no


def test_bentuk_soal_contoh_yang_diuji():
    assert [_soal(no).bentuk for no in (1, 2, 8)] == ["pg", "bs", "banyak"]


@pytest.mark.parametrize("isian", (
    {}, None, "teks", {9: ("ket", "h")}, {-1: ("ket", "h")}, {"0": ("ket", "h")}, {True: ("ket", "h")},
    {0: ("ket",)}, {0: "teks"}, {0: ["ket", "h"]}, {0: ("ket", "")}, {0: ("ket", 6)},
))
def test_entri_tidak_sah_hanya_soal_itu_none(monkeypatch, isian):
    assert 0 not in _soal(1).kunci and 0 not in _soal(5).kunci
    _pasang(monkeypatch, {1: isian, 5: _isian(5)})
    keliru = tka_soal.kunci(1)["keliru"]
    assert keliru[0] is None and keliru[4] is not None


def test_pemuat_tidak_mengubah_masukan(monkeypatch):
    asal = {1: _isian(1)}
    _pasang(monkeypatch, asal)
    tka_keliru.untuk(1, tka_soal.tryout(1), tka_soal.sidik(1))
    assert asal == {1: _isian(1)}


@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_keliru_tidak_mengubah_sidik(monkeypatch, nomor):
    _pasang(monkeypatch, {1: _isian(1)}, nomor=nomor)
    assert tka_soal.sidik(nomor) == SIDIK_TAYANG[nomor]


def test_keliru_tidak_pernah_ada_di_html(monkeypatch):
    _pasang(monkeypatch, {1: _isian(1)})
    assert PENANDA in repr(tka_soal.kunci(1))
    isi = tka_tryout_pages.halaman(1, tka_soal.publik(1), sidik=tka_soal.sidik(1), sumber="langsung", contoh=False,
                                   punya_akun=False)
    assert PENANDA.encode() not in isi and b'"keliru":' not in isi


# --- kartu pembahasan ------------------------------------------------------------

def _keliru_semua() -> list:
    """Termasuk entri untuk pilihan yang benar, seperti server yang salah: peramban tetap tidak boleh menampilkannya."""
    return [{str(n): ["ket %d-%d" % (s["no"], n), "h %d-%d" % (s["no"], n)] for n in range(len(s["opsi"]))}
            for s in BUTIR]


_KARTU = """
const blok = n => { klik(nomor(n)); const k = $('tka-bahas').children[0];
  return {judul: semua('.tka-t-yang-keliru', k).map(b => teks(semua('h5', b)[0])),
    baris: semua('.tka-t-yang-keliru', k).reduce((h, b) => h.concat(semua('li', b)), []).map(li =>
      [semua('span', li).map(teks), teks(semua('b', li)[0])]),
    urutan: k.children.map(c => c.tagName === 'h5' ? teks(c) : c.className)}; };
"""


def _kartu(tmp_path, nomor_soal, simpanan, *, kunci=None):
    return _jalan(tmp_path, _KARTU + "return %s.map(blok);" % list(nomor_soal), simpanan,
                  kunci=kunci or _kunci(keliru=_keliru_semua()))


@butuh_node
def test_pg_keliru_tepat_di_bawah_kotak_jawaban(tmp_path):
    meleset, = _kartu(tmp_path, (1,), _simpanan(meleset=(1,)))
    assert meleset["judul"] == ["Yang keliru"] and meleset["baris"] == [[["ket 1-0"], "h 1-0"]]
    urutan = meleset["urutan"]
    assert urutan.index("tka-t-yang-keliru") == urutan.index("tka-t-banding") + 1
    assert urutan.index("Caranya") == urutan.index("tka-t-yang-keliru") + 1


@butuh_node
def test_hanya_pilihan_salah_yang_dipilih_anak(tmp_path):
    banyak, bs = _kartu(tmp_path, (26, 21), _simpanan(meleset=(26, 21)))
    assert banyak["baris"] == [[["opsi 26c", "ket 26-2"], "h 26-2"]]
    assert bs["baris"] == [[["opsi 21b", "ket 21-1"], "h 21-1"]]


@butuh_node
def test_benar_salah_sebagian_tetap_menunjuk_yang_ditandai_benar(tmp_path):
    bs, = _kartu(tmp_path, (21,), _simpanan(khusus={21: [None, 1, None]}))
    assert bs["baris"] == [[["opsi 21b", "ket 21-1"], "h 21-1"]]


@butuh_node
def test_jawaban_benar_atau_kosong_tanpa_blok(tmp_path):
    hasil = _kartu(tmp_path, (1, 21, 26, 2, 22, 27, 23),
                   _simpanan(kosong=(2, 22, 27), khusus={23: [0, 0, 0]}))
    assert [h["judul"] for h in hasil] == [[]] * 7


@butuh_node
@pytest.mark.parametrize("keliru", (
    None, "teks", [None] * 30, [{}] * 30, [{"0": "teks"}] * 30, [{"0": ["satu"]}] * 30, [{"0": ["ket", 6]}] * 30,
))
def test_keliru_rusak_atau_kosong_hasil_tetap_tampil(tmp_path, keliru):
    kartu, = _kartu(tmp_path, (1,), _simpanan(meleset=(1,)), kunci=_kunci(keliru=keliru))
    assert kartu["judul"] == [] and "tka-t-banding" in kartu["urutan"]


@butuh_node
def test_server_lama_tanpa_keliru_tanpa_blok(tmp_path):
    assert "keliru" not in _kunci()
    kartu, = _kartu(tmp_path, (1,), _simpanan(meleset=(1,)), kunci=_kunci())
    assert kartu["judul"] == []


# --- mutation: penjagaan yang dimatikan harus membuat tes merah --------------------

TES = Path(__file__).name
SALIN = ("conftest.py", "harian_mutasi_kit.py", "tka_dom_kit.py", "test_tka_hasil_browser.py", TES)


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("tka_keliru.py", [(" and indeks not in soal.kunci", "")], "test_entri_untuk_pilihan_yang_benar"),
    ("tka_tryout_pages.py",
     [('"butir": publik,', '"butir": publik, "keliru": tka_soal.kunci(1)["keliru"],')],
     "test_keliru_tidak_pernah_ada_di_html"),
    pytest.param("tka_hasil_browser.py", [("filter(n => k.indexOf(n) < 0)", "filter(n => n >= 0)")],
                 "test_jawaban_benar_atau_kosong", marks=butuh_node),
], ids=["entri_jawaban_benar", "bocor_ke_html", "peramban_jawaban_benar"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)

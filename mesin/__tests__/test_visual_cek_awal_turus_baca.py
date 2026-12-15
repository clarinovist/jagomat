"""Gambar turus untuk `turus_baca_awal` (cek kelas 1 nomor 9; keputusan Pemilik 15 Des 2026).

Solver mandiri HANYA membaca teks proyeksi dan SVG (banyak `<line class="turus-garis">` per baris).
"""
from __future__ import annotations

import random
import re
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import adegan_awal_svg
import cek_blueprint_p1 as sumber
import design_tokens as T
import topic_cek_awal_visual as modul
from question_views import penyajian_dari_soal
from topic_matematika_awal_visual import proyeksi_matematika_awal
from visual_bounds_helpers import periksa_batas_koordinat
from visual_inventory import DENOMINATOR_KANONIS
from visual_renderer import render_pertanyaan
from visual_security_helpers import elemen, kelas, periksa_xml

TID = modul.TEMPLATE_TURUS_BACA
JUMLAH_SEED = 400
CONTOH = {"data": 1, "nilai": [18, 14, 7], "i": 1, "k": 0}


@pytest.fixture()
def aktif(monkeypatch):
    monkeypatch.setenv("OSN_VISUAL_KELUARGA", "matematika-awal")


def _soal(parameter=None):
    return replace(sumber.turus_baca_awal(**(parameter or CONTOH)), level="P1")


def _baris_svg(svg):
    hasil = []
    for baris in kelas(svg, "baris-turus"):
        label = "".join("".join(t.itertext()) for t in elemen(baris, "text"))
        garis = [e for e in elemen(baris, "line") if "turus-garis" in e.get("class", "").split()]
        hasil.append((label.lower(), len(garis)))
    return tuple(hasil)


def test_solver_svg_sama_dengan_kunci_lintas_seed(aktif):
    terbesar = 0
    for seed in range(JUMLAH_SEED):
        parameter = sumber._param_turus(random.Random(seed))
        soal = _soal(parameter)
        penyajian = penyajian_dari_soal(soal)
        svg = periksa_xml(render_pertanyaan(penyajian, namespace="sapuan"))
        periksa_batas_koordinat(svg)
        banyak = dict(_baris_svg(svg))
        kategori = sumber.DATA_TURUS[parameter["data"]][1]
        assert tuple(banyak.items()) == tuple(zip(kategori, parameter["nilai"])), parameter
        cocok = re.fullmatch(r"Berapa banyak ([a-z-]+)\?", penyajian.teks_soal.split("\n")[-1])
        assert cocok and str(banyak[cocok[1]]) == soal.kunci, parameter
        assert "|" not in penyajian.teks_soal and not re.search(r"[0-9]", penyajian.teks_soal), parameter
        terbesar = max(terbesar, max(parameter["nilai"]))
    assert terbesar == 18  # batas atas sampler ikut teruji


@pytest.mark.parametrize("flag", (None, "", "statistika"))
def test_tanpa_keluarga_matematika_awal_teks_lama_persis(monkeypatch, flag):
    if flag is None:
        monkeypatch.delenv("OSN_VISUAL_KELUARGA", raising=False)
    else:
        monkeypatch.setenv("OSN_VISUAL_KELUARGA", flag)
    soal = _soal()
    penyajian = penyajian_dari_soal(soal)
    assert penyajian.descriptor is None and penyajian.teks_soal == soal.teks and "|||||" in penyajian.teks_soal


def test_descriptor_hanya_fakta_gambar(aktif):
    data = penyajian_dari_soal(_soal()).descriptor.data
    assert set(data) == {"adegan", "baris", "tanya"} and data["tanya"] == {"varian": "baca", "i": CONTOH["i"]}
    assert all(set(b) == {"nama", "jumlah"} for b in data["baris"])


def test_empat_baris_delapan_belas_garis_muat_di_viewbox():
    data = {"adegan": "turus", "tanya": {"varian": "terbanyak"},
            "baris": [{"nama": "Mobil-mobilan" + str(i), "jumlah": 18} for i in range(4)]}
    svg = periksa_xml("<div>" + adegan_awal_svg.render_adegan_awal(data, "batas") + "</div>")
    periksa_batas_koordinat(svg)
    lebar = float(svg.get("viewBox").split()[2])
    assert lebar == T.ADEGAN_LEBAR
    for baris in kelas(svg, "baris-turus"):
        garis = elemen(baris, "line")
        assert len(garis) == 18
        assert all(0 <= float(e.get(a)) <= lebar for e in garis for a in ("x1", "x2"))


def test_field_salah_dan_bentuk_teks_berubah_ditolak(monkeypatch):
    with pytest.raises(ValueError):
        proyeksi_matematika_awal(TID, {**CONTOH, "asing": 1})
    asli = sumber.turus_baca_awal

    def berubah(**parameter):
        soal = asli(**parameter)
        return replace(soal, teks=soal.teks.replace("Berapa banyak", "Hitung 3 kali banyak"))

    monkeypatch.setattr(sumber, "turus_baca_awal", berubah)
    with pytest.raises(ValueError, match="bentuk teks soal sumber berubah"):
        proyeksi_matematika_awal(TID, CONTOH)


def test_inventaris_menandai_wajib_visual():
    baris = [d for d in DENOMINATOR_KANONIS if d["template_id"] == TID]
    assert baris and {d["status"] for d in baris} == {"wajib_visual"}

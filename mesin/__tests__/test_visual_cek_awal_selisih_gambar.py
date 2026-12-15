"""Gambar untuk `data_selisih_gambar_awal` (cek kelas 1 nomor 19; keputusan Pemilik 15 Des 2026).

Solver mandiri HANYA membaca teks proyeksi dan SVG hasil `render_pertanyaan` (banyak `<image>` per baris),
lalu dibandingkan dengan `soal.kunci`. Data sintetis saja.
"""
from __future__ import annotations

import random
import re
import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_blueprint_p1 as sumber
import topic_cek_awal_visual as modul
from question_views import penyajian_dari_soal
from topic_matematika_awal_visual import proyeksi_matematika_awal
from visual_contract import deserialisasi_penyajian, serialisasi_penyajian
from visual_inventory import DENOMINATOR_KANONIS
from visual_renderer import render_pertanyaan
from visual_security_helpers import elemen, kelas, periksa_xml

TID = modul.TEMPLATE_SELISIH_GAMBAR
JUMLAH_SEED = 400
CONTOH = {"data": 1, "nilai": [5, 7, 6], "i": 1, "j": 0, "t": 5}


@pytest.fixture()
def aktif(monkeypatch):
    monkeypatch.setenv("OSN_VISUAL_KELUARGA", "matematika-awal")


def _soal(parameter=None):
    return replace(sumber.data_selisih_gambar_awal(**(parameter or CONTOH)), level="P1")


def _sampel():
    return [sumber._param_gambar(random.Random(seed)) for seed in range(JUMLAH_SEED)]


def _baris_svg(svg):
    hasil = []
    for baris in kelas(svg, "baris-adegan"):
        label = "".join("".join(t.itertext()) for t in elemen(baris, "text"))
        hasil.append((label.lower(), len(elemen(baris, "image"))))
    return tuple(hasil)


def _jawab(teks, svg):
    banyak = dict(_baris_svg(svg))
    cocok = re.fullmatch(r"Lalu ([a-z]+) ditambah ([0-9]+) lagi\. Sekarang \1 lebih banyak berapa daripada ([a-z]+)\?",
                         teks.split("\n")[-1])
    assert cocok, teks
    return str(banyak[cocok[1]] + int(cocok[2]) - banyak[cocok[3]])


def test_solver_svg_sama_dengan_kunci_lintas_seed(aktif):
    tema = set()
    for parameter in _sampel():
        soal = _soal(parameter)
        penyajian = penyajian_dari_soal(soal)
        svg = periksa_xml(render_pertanyaan(penyajian, namespace="sapuan"))
        kategori = sumber.DATA_GAMBAR[parameter["data"]][1]
        assert _baris_svg(svg) == tuple(zip(kategori, parameter["nilai"])), parameter
        assert _jawab(penyajian.teks_soal, svg) == soal.kunci, parameter
        tema.add(parameter["data"])
    assert tema == set(range(len(sumber.DATA_GAMBAR)))


@pytest.mark.parametrize("flag", (None, "", "statistika", "pola-bilangan"))
def test_tanpa_keluarga_matematika_awal_teks_lama_persis(monkeypatch, flag):
    if flag is None:
        monkeypatch.delenv("OSN_VISUAL_KELUARGA", raising=False)
    else:
        monkeypatch.setenv("OSN_VISUAL_KELUARGA", flag)
    soal = _soal()
    penyajian = penyajian_dari_soal(soal)
    assert penyajian.descriptor is None and penyajian.teks_soal == soal.teks and "●" in penyajian.teks_soal


def test_teks_proyeksi_tanpa_titik_dan_hanya_memuat_angka_tambahan(aktif):
    for parameter in _sampel():
        soal = _soal(parameter)
        teks = penyajian_dari_soal(soal).teks_soal
        assert "●" not in teks, parameter
        # Angka di teks: skala gambar (1) dan tambahan t; nilai awal tiap kategori hanya ada di gambar.
        assert re.findall(r"[0-9]+", teks) == ["1", str(parameter["t"])], (parameter, teks)


def test_descriptor_tidak_membawa_kunci_tambahan_atau_pembahasan(aktif):
    soal = _soal()
    data = penyajian_dari_soal(soal).descriptor.data
    assert set(data) == {"adegan", "baris", "satuan_ikon", "tanya"}
    assert data["tanya"] == {"varian": "selisih", "x": CONTOH["i"], "y": CONTOH["j"]}
    assert [b["jumlah"] for b in data["baris"]] == CONTOH["nilai"]
    # Tidak ada field jawaban: tambahan t, kunci, dan pembahasan tidak ikut ke descriptor.
    assert "t" not in data and not {"kunci", "jawaban", "pembahasan"} & set(data["tanya"])
    assert all(set(b) == {"nama", "ikon", "jumlah"} for b in data["baris"])


def test_kunci_malrule_dan_pembahasan_tidak_berubah(aktif, monkeypatch):
    soal = _soal()
    asli = (soal.kunci, soal.malrule, soal.pembahasan, dict(soal.parameter))
    penyajian_dari_soal(soal)
    assert (soal.kunci, soal.malrule, soal.pembahasan, dict(soal.parameter)) == asli


def test_render_deterministik_dan_round_trip(aktif):
    penyajian = penyajian_dari_soal(_soal())
    assert render_pertanyaan(penyajian, namespace="a") == render_pertanyaan(penyajian, namespace="a")
    assert deserialisasi_penyajian(serialisasi_penyajian(penyajian)) == penyajian
    assert penyajian.mode_representasi == "adegan_awal-v1"


def test_field_parameter_tambahan_atau_hilang_ditolak():
    with pytest.raises(ValueError):
        proyeksi_matematika_awal(TID, {**CONTOH, "asing": 1})
    with pytest.raises(ValueError):
        proyeksi_matematika_awal(TID, {k: v for k, v in CONTOH.items() if k != "t"})


def test_proyeksi_gagal_keras_bila_bentuk_teks_sumber_berubah(monkeypatch):
    asli = sumber.data_selisih_gambar_awal

    def berubah(**parameter):
        soal = asli(**parameter)
        return replace(soal, teks=soal.teks.replace("Satu titik hitam", "Tiap titik"))

    monkeypatch.setattr(sumber, "data_selisih_gambar_awal", berubah)
    with pytest.raises(ValueError, match="bentuk teks soal sumber berubah"):
        proyeksi_matematika_awal(TID, CONTOH)


def test_semua_kategori_punya_ikon_terdaftar():
    from adegan_awal_data import IKON_DIDUKUNG

    for _judul, kategori, _satuan in sumber.DATA_GAMBAR:
        for nama in kategori:
            assert modul.IKON_KATEGORI[nama] in IKON_DIDUKUNG, nama


def test_inventaris_menandai_wajib_visual():
    baris = [d for d in DENOMINATOR_KANONIS if d["template_id"] == TID]
    assert baris and {d["status"] for d in baris} == {"wajib_visual"}

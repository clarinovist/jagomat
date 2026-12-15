"""Tabel bergambar untuk tiga jenis soal cek kelas 1-2 (keputusan Pemilik 15 Des 2026).

`data_terbanyak_awal` (kelas 1 no. 14), `data_selisih_awal` (kelas 2 no. 14), `data_cerita_dua_langkah_awal`
(kelas 2 no. 19). Solver mandiri HANYA membaca teks proyeksi dan SVG (`<g class="baris-tabel">`).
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
import cek_blueprint_p1 as p1
import cek_blueprint_p2 as p2
import topic_cek_awal_visual as modul
from adegan_awal_data import validasi_adegan_awal
from question_views import penyajian_dari_soal
from topic_matematika_awal_visual import proyeksi_matematika_awal
from visual_bounds_helpers import periksa_batas_koordinat
from visual_contract import deserialisasi_penyajian, serialisasi_penyajian
from visual_inventory import DENOMINATOR_KANONIS
from visual_renderer import render_pertanyaan, ringkasan_pertanyaan
from visual_security_helpers import elemen, kelas, periksa_xml

JUMLAH_SEED = 300
JENIS = {
    modul.TEMPLATE_TERBANYAK: (p1.data_terbanyak_awal, p1._param_terbanyak, "P1"),
    modul.TEMPLATE_SELISIH_TABEL: (p2.data_selisih_awal, p2._param_selisih, "P2"),
    modul.TEMPLATE_DUA_LANGKAH: (p2.data_cerita_dua_langkah_awal, p2._param_dua_langkah, "P2"),
}
CONTOH = {"adegan": "tabel", "kepala": ["Jenis", "Banyak"],
          "baris": [{"nama": "Apel", "nilai": 42}, {"nama": "Jeruk", "nilai": 5}, {"nama": "Mangga", "nilai": 43}]}


@pytest.fixture()
def aktif(monkeypatch):
    monkeypatch.setenv("OSN_VISUAL_KELUARGA", "matematika-awal")


def _soal(tid, seed):
    fungsi, sampler, level = JENIS[tid]
    return replace(fungsi(**sampler(random.Random(seed))), level=level)


def _tabel_svg(svg):
    """Isi tabel hasil baca SVG: {nama huruf kecil: bilangan}, urut tampil."""
    hasil = {}
    for baris in kelas(svg, "baris-tabel"):
        nama, nilai = ["".join(t.itertext()) for t in elemen(baris, "text")]
        hasil[nama.lower()] = int(nilai)
    return hasil


def _jawab(teks, tabel):
    tanya = teks.split("\n")[-1]
    if cocok := re.fullmatch(r"Mana yang paling (banyak|sedikit) dipilih\?", tanya):
        return (max if cocok[1] == "banyak" else min)(tabel, key=tabel.get)
    if cocok := re.fullmatch(r"Berapa lebih banyak ([a-z-]+) daripada ([a-z-]+)\?", tanya):
        return str(tabel[cocok[1]] - tabel[cocok[2]])
    if cocok := re.fullmatch(r"Banyak ([a-z-]+) dan ([a-z-]+) digabung\. Berapa lebih banyak gabungan itu daripada ([a-z-]+)\?", tanya):
        return str(tabel[cocok[1]] + tabel[cocok[2]] - tabel[cocok[3]])
    raise AssertionError(("pertanyaan tidak dikenal", tanya))


@pytest.mark.parametrize("tid", sorted(JENIS))
def test_solver_svg_sama_dengan_kunci_lintas_seed(aktif, tid):
    for seed in range(JUMLAH_SEED):
        soal = _soal(tid, seed)
        penyajian = penyajian_dari_soal(soal)
        svg = periksa_xml(render_pertanyaan(penyajian, namespace="sapuan"))
        periksa_batas_koordinat(svg)
        tabel = _tabel_svg(svg)
        assert list(tabel.values()) == list(soal.parameter["nilai"]), (tid, seed)
        assert _jawab(penyajian.teks_soal, tabel) == soal.kunci, (tid, seed, penyajian.teks_soal)
        # Semua nilai pindah ke tabel; kalimat pertanyaan tidak lagi memuat angka (judul boleh menyebut "kelas 1").
        assert not re.search(r"[0-9]", penyajian.teks_soal.split("\n")[-1]), (tid, seed)
        assert all(str(n) not in re.sub(r"kelas [12]", "", penyajian.teks_soal) for n in soal.parameter["nilai"]), (tid, seed)


@pytest.mark.parametrize("tid", sorted(JENIS))
@pytest.mark.parametrize("flag", (None, "statistika"))
def test_tanpa_keluarga_matematika_awal_teks_lama_persis(monkeypatch, tid, flag):
    if flag is None:
        monkeypatch.delenv("OSN_VISUAL_KELUARGA", raising=False)
    else:
        monkeypatch.setenv("OSN_VISUAL_KELUARGA", flag)
    soal = _soal(tid, 3)
    penyajian = penyajian_dari_soal(soal)
    assert penyajian.descriptor is None and penyajian.teks_soal == soal.teks


@pytest.mark.parametrize("tid", sorted(JENIS))
def test_descriptor_hanya_fakta_tabel_dan_round_trip(aktif, tid):
    penyajian = penyajian_dari_soal(_soal(tid, 3))
    data = penyajian.descriptor.data
    assert set(data) == {"adegan", "kepala", "baris"} and all(set(b) == {"nama", "nilai"} for b in data["baris"])
    assert deserialisasi_penyajian(serialisasi_penyajian(penyajian)) == penyajian
    assert render_pertanyaan(penyajian, namespace="a") == render_pertanyaan(penyajian, namespace="a")
    assert "Fakta visual: tabel" in ringkasan_pertanyaan(penyajian)


@pytest.mark.parametrize("tid", sorted(JENIS))
def test_field_salah_dan_bentuk_teks_berubah_ditolak(monkeypatch, tid):
    fungsi, sampler, _level = JENIS[tid]
    parameter = sampler(random.Random(1))
    with pytest.raises(ValueError):
        proyeksi_matematika_awal(tid, {**parameter, "asing": 1})

    def berubah(**isi):
        soal = fungsi(**isi)
        return replace(soal, teks=soal.teks.replace("Tabel ", "Dari 3 tabel, tabel "))

    monkeypatch.setattr(p1 if tid == modul.TEMPLATE_TERBANYAK else p2, tid, berubah)
    with pytest.raises(ValueError, match="bentuk teks soal sumber berubah"):
        proyeksi_matematika_awal(tid, parameter)


def _tolak(data):
    with pytest.raises(ValueError):
        validasi_adegan_awal(data)
    with pytest.raises(ValueError):
        adegan_awal_svg.render_adegan_awal(data, "uji")


@pytest.mark.parametrize("nilai", (-1, 101, 2.0, True, "3", None))
def test_nilai_di_luar_batas_ditolak(nilai):
    _tolak({**CONTOH, "baris": [{"nama": "Apel", "nilai": nilai}, {"nama": "Jeruk", "nilai": 5}]})


@pytest.mark.parametrize("nama", ("<b>Apel</b>", "", "x" * 25, 3))
def test_nama_dan_kepala_berbahaya_ditolak(nama):
    _tolak({**CONTOH, "baris": [{"nama": nama, "nilai": 1}, {"nama": "Jeruk", "nilai": 5}]})
    _tolak({**CONTOH, "kepala": [nama, "Banyak"]})


def test_struktur_salah_ditolak():
    _tolak({**CONTOH, "baris": CONTOH["baris"][:1]})
    _tolak({**CONTOH, "baris": CONTOH["baris"] + CONTOH["baris"]})
    _tolak({**CONTOH, "kepala": ["Jenis"]})
    _tolak({**CONTOH, "kunci": "43"})
    _tolak({**CONTOH, "baris": [{"nama": "Apel", "nilai": 1}, {"nama": "apel", "nilai": 2}]})


def test_empat_baris_nama_terpanjang_muat_di_viewbox():
    data = {"adegan": "tabel", "kepala": ["W" * 12, "Banyak"],
            "baris": [{"nama": "Mobil-mobilan" + str(i), "nilai": 100} for i in range(4)]}
    svg = periksa_xml("<div>" + adegan_awal_svg.render_adegan_awal(data, "batas") + "</div>")
    periksa_batas_koordinat(svg)
    assert len(kelas(svg, "baris-tabel")) == 4 and len(kelas(svg, "kepala-tabel")) == 1


def test_inventaris_menandai_wajib_visual():
    for tid in JENIS:
        baris = [d for d in DENOMINATOR_KANONIS if d["template_id"] == tid]
        assert baris and {d["status"] for d in baris} == {"wajib_visual"}, tid

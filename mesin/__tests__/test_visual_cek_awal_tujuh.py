"""Tujuh gambar soal cek kelas 1-2 berikutnya (keputusan Pemilik 15 Des 2026).

Banding satuan (kelas 1 no. 8), posisi benda (kelas 1 no. 15), pola bangun (kelas 1 no. 20), penggaris
(kelas 2 no. 13), pola warna/buah (kelas 2 no. 15, varian `pola` dari `pola_posisi`), potongan pita
(kelas 2 no. 7), dan susunan bangun (kelas 2 no. 20). Solver mandiri HANYA membaca teks proyeksi dan SVG.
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
import awal_pola_posisi as pp
import cek_blueprint_p1 as p1
import cek_blueprint_p2 as p2
import design_tokens as T
import topic_cek_awal_visual as modul
from adegan_awal_data import validasi_adegan_awal
from question_views import penyajian_dari_soal
from topic_matematika_awal_visual import proyeksi_matematika_awal
from visual_bounds_helpers import periksa_batas_koordinat
from visual_contract import deserialisasi_penyajian, serialisasi_penyajian
from visual_inventory import DENOMINATOR_KANONIS, VARIAN_SENGAJA_TEKS
from visual_renderer import render_pertanyaan, ringkasan_pertanyaan
from visual_security_helpers import elemen, kelas, lokal, periksa_xml

JUMLAH_SEED = 300


def _pola_saja(rng):
    while True:
        parameter = pp.parameter(rng, "P2")
        if parameter["varian"] == "pola":
            return parameter


# template -> (modul sumber, sampler, level)
JENIS = {
    modul.TEMPLATE_BANDING: (p1, p1._param_banding, "P1"),
    modul.TEMPLATE_POSISI: (p1, p1._param_posisi, "P1"),
    modul.TEMPLATE_POLA_BANGUN: (p1, p1._param_pola, "P1"),
    modul.TEMPLATE_PENGGARIS: (p2, p2._param_ukur, "P2"),
    modul.TEMPLATE_PITA: (p2, p2._param_bagian, "P2"),
    modul.TEMPLATE_SUSUN: (p2, p2._param_gabung, "P2"),
    modul.TEMPLATE_POLA_POSISI: (pp, _pola_saja, "P2"),
}


@pytest.fixture()
def aktif(monkeypatch):
    monkeypatch.setenv("OSN_VISUAL_KELUARGA", "matematika-awal")


def _soal(tid, seed):
    sumber, sampler, level = JENIS[tid]
    return replace(getattr(sumber, tid)(**sampler(random.Random(seed))), level=level)


def _teks(simpul):
    return ["".join(t.itertext()) for t in elemen(simpul, "text")]


# ── solver mandiri per jenis (hanya teks proyeksi + SVG) ──────────────────

def _jawab_banding(tanya, svg):
    banyak = {_teks(b)[0].lower(): len(kelas(b, "satuan-banding")) for b in kelas(svg, "baris-banding")}
    kata = re.fullmatch(r"Benda mana yang paling (panjang|pendek|berat|ringan)\?", tanya)[1]
    return (max if kata in ("panjang", "berat") else min)(banyak, key=banyak.get)


def _jawab_posisi(tanya, svg):
    benda = kelas(svg, "benda-deret")
    nama = [_teks(b)[0] for b in benda]
    letak = [float(elemen(b, "image")[0].get("x")) for b in benda]
    assert letak == sorted(letak) and len(set(letak)) == len(letak)
    for b, n in zip(benda, nama):
        assert elemen(b, "image")[0].get("href") == f"/aset/ikon-{modul.IKON_POSISI[n]}-v1.webp"
    arah, patokan = re.fullmatch(r"Benda apa yang tepat di sebelah (kanan|kiri) ([a-z]+)\?", tanya).groups()
    return nama[nama.index(patokan) + (1 if arah == "kanan" else -1)]


def _nama_bangun(suku):
    bentuk = [e for e in suku.iter() if lokal(e) in ("polygon", "circle")]
    assert len(bentuk) == 1
    if lokal(bentuk[0]) == "circle":
        return "lingkaran"
    titik = [tuple(float(a) for a in t.split(",")) for t in bentuk[0].get("points").split()]
    if len(titik) == 3:
        return "segitiga"
    lebar = max(x for x, _ in titik) - min(x for x, _ in titik)
    tinggi = max(y for _, y in titik) - min(y for _, y in titik)
    return "persegi panjang" if max(lebar, tinggi) / min(lebar, tinggi) >= 1.5 else "persegi"


def _lanjut_pola(barisan):
    """Suku berikutnya menurut periode terkecil yang cocok dengan seluruh barisan."""
    for periode in range(1, len(barisan)):
        if all(barisan[i] == barisan[i - periode] for i in range(periode, len(barisan))):
            return barisan[len(barisan) - periode]
    raise AssertionError(("barisan tidak berulang", barisan))


def _jawab_pola(tanya, svg):
    suku = kelas(svg, "suku-pola")
    assert len(kelas(svg, "tanya-pola")) == 1
    if tanya == "Bangun apa berikutnya?":
        return _lanjut_pola([_nama_bangun(s) for s in suku])
    assert tanya in ("Warna berikutnya apa?", "Buah berikutnya apa?")
    nama = [_teks(s)[0] for s in suku]
    if tanya.startswith("Buah"):
        for s, n in zip(suku, nama):
            assert elemen(s, "image")[0].get("href") == f"/aset/ikon-{n}-v1.webp"
    return _lanjut_pola(nama)


def _jawab_penggaris(tanya, svg):
    assert re.fullmatch(r"Berapa cm panjang [a-z ]+ itu\?", tanya)
    angka = {float(t.get("x")): int("".join(t.itertext())) for t in kelas(svg, "angka-cm")}
    assert sorted(angka.values()) == list(range(len(angka))) and len(angka) >= 16
    (benda,) = kelas(svg, "benda-ukur")
    kiri = float(benda.get("x"))
    kanan = round(kiri + float(benda.get("width")), 2)
    return str(angka[kanan] - angka[kiri])


def _jawab_pita(tanya, svg):
    assert tanya == "Berapa pita yang dipotong menjadi dua bagian sama besar, sehingga setiap potongnya 1/2 pita?"
    setengah = 0
    for baris in kelas(svg, "baris-pita"):
        potong = kelas(baris, "potong-pita")
        cm = [int("".join(t.itertext())) for t in kelas(baris, "angka-pita")]
        assert [float(p.get("width")) for p in potong] == [c * T.ADEGAN_PITA_CM for c in cm]
        setengah += len(cm) == 2 and cm[0] == cm[1]
    return str(setengah)


def _luas(titik):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(titik, titik[1:] + titik[:1]))) / 2


def _jawab_susun(tanya, svg):
    keping = [[tuple(float(a) for a in t.split(",")) for t in k.get("points").split()]
              for k in kelas(svg, "keping-susun")]
    semua = [t for k in keping for t in k]
    lebar = max(x for x, _ in semua) - min(x for x, _ in semua)
    tinggi = max(y for _, y in semua) - min(y for _, y in semua)
    assert sum(_luas(k) for k in keping) == lebar * tinggi  # menutup bangun besar tepat satu kali
    kecil, n, besar = re.fullmatch(r"Berapa ([a-z ]+) yang dibutuhkan untuk menyusun ([0-9]+) ([a-z ]+)\?", tanya).groups()
    assert {len(k) for k in keping} == ({3} if "segitiga" in kecil else {4})
    assert (lebar == tinggi) == (besar == "persegi")
    return str(len(keping) * int(n))


SOLVER = {
    modul.TEMPLATE_BANDING: _jawab_banding, modul.TEMPLATE_POSISI: _jawab_posisi,
    modul.TEMPLATE_POLA_BANGUN: _jawab_pola, modul.TEMPLATE_POLA_POSISI: _jawab_pola,
    modul.TEMPLATE_PENGGARIS: _jawab_penggaris, modul.TEMPLATE_PITA: _jawab_pita,
    modul.TEMPLATE_SUSUN: _jawab_susun,
}
# Angka yang masih boleh ada di kalimat (sisanya sudah pindah ke gambar).
ANGKA_BOLEH = {
    modul.TEMPLATE_PITA: lambda soal: {"1", "2", str(len(soal.parameter["potongan"]))},
    modul.TEMPLATE_SUSUN: lambda soal: {str(soal.parameter["n"])},
}


@pytest.mark.parametrize("tid", sorted(JENIS))
def test_solver_svg_sama_dengan_kunci_lintas_seed(aktif, tid):
    for seed in range(JUMLAH_SEED):
        soal = _soal(tid, seed)
        penyajian = penyajian_dari_soal(soal)
        assert penyajian.descriptor is not None, (tid, seed)
        svg = periksa_xml(render_pertanyaan(penyajian, namespace="sapuan"))
        periksa_batas_koordinat(svg)
        tanya = penyajian.teks_soal.split("\n")[-1]
        assert SOLVER[tid](tanya, svg) == soal.kunci, (tid, seed, penyajian.teks_soal)
        boleh = ANGKA_BOLEH.get(tid, lambda _soal: set())(soal)
        assert set(re.findall(r"[0-9]+", penyajian.teks_soal)) <= boleh, (tid, seed, penyajian.teks_soal)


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
def test_descriptor_round_trip_deterministik_dan_tanpa_jawaban(aktif, tid):
    penyajian = penyajian_dari_soal(_soal(tid, 3))
    data = penyajian.descriptor.data
    assert not {"kunci", "jawaban", "tanya"} & set(data)
    assert deserialisasi_penyajian(serialisasi_penyajian(penyajian)) == penyajian
    assert render_pertanyaan(penyajian, namespace="a") == render_pertanyaan(penyajian, namespace="a")
    assert ringkasan_pertanyaan(penyajian).count("Fakta visual:") == 1


@pytest.mark.parametrize("tid", sorted(JENIS))
def test_bentuk_teks_sumber_berubah_ditolak(monkeypatch, tid):
    sumber, sampler, _level = JENIS[tid]
    parameter = sampler(random.Random(1))
    asli = getattr(sumber, tid)

    def berubah(*args, **isi):
        soal = asli(*args, **isi)
        return replace(soal, teks="Catatan baru. " + soal.teks)

    monkeypatch.setattr(sumber, tid, berubah)
    with pytest.raises(ValueError, match="bentuk teks soal sumber berubah"):
        proyeksi_matematika_awal(tid, parameter)


@pytest.mark.parametrize("tid", sorted(set(JENIS) - {modul.TEMPLATE_POLA_POSISI}))
def test_field_parameter_asing_ditolak(tid):
    parameter = JENIS[tid][1](random.Random(1))
    with pytest.raises((ValueError, TypeError)):
        proyeksi_matematika_awal(tid, {**parameter, "asing": 1})


def test_pola_posisi_varian_lain_tetap_teks(aktif):
    terlihat = set()
    for parameter in pp.domain_parameter("P2"):
        if parameter["varian"] == "pola":
            continue
        soal = replace(pp.pola_posisi(**parameter), level="P2")
        penyajian = penyajian_dari_soal(soal)
        assert penyajian.descriptor is None and penyajian.teks_soal == soal.teks
        terlihat.add(parameter["varian"])
    assert terlihat == {"urutan", "kiri_kanan", "atas_bawah"}
    assert set(VARIAN_SENGAJA_TEKS["pola_posisi"]) == {f"varian={v}" for v in terlihat}


def test_pola_dua_baris_menyebut_urutan_baca(aktif):
    pendek = penyajian_dari_soal(replace(p1.pola_bangun_awal([0, 1, 2, 3], 5), level="P1"))
    panjang = penyajian_dari_soal(replace(p1.pola_bangun_awal([0, 1, 2, 3], 9), level="P1"))
    assert "baris atas" not in pendek.teks_soal and "mulai dari baris atas" in panjang.teks_soal
    svg = periksa_xml(render_pertanyaan(panjang, namespace="x"))
    tinggi = sorted({round(float(e.get("cy") or 0)) for s in kelas(svg, "suku-pola") for e in s.iter() if lokal(e) == "circle"})
    assert len(tinggi) == 2  # lingkaran muncul di kedua baris


def test_semua_benda_posisi_dan_buah_pola_punya_ikon():
    assert set(modul.IKON_POSISI) == set(p1.BENDA_POSISI)
    from adegan_awal_data import IKON_DIDUKUNG
    assert set(modul.IKON_POSISI.values()) <= set(IKON_DIDUKUNG)
    assert {buah for himpunan in pp.ISI_POLA["buah"] for buah in himpunan} <= set(IKON_DIDUKUNG)
    assert len(modul.SUSUNAN_GAMBAR) == len(p2.SUSUNAN_BANGUN)


def _tolak(data):
    with pytest.raises(ValueError):
        validasi_adegan_awal(data)
    with pytest.raises(ValueError):
        adegan_awal_svg.render_adegan_awal(data, "uji")


SAH = {
    "banding_satuan": {"adegan": "banding_satuan", "satuan": "klip",
                       "baris": [{"nama": "Pensil", "jumlah": 15}, {"nama": "Kotak pensil", "jumlah": 1}]},
    "deret_benda": {"adegan": "deret_benda", "benda": [{"nama": n, "ikon": n} for n in ("bola", "topi", "tas", "jam")]},
    "pola": {"adegan": "pola", "jenis": "warna", "suku": ["merah", "putih"] * 5 + ["merah"]},
    "penggaris": {"adegan": "penggaris", "awal": 10, "akhir": 30},
    "pita_potong": {"adegan": "pita_potong", "pita": [{"warna": "merah", "potong": [5, 5, 5, 5]},
                                                      {"warna": "putih", "potong": [10, 9]}]},
    "susun_bangun": {"adegan": "susun_bangun", "susunan": "persegi_empat_segitiga"},
}
SALAH = [
    ("banding_satuan", {"satuan": "apel"}), ("banding_satuan", {"kunci": "pensil"}),
    ("banding_satuan", {"baris": [{"nama": "Pensil", "jumlah": 16}, {"nama": "Sendok", "jumlah": 2}]}),
    ("banding_satuan", {"baris": [{"nama": "Pensil", "jumlah": 0}, {"nama": "Sendok", "jumlah": 2}]}),
    ("banding_satuan", {"baris": [{"nama": "Pensil", "jumlah": 2}, {"nama": "pensil", "jumlah": 3}]}),
    ("banding_satuan", {"baris": [{"nama": "<b>", "jumlah": 2}, {"nama": "Sendok", "jumlah": 3}]}),
    ("deret_benda", {"benda": [{"nama": "bola", "ikon": "bola"}] * 4}),
    ("deret_benda", {"benda": [{"nama": n, "ikon": "naga"} for n in ("a", "b", "c")]}),
    ("deret_benda", {"benda": [{"nama": n, "ikon": "bola"} for n in ("a", "b")]}),
    ("pola", {"jenis": "hewan"}), ("pola", {"suku": ["merah", "nila", "merah", "nila"]}),
    ("pola", {"suku": ["merah"] * 12}), ("pola", {"suku": ["merah"] * 3}),
    ("pola", {"jenis": "bangun", "suku": ["segitiga", "kubus", "segitiga", "kubus"]}),
    ("pola", {"jenis": "ikon", "suku": ["apel", "../x", "apel", "apel"]}),
    ("penggaris", {"awal": 10, "akhir": 10}), ("penggaris", {"awal": -1}), ("penggaris", {"akhir": 31}),
    ("penggaris", {"awal": 2.0}), ("penggaris", {"awal": True}), ("penggaris", {"jawaban": 20}),
    ("pita_potong", {"pita": [{"warna": "merah", "potong": [5, 5]}]}),
    ("pita_potong", {"pita": [{"warna": "merah", "potong": [5, 5]}, {"warna": "merah", "potong": [2, 3]}]}),
    ("pita_potong", {"pita": [{"warna": "jingga", "potong": [5, 5]}, {"warna": "biru", "potong": [2, 3]}]}),
    ("pita_potong", {"pita": [{"warna": "merah", "potong": [10, 10, 1]}, {"warna": "biru", "potong": [2, 3]}]}),
    ("pita_potong", {"pita": [{"warna": "merah", "potong": [11, 2]}, {"warna": "biru", "potong": [2, 3]}]}),
    ("pita_potong", {"pita": [{"warna": "merah", "potong": [5]}, {"warna": "biru", "potong": [2, 3]}]}),
    ("susun_bangun", {"susunan": "segitiga_dari_persegi"}), ("susun_bangun", {"susunan": 1}),
    ("susun_bangun", {"n": 3}),
]


@pytest.mark.parametrize("adegan", sorted(SAH))
def test_contoh_batas_sah_dan_muat_di_viewbox(adegan):
    svg = periksa_xml("<div>" + adegan_awal_svg.render_adegan_awal(SAH[adegan], "batas") + "</div>")
    periksa_batas_koordinat(svg)
    assert adegan_awal_svg.ringkasan_adegan_awal(SAH[adegan]).startswith("Fakta visual:")


@pytest.mark.parametrize("adegan,ubah", SALAH)
def test_descriptor_di_luar_allow_list_ditolak(adegan, ubah):
    _tolak({**SAH[adegan], **ubah})


def test_inventaris_menandai_wajib_visual():
    for tid in JENIS:
        baris = [d for d in DENOMINATOR_KANONIS if d["template_id"] == tid]
        assert baris and {d["status"] for d in baris} == {"wajib_visual"}, tid

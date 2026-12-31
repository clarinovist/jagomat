"""Periksa geometri dan isi SVG akhir tanpa memanggil pembangun."""
import hashlib
import math
import re
import xml.etree.ElementTree as ET

import pytest

from tka_gambar import GAMBAR, svg


_KUNCI = [f"t{paket}_{nomor}" for paket, daftar in (
    (1, (1, 2, 13, 14, 27, 29)),
    (2, (1, 2, 13, 24, 27, 29, 30)),
    (3, (1, 2, 13, 14, 17, 24, 27, 29)),
) for nomor in daftar]
_SIDIK_LAMA = "884a20829586ddd8bcbbbc4fbb242b454ffff8aef371a446a12a5ed7cc26aac8"


def _akar(kunci):
    akar = ET.fromstring(svg(kunci))
    for unsur in akar.iter():
        unsur.tag = unsur.tag.split("}")[-1]
    return akar


def _titik(unsur):
    return [tuple(map(float, pasangan.split(","))) for pasangan in unsur.get("points").split()]


def _koordinat(unsur):
    if unsur.tag in ("rect", "text"):
        x, y = float(unsur.get("x")), float(unsur.get("y"))
        yield x, y
        yield x + float(unsur.get("width", 0)), y + float(unsur.get("height", 0))
    elif unsur.tag == "line":
        for i in ("1", "2"):
            yield float(unsur.get("x" + i)), float(unsur.get("y" + i))
    elif unsur.tag == "polygon":
        yield from _titik(unsur)
    elif unsur.tag == "path":
        awal, busur = unsur.get("d").split("A")
        angka = list(map(float, re.findall(r"-?\d+(?:\.\d+)?", awal)))
        yield from zip(angka[::2], angka[1::2])
        r, s, _, _, _, x, y = map(float, busur.rstrip(" Z").split())
        yield x, y
        # Lingkaran pembatas untuk juring, demi lingkaran atas untuk sudut.
        cx, cy = angka[:2] if len(angka) == 4 else (160, 150)
        yield cx - r, cy - s
        yield cx + r, cy + s if len(angka) == 4 else cy
    else:
        assert unsur.tag in ("svg", "title", "g")


def test_registry_dan_diagram_lama():
    assert set(_KUNCI) <= GAMBAR.keys()
    assert hashlib.sha256(svg("contoh_diagram_batang").encode()).hexdigest() == _SIDIK_LAMA


@pytest.mark.parametrize("kunci", _KUNCI)
def test_svg_statis(kunci):
    markup, alt = GAMBAR[kunci]
    akar = _akar(kunci)
    assert akar.tag == "svg" and akar.findtext("title") == alt and alt
    assert not re.search(r"#|\b(?:style|id)\s*=|<script", markup, re.I)
    x, y, lebar, tinggi = map(float, akar.get("viewBox").split())
    assert (x, y, lebar) == (0, 0, 320)
    for unsur in akar.iter():
        for warna in ("fill", "stroke"):
            assert unsur.get(warna) in (None, "none", "currentColor")
        if unsur.tag == "text":
            assert float(unsur.get("font-size")) >= 13
        for u, v in _koordinat(unsur):
            assert 0 < u < lebar and 0 < v < tinggi, (unsur.attrib, u, v)


@pytest.mark.parametrize("kunci,harapan", [
    ("t1_1", [(1, 6, 2)]), ("t1_2", [(1, 2, 1), (1, 4, 2), (1, 6, 4)]),
    ("t2_1", [(1, 3, 2), (1, 12, 0)]), ("t3_1", [(1, 12, 7)]),
    ("t3_2", [(2, 5, 4), (3, 5, 6)]),
])
def test_petak(kunci, harapan):
    kelompok = _akar(kunci).findall("g[@class='kisi']")
    assert len(kelompok) == len(harapan)
    ukuran = set()
    for kisi, (baris, kolom, arsir) in zip(kelompok, harapan):
        petak = kisi.findall("rect")
        assert len({p.get("x") for p in petak}) == kolom
        assert len({p.get("y") for p in petak}) == baris
        assert len(petak) == baris * kolom
        ukuran.update((float(p.get("width")) * kolom, float(p.get("height")) * baris)
                      for p in petak)
        for i, p in enumerate(sorted(petak, key=lambda p: (float(p.get("y")), float(p.get("x"))))):
            assert (float(p.get("fill-opacity")) > 0) == (i < arsir)
    assert len(ukuran) == 1


def test_juring():
    kelompok = _akar("t2_2").findall("g")
    assert len(kelompok) == 2
    for lingkaran, jumlah, arsir in zip(kelompok, (5, 10), (3, 6)):
        bagian = lingkaran.findall("path")
        assert len(bagian) == jumlah
        assert sum(float(p.get("fill-opacity")) > 0 for p in bagian) == arsir
        for p in bagian:
            pusat, awal, akhir, *_ = _koordinat(p)
            assert _sudut(pusat, awal, akhir) == pytest.approx(360 / jumlah, abs=0.1)


@pytest.mark.parametrize("kunci,harapan", [
    ("t1_29", [2, 4, 3]), ("t2_29", [5, 3.5, 4]), ("t3_29", [4, 7, 5]),
])
def test_piktogram(kunci, harapan):
    baris = _akar(kunci).findall("g[@class='baris']")
    assert len(baris) == 3
    for deret, jumlah in zip(baris, harapan):
        assert len(deret.findall("g[@class='utuh']")) == int(jumlah)
        assert len(deret.findall("g[@class='separuh']")) == int(jumlah % 1 != 0)
        assert all(ikon.find("rect") is not None or ikon.find("polygon") is not None
                   for ikon in deret.findall("g"))


def _sudut(o, a, b):
    arah = [math.atan2(y - o[1], x - o[0]) for x, y in (a, b)]
    return math.degrees(math.acos(math.cos(arah[0] - arah[1])))


@pytest.mark.parametrize("kunci,kecil,besar", [
    ("t1_27", 65, 180), ("t2_27", 67, 142), ("t3_27", 67, 154),
])
def test_sinar(kunci, kecil, besar):
    sinar = _akar(kunci).findall("line[@class='sinar']")
    (o, a), (p, b), (q, c) = [list(_koordinat(s)) for s in sinar]
    assert o == p == q
    assert _sudut(o, a, b) == pytest.approx(kecil, abs=0.05)
    assert _sudut(o, a, c) == pytest.approx(besar, abs=0.05)
    assert _sudut(o, b, c) == pytest.approx(besar - kecil, abs=0.05)


def test_gelas():
    gelas = _akar("t3_17").findall("g[@class='gelas']")
    assert len(gelas) == 2
    for wadah, volume in zip(gelas, (130, 180)):
        skala = wadah.findall("line[@class='skala']")
        assert len(skala) == 26
        posisi = sorted([float(g.get("y1")) for g in skala], reverse=True)
        assert len(set(posisi)) == 26
        assert len({a - b for a, b in zip(posisi, posisi[1:])}) == 1
        for g in skala:
            indeks = posisi.index(float(g.get("y1")))
            assert g.get("y1") == g.get("y2")
            assert (float(g.get("x2")) - float(g.get("x1")) > 15) == (indeks % 5 == 0)
        air = wadah.find("line[@class='permukaan']")
        assert float(air.get("y1")) == float(air.get("y2")) == posisi[volume // 10]
        assert min(y for x, y in _titik(wadah.find("polygon"))) == posisi[volume // 10]
    batu = gelas[1].find("polygon[@class='batu']")
    assert min(y for x, y in _titik(batu)) > posisi[18]


def test_sisi_kubus():
    atas = _akar("t1_13").findall("polygon[@class='atas']")
    assert len(atas) == 5 and all(len(_titik(p)) == 4 for p in atas)
    depan = _akar("t2_13").findall("polygon[@class='depan']")
    kolom = [min(x for x, y in _titik(p)) for p in depan]
    assert [kolom.count(x) for x in sorted(set(kolom))] == [2, 1, 3]
    kiri = _akar("t3_13").findall("polygon[@class='kiri']")
    tepi = [min(x for x, y in _titik(p)) for p in kiri]
    assert tepi.count(min(tepi)) == 2

"""Membaca SVG gambar soal secara ketat: hanya elemen dan atribut yang dikenal."""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from tka_periksa_dasar import Tolak, asing

RUANG = "{http://www.w3.org/2000/svg}"
ATRIBUT_GARIS = {"class", "stroke", "stroke-width", "stroke-linejoin", "stroke-dasharray",
                 "stroke-opacity", "fill", "fill-opacity"}
ATRIBUT = {
    "title": set(),
    "g": {"class"},
    "text": {"x", "y", "text-anchor", "font-size", "fill"},
    "rect": ATRIBUT_GARIS | {"x", "y", "width", "height"},
    "line": ATRIBUT_GARIS | {"x1", "y1", "x2", "y2"},
    "polygon": ATRIBUT_GARIS | {"points"},
    "path": ATRIBUT_GARIS | {"d"},
}
HURUF_MINIMAL = 12


@dataclass(frozen=True)
class Elemen:
    tag: str
    atr: dict
    teks: str = ""

    def f(self, nama):
        return float(self.atr[nama])

    @property
    def titik(self):
        return tuple(
            tuple(float(v) for v in pasang.split(","))
            for pasang in self.atr["points"].split()
        )

    @property
    def kelas(self):
        return self.atr.get("class", "")


def _akar(svg):
    if "<!" in svg or "<?" in svg:
        raise asing("gambar berisi deklarasi atau komentar")
    try:
        akar = ET.fromstring(svg)
    except ET.ParseError as galat:
        raise Tolak("gambar rusak: %s" % galat)
    if akar.tag != RUANG + "svg" or set(akar.attrib) != {"class", "viewBox", "width", "role"}:
        raise asing("akar gambar")
    return akar


def _elemen(simpul, lebar, tinggi):
    tag = simpul.tag.replace(RUANG, "")
    if tag not in ATRIBUT or not set(simpul.attrib) <= ATRIBUT[tag]:
        raise asing("elemen atau atribut gambar: %s %s" % (tag, sorted(simpul.attrib)))
    elemen = Elemen(tag, dict(simpul.attrib), (simpul.text or "").strip())
    if tag == "text":
        dalam_bidang = 0 <= elemen.f("x") <= lebar and 0 <= elemen.f("y") <= tinggi
        if not dalam_bidang or elemen.f("font-size") < HURUF_MINIMAL or not elemen.teks:
            raise Tolak("tulisan gambar tidak terlihat")
        if elemen.atr.get("fill") != "currentColor":
            raise Tolak("warna tulisan gambar janggal")
    elif tag not in ("title", "g"):
        if elemen.atr.get("stroke") != "currentColor":
            raise Tolak("garis gambar tidak terlihat")
    return elemen


def muat(butir):
    """Daftar elemen gambar (urut dokumen); judul gambar wajib sama dengan alt."""
    akar = _akar(butir["gambar"])
    _, _, lebar, tinggi = (float(v) for v in akar.attrib["viewBox"].split())
    anak = list(akar)
    if not anak or anak[0].tag != RUANG + "title" or anak[0].text != butir["alt"]:
        raise Tolak("judul gambar berbeda dengan alt")
    hasil = []
    for simpul in anak[1:]:
        if simpul.tag == RUANG + "g":
            _elemen(simpul, lebar, tinggi)
            hasil.extend(_elemen(s, lebar, tinggi) for s in simpul)
        elif len(simpul) or simpul.tag == RUANG + "title":
            raise asing("susunan elemen gambar")
        else:
            hasil.append(_elemen(simpul, lebar, tinggi))
    return tuple(hasil)


def pilah(elemen, tag):
    return tuple(e for e in elemen if e.tag == tag)


def hanya(elemen, *tag):
    if any(e.tag not in tag for e in elemen):
        raise asing("gambar berisi elemen tak terduga")


def dekat(a, b, toleransi=0.6):
    return abs(a - b) <= toleransi


def garis_tepat(elemen, harap, apa):
    """Garis pada gambar harus persis himpunan (x1, y1, x2, y2) yang diharapkan."""
    ada = [tuple(g.f(k) for k in ("x1", "y1", "x2", "y2")) for g in pilah(elemen, "line")]
    urut = lambda garis: sorted(garis, key=lambda g: tuple(round(v) for v in g))
    sama = len(ada) == len(harap) and all(
        dekat(a, b, 0.7) for x, y in zip(urut(ada), urut(harap)) for a, b in zip(x, y)
    )
    if not sama:
        raise Tolak("%s: garis pada gambar kurang, lebih, atau bergeser" % apa)


def alt_cocok(alt, pola):
    hasil = re.fullmatch(pola, alt)
    if not hasil:
        raise asing("alt gambar: %r" % alt)
    return hasil

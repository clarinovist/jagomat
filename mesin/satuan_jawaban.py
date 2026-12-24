"""Satuan yang ditulis anak di belakang angka (keputusan Pemilik 24 Des 2026).

Kunci hampir semua soal berupa angka polos, padahal anak wajar menulis "220 cm". `tanpa_satuan` membuang satuan itu
HANYA bila sama dengan satuan yang diminta kalimat soalnya. Satuan lain, satuan yang tidak bisa dipastikan, dan tulisan
tambahan apa pun dibiarkan apa adanya, sehingga tetap dinilai seperti sebelumnya: "220 m" bukan jawaban soal "berapa cm".
Fungsi murni; satuan yang diminta selalu berasal dari teks soal, tidak pernah dari isian anak.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

RUPIAH = "rupiah"
_SEBUTAN = {
    "mm": ("milimeter",), "cm": ("sentimeter", "centimeter"), "dm": ("desimeter",), "m": ("meter",),
    "dam": ("dekameter",), "hm": ("hektometer",), "km": ("kilometer",),
    "mg": ("miligram",), "g": ("gram", "gr"), "cg": (), "dg": (), "dag": (), "hg": (), "ons": (), "kg": ("kilogram", "kilo"),
    "kuintal": (), "ton": (), "ml": ("mililiter",), "liter": ("l", "ltr"),
    "detik": (), "menit": (), "jam": (), "hari": (), "minggu": (), "bulan": (), "tahun": (),
    "lustrum": (), "windu": (), "dasawarsa": (), "abad": (),
    "derajat": ("°",), "%": ("persen",), RUPIAH: (),
}
_BAKU = {nama: baku for baku, lain in _SEBUTAN.items() for nama in (baku,) + lain}
_PANJANG = frozenset({"mm", "cm", "dm", "m", "dam", "hm", "km"})
_PANGKAT = {"2": "2", "3": "3", "persegi": "2", "kubik": "3"}

_TOKEN = r"(?:°|%|[a-z]+(?:[23]|\s+persegi|\s+kubik)?(?:/[a-z]+)?)(?![\w/])"
_ANGKA = r"[+-]?(?:\d{1,3}(?: \d{3})+|\d+\s+\d+\s*/\s*\d+|\d[\d.,]*(?:\s*/\s*\d+)?)"
_POLA_KURUNG = re.compile(r"\(([^()]+)\)\s*\?")
_POLA_BERAPA = re.compile(r"(?<!pukul )(?<!jam )\bberapa\s+(" + _TOKEN + ")")
_POLA_TITIK = re.compile(r"\.\.\.\s*(" + _TOKEN + ")")
_POLA_TANYA = re.compile(r"\bberapa(?:kah)?\s+([^?]*)\?")
_POLA_DI_TEKS = re.compile(r"\d\s*(" + _TOKEN + ")")
_POLA_BESARAN = re.compile(r"(luas|volume|keliling|panjang|lebar|tinggi|harga|uang|besar sudut)")
_DIMENSI = {"luas": "2", "volume": "3"}
_SATUAN_BESARAN = {"harga": RUPIAH, "uang": RUPIAH, "besar sudut": "derajat"}
_POLA_JAWABAN = re.compile("(" + _ANGKA + r")\s*(\D.*)")
_POLA_RUPIAH = re.compile(r"rp\.?\s*(" + _ANGKA + ")")


def _rapikan(teks: str) -> str:
    """Huruf kecil dan bentuk baku: cm² menjadi cm2, spasi dirapatkan."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", teks).lower()).strip()


def _baku(tulisan: str) -> Optional[str]:
    """Bentuk baku satu satuan ("sentimeter persegi" -> "cm2", "km/jam"); None bila tidak dikenal."""
    if "/" in tulisan:
        bagian = [_baku(b.strip()) for b in tulisan.split("/")]
        return "/".join(bagian) if len(bagian) == 2 and all(bagian) else None
    cocok = re.fullmatch(r"([a-z]+?)\s*(2|3|persegi|kubik)", tulisan)
    if cocok:
        dasar = _BAKU.get(cocok.group(1))
        return dasar + _PANGKAT[cocok.group(2)] if dasar in _PANJANG else None
    return _BAKU.get(tulisan)


def _tersurat(teks: str) -> Optional[str]:
    """Satuan yang ditulis pada pertanyaannya: "... (cm)?", "berapa cm", atau "= ... cm"."""
    for pola in (_POLA_KURUNG, _POLA_BERAPA, _POLA_TITIK):
        ditemukan = [s for s in (_baku(t.strip()) for t in pola.findall(teks)) if s]
        if ditemukan:
            return ditemukan[-1]
    return None


def _tersirat(teks: str) -> Optional[str]:
    """Satuan dari besaran yang ditanya ("Berapa luasnya?") bila soal hanya memakai satu satuan panjang."""
    tanya = _POLA_TANYA.findall(teks)
    if not tanya or tanya[-1].startswith(("banyak", "kali")):
        return None
    besaran = _POLA_BESARAN.match(tanya[-1])
    if besaran is None:
        return None
    dipakai = {s for s in (_baku(t) for t in _POLA_DI_TEKS.findall(teks)) if s}
    if besaran.group(1) in _SATUAN_BESARAN:
        satuan = _SATUAN_BESARAN[besaran.group(1)]
        return satuan if satuan in dipakai else None
    dasar = {s.rstrip("23") for s in dipakai} & _PANJANG
    if len(dasar) != 1:
        return None
    return dasar.pop() + _DIMENSI.get(besaran.group(1), "")


def satuan_diminta(teks_soal: str) -> Optional[str]:
    """Satuan baku yang diminta soal; None bila tidak bisa dipastikan dari kalimatnya."""
    teks = _rapikan(teks_soal)
    return _tersurat(teks) or _tersirat(teks)


def tanpa_satuan(jawaban: str, teks_soal: str) -> str:
    """Angka dari `jawaban` bila satuannya sama dengan yang diminta soal; selain itu `jawaban` tanpa perubahan."""
    rapi = _rapikan(jawaban).rstrip(" .;:")
    rupiah = _POLA_RUPIAH.fullmatch(rapi)
    bersatuan = None if rupiah else _POLA_JAWABAN.fullmatch(rapi)
    if rupiah is None and bersatuan is None:
        return jawaban
    satuan = RUPIAH if rupiah else _baku(bersatuan.group(2).strip())
    if satuan is None or satuan != satuan_diminta(teks_soal):
        return jawaban
    return (rupiah or bersatuan).group(1)

"""Merek di PDF Peta Kemampuan (F6): lambang vektor dari aset mark-sederhana.svg dan maskot PNG dari aset brand.

Lambang digambar sebagai goresan (tanpa bitmap) memakai SVG yang sama dengan laporan web. Maskot dibaca dari aset PNG
240 px lewat peta_pdf_png, lalu disematkan sebagai XObject.
"""
from __future__ import annotations

import functools
import re
from dataclasses import dataclass

import brand
import peta_pdf_gaya as g
from peta_pdf_gambar import Kanvas
from peta_pdf_png import GambarPng, muat_png

NAMA_LAMBANG = "mark-sederhana.svg"
NAMA_MASKOT = "maskot-berpikir-v3-240.png"
NAMA_XOBJECT_MASKOT = "Maskot"
JUMLAH_ANGKA = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6}
_PATH_D = re.compile(r'<path\b[^>]*?\bd="([^"]+)"')
_LEBAR_GORESAN = re.compile(r'stroke-width="([0-9.]+)"')
_VIEWBOX = re.compile(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"')
_TOKEN = re.compile(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


@dataclass(frozen=True)
class Lambang:
    jalur: tuple  # tiap jalur adalah tuple segmen ("M"|"L", x, y) atau ("C", x1, y1, x2, y2, x, y)
    lebar_goresan: float
    lebar: float
    tinggi: float


def _langkah(perintah: str, nilai: list, kini: tuple) -> tuple:
    """Segmen dan titik akhir satu perintah absolut (M, L, H, V, C)."""
    if perintah == "C":
        return ("C", *nilai), (nilai[4], nilai[5])
    if perintah == "H":
        titik = (nilai[0], kini[1])
    elif perintah == "V":
        titik = (kini[0], nilai[0])
    else:
        titik = (nilai[0], nilai[1])
    return ("M" if perintah == "M" else "L", *titik), titik


def _segmen_path(d: str) -> tuple:
    """Segmen dari atribut d SVG; hanya perintah absolut M, L, H, V, C, dan Z yang didukung."""
    token = _TOKEN.findall(d)
    keluar, perintah, kini, awal, i = [], None, (0.0, 0.0), (0.0, 0.0), 0
    while i < len(token):
        if token[i].isalpha():
            perintah = token[i]
            i += 1
            if perintah == "Z":
                keluar.append(("L", *awal))
                kini = awal
            elif perintah not in JUMLAH_ANGKA:
                raise ValueError(f"perintah path SVG tidak didukung: {perintah}")
            continue
        if perintah not in JUMLAH_ANGKA:
            raise ValueError("path SVG dimulai tanpa perintah")
        jumlah = JUMLAH_ANGKA[perintah]
        if i + jumlah > len(token) or any(t.isalpha() for t in token[i:i + jumlah]):
            raise ValueError("path SVG tidak lengkap")
        nilai = [float(t) for t in token[i:i + jumlah]]
        i += jumlah
        segmen, kini = _langkah(perintah, nilai, kini)
        if segmen[0] == "M":
            awal = kini
            perintah = "L"
        keluar.append(segmen)
    return tuple(keluar)


@functools.lru_cache(maxsize=1)
def _lambang() -> Lambang:
    berkas = brand.berkas(NAMA_LAMBANG)
    if berkas is None:
        raise ValueError(f"aset lambang tidak ditemukan: {NAMA_LAMBANG}")
    svg = berkas[0].decode("utf-8")
    vb, lebar_goresan = _VIEWBOX.search(svg), _LEBAR_GORESAN.search(svg)
    if vb is None or lebar_goresan is None:
        raise ValueError("SVG lambang tidak memuat viewBox atau stroke-width")
    jalur = tuple(_segmen_path(d) for d in _PATH_D.findall(svg))
    return Lambang(jalur, float(lebar_goresan.group(1)), float(vb.group(1)), float(vb.group(2)))


def _skala(segmen: tuple, x: float, y: float, skala: float) -> tuple:
    """Pindahkan dan skala segmen dari koordinat viewBox ke titik PDF (pojok kiri atas di x, y)."""
    perintah, angka = segmen[0], segmen[1:]
    if perintah == "C":
        return ("C", *(x + skala * a if i % 2 == 0 else y + skala * a for i, a in enumerate(angka)))
    return (perintah, x + skala * angka[0], y + skala * angka[1])


def tulis_lambang(k: Kanvas, x: float, y: float, tinggi: float) -> float:
    """Lambang vektor setinggi tinggi pt dari pojok kiri atas (x, y); mengembalikan lebarnya."""
    lambang = _lambang()
    skala = tinggi / lambang.tinggi
    for jalur in lambang.jalur:
        k.kurva([_skala(segmen, x, y, skala) for segmen in jalur],
                warna=g.AKSEN_LOGO, lebar=lambang.lebar_goresan * skala)
    return lambang.lebar * skala


@functools.lru_cache(maxsize=1)
def maskot() -> GambarPng:
    berkas = brand.berkas(NAMA_MASKOT)
    if berkas is None:
        raise ValueError(f"aset maskot tidak ditemukan: {NAMA_MASKOT}")
    return muat_png(berkas[0])


def tulis_maskot(k: Kanvas, x: float, y: float, ukuran: float) -> float:
    k.gambar(NAMA_XOBJECT_MASKOT, x, y, ukuran, ukuran)
    return ukuran


def gambar_pdf() -> dict:
    """Gambar bernama untuk resource halaman PDF."""
    return {NAMA_XOBJECT_MASKOT: maskot()}

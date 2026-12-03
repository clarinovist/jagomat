"""Kartu bagian dan komponen kecil PDF Peta Kemampuan (F6): kartu, pil status, meter, centang, dan ikon cincin.

Ikon tidak memakai glif: lingkaran cincin sebagai pengganti (tanpa teks), sesuai rancangan F6.
"""
from __future__ import annotations

import peta_pdf_gaya as g
from peta_pdf_alur import ukur
from peta_pdf_gambar import SPASI, Kanvas
from peta_pdf_huruf import lebar_teks

JARAK_JUDUL = 6.0
PAD_PIL_X = 5.0
PAD_PIL_Y = 2.2
TEBAL_CENTANG_RASIO = 0.14


def tinggi_teks(teks, lebar: float, ukuran: float, *, tebal: bool = False) -> float:
    return Kanvas(simpan=False).paragraf(0.0, 0.0, lebar, teks, ukuran, warna=g.TEKS_ISI, tebal=tebal)


def tinggi_pil(ukuran: float = g.UKURAN_KECIL) -> float:
    return ukuran * SPASI + 2 * PAD_PIL_Y


def lebar_pil(teks: str, ukuran: float = g.UKURAN_KECIL) -> float:
    return lebar_teks(teks, ukuran, True) + 2 * PAD_PIL_X


def kartu(k: Kanvas, x: float, y: float, lebar: float, judul: str, isi, tinggi_min: float = 0.0) -> float:
    """Kartu bagian: latar, tepi, judul tebal, lalu isi; isi(k, x, y, lebar, tinggi_min) -> tinggi."""
    dalam = lebar - 2 * g.PAD_KARTU
    tinggi_judul = tinggi_teks(judul, dalam, g.UKURAN_H3, tebal=True)
    tinggi = max(tinggi_min, 2 * g.PAD_KARTU + tinggi_judul + JARAK_JUDUL + ukur(isi, dalam))
    k.kotak(x, y, lebar, tinggi, isi=g.KARTU, tepi=g.TEPI_KARTU, tebal_tepi=g.TEBAL_TEPI, jari=g.JARI_KARTU)
    k.paragraf(x + g.PAD_KARTU, y + g.PAD_KARTU, dalam, judul, g.UKURAN_H3, warna=g.TEKS_JUDUL, tebal=True)
    isi(k, x + g.PAD_KARTU, y + g.PAD_KARTU + tinggi_judul + JARAK_JUDUL, dalam, 0.0)
    return tinggi


def blok_kartu(judul: str, isi):
    """Blok (k, x, y, lebar, tinggi_min) untuk kartu berjudul; cocok untuk baris_kolom."""
    def blok(k: Kanvas, x: float, y: float, lebar: float, tinggi_min: float = 0.0) -> float:
        return kartu(k, x, y, lebar, judul, isi, tinggi_min)
    return blok


def pil(k: Kanvas, x: float, y: float, teks: str, latar: str, *, ukuran: float = g.UKURAN_KECIL,
        warna_teks: str = g.TEKS_JUDUL) -> float:
    """Pil berlatar untuk label; mengembalikan lebar pil."""
    lebar = lebar_pil(teks, ukuran)
    k.kotak(x, y, lebar, tinggi_pil(ukuran), isi=latar, jari=tinggi_pil(ukuran) / 2)
    k.teks(x + PAD_PIL_X, y + PAD_PIL_Y, teks, ukuran, warna=warna_teks, tebal=True)
    return lebar


def centang(k: Kanvas, x: float, y: float, ukuran: float, warna: str) -> None:
    """Tanda centang vektor di dalam kotak ukuran x ukuran dari pojok kiri atas (x, y)."""
    titik = [(x + 0.22 * ukuran, y + 0.52 * ukuran), (x + 0.42 * ukuran, y + 0.72 * ukuran),
             (x + 0.78 * ukuran, y + 0.30 * ukuran)]
    k.polilini(titik, warna=warna, lebar=max(1.2, ukuran * TEBAL_CENTANG_RASIO))


def batang_meter(k: Kanvas, x: float, y: float, lebar: float, tinggi: float, benar: int, total: int,
                 warna: str) -> None:
    """Batang meter: jalur abu dan isi sebanding benar/total."""
    k.kotak(x, y, lebar, tinggi, isi=g.TEPI_HALUS, jari=tinggi / 2)
    if total > 0 and benar > 0:
        k.kotak(x, y, lebar * benar / total, tinggi, isi=warna, jari=tinggi / 2)


def cincin_ikon(k: Kanvas, x: float, y: float, diameter: float, warna: str) -> None:
    """Lingkaran cincin sebagai pengganti ikon (tanpa teks)."""
    jari = diameter / 2
    k.cincin(x + jari, y + jari, jari - 0.8, warna=warna, lebar=1.6)

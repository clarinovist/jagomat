"""Grafik PDF Peta Kemampuan (F6): donat skor dan grafik waktu per soal, dengan angka dan legenda seperti web.

Ambang dan konstanta grafik diambil dari peta_v3_grafik; warna dari peta_pdf_gaya. Batang dilukis sebagai kotak, bukan
SVG, dan tinggi batang dihitung dengan rumus yang sama dengan web (skala tinggi grafik web dalam satuan viewBox).
"""
from __future__ import annotations

import math

import peta_laporan_snapshot as snap
import peta_pdf_gaya as g
import peta_v3_grafik as web
from peta_pdf_gambar import Kanvas
from peta_pdf_huruf import lebar_teks

TINGGI_GRAFIK = 46.5  # pt; 62 px cetak
JARAK_BATANG = 2.0
UKURAN_NOMOR = 7.0
UKURAN_ANGKA_DONAT = 20.0
UKURAN_SKALA_DONAT = 9.0
TEBAL_CINCIN = 6.0
TINGGI_LEGENDA = 9.0


def _maks_detik(soal) -> int:
    detik = [b["detik"] for b in soal if b["detik"] is not None]
    return max(detik + [1])


def _tinggi_batang(butir: dict, maks: int) -> float:
    """Tinggi batang dalam satuan viewBox web, lalu diubah ke pt."""
    if butir["detik"] is None:
        unit = web.TINGGI_BATANG_ABU
    else:
        unit = max(web.TINGGI_BATANG_ABU, butir["detik"] / maks * web.TINGGI_WAKTU)
    return unit * TINGGI_GRAFIK / web.TINGGI_WAKTU


def donat(k: Kanvas, x: float, y: float, diameter: float, skor: int) -> float:
    """Donat skor/100 dari arah jam dua belas searah jarum jam, dengan angka skor dan /100 di tengah."""
    cx, cy = x + diameter / 2, y + diameter / 2
    jari = diameter / 2 - TEBAL_CINCIN / 2
    k.cincin(cx, cy, jari, warna=g.DONAT_JALUR, lebar=TEBAL_CINCIN)
    k.busur(cx, cy, jari, math.pi / 2, -2 * math.pi * skor / web.SKALA_SKOR,
            warna=g.DONAT_ISI, lebar=TEBAL_CINCIN)
    angka, skala = str(skor), f"/{web.SKALA_SKOR}"
    lebar_angka = lebar_teks(angka, UKURAN_ANGKA_DONAT, g.JUDUL)
    awal = cx - (lebar_angka + lebar_teks(skala, UKURAN_SKALA_DONAT)) / 2
    atas = cy - UKURAN_ANGKA_DONAT * g.SPASI_BARIS / 2
    k.teks(awal, atas, angka, UKURAN_ANGKA_DONAT, warna=g.TEKS_JUDUL, tebal=g.JUDUL)
    k.teks(awal + lebar_angka, atas + UKURAN_ANGKA_DONAT - UKURAN_SKALA_DONAT, skala, UKURAN_SKALA_DONAT,
           warna=g.TEKS_ISI)
    return diameter


def _kata_legenda(jenis: str) -> str:
    if jenis == web.JENIS_CEPAT:
        return web.COPY_LEG[jenis] % snap.AMBANG_CEPAT_DETIK
    return web.COPY_LEG[jenis]


def _legenda(soal, rata) -> list:
    """(warna, kata) per jenis yang ada, urut seperti web; garis rata-rata di akhir bila ada."""
    ada = []
    for butir in soal:
        jenis = web.jenis_batang(butir)
        if jenis not in ada:
            ada.append(jenis)
    butir = [(g.BATANG_WARNA[jenis], _kata_legenda(jenis))
             for jenis in (web.JENIS_BENAR, web.JENIS_SALAH, web.JENIS_CEPAT, web.JENIS_ABU) if jenis in ada]
    if rata is not None:
        butir.append((g.RATA_WARNA, web.COPY_LEG_RATA % rata))
    return butir


def _tulis_legenda(k: Kanvas, x: float, y: float, soal, rata) -> None:
    geser = x
    for warna, kata in _legenda(soal, rata):
        k.kotak(geser, y + 1.5, 6.0, 6.0, isi=warna)
        geser += 9.0
        geser += k.teks(geser, y, kata, UKURAN_NOMOR, warna=g.TEKS_ISI) + 10.0


def grafik_waktu(k: Kanvas, x: float, y: float, lebar: float, soal, rata) -> float:
    """Batang waktu per nomor, angka nomor di bawahnya, dan legenda; mengembalikan tinggi keseluruhan."""
    maks = _maks_detik(soal)
    slot = lebar / len(soal)
    for indeks, butir in enumerate(soal):
        tinggi = _tinggi_batang(butir, maks)
        k.kotak(x + indeks * slot + JARAK_BATANG / 2, y + TINGGI_GRAFIK - tinggi, slot - JARAK_BATANG, tinggi,
                isi=g.BATANG_WARNA[web.jenis_batang(butir)])
    if rata is not None:
        posisi = min(max(TINGGI_GRAFIK - rata / maks * web.TINGGI_WAKTU * TINGGI_GRAFIK / web.TINGGI_WAKTU, 0),
                     TINGGI_GRAFIK)
        k.garis(x, y + posisi, x + lebar, y + posisi, warna=g.RATA_WARNA, lebar=0.9, putus=(3.0, 2.0))
    baris_nomor = y + TINGGI_GRAFIK + 2.0
    for indeks, butir in enumerate(soal):
        k.teks(x + indeks * slot + slot / 2, baris_nomor, str(butir["nomor"]), UKURAN_NOMOR,
               warna=g.TEKS_ISI, rata="tengah")
    _tulis_legenda(k, x, baris_nomor + UKURAN_NOMOR * g.SPASI_BARIS + 4.0, soal, rata)
    return TINGGI_GRAFIK + 2.0 + UKURAN_NOMOR * g.SPASI_BARIS + 4.0 + TINGGI_LEGENDA

"""Tata letak blok PDF Peta Kemampuan (F6): ukur dulu, lalu gambar, dengan urutan gambar mengikuti DOM web.

Blok adalah fungsi (k, x, y, lebar, tinggi_min) -> tinggi; tinggi_min hanya dipakai kartu agar setara dengan tetangganya
dalam satu baris. Ukur dengan Kanvas(simpan=False) tanpa menulis apa pun. Urutan pemanggilan menentukan urutan teks.
"""
import peta_pdf_gaya as g
from peta_pdf_gambar import Kanvas

JARAK_BLOK = 10.0
JARAK_KOLOM = 12.0
MARGIN_ALUR = g.MARGIN
LEBAR_ALUR = g.LEBAR_ISI


def ukur(blok, lebar: float, tinggi_min: float = 0.0) -> float:
    """Tinggi blok tanpa menulis keluaran."""
    return blok(Kanvas(simpan=False), 0.0, 0.0, lebar, tinggi_min)


def tumpuk(k: Kanvas, x: float, y: float, lebar: float, blok_daftar, jarak: float = JARAK_BLOK) -> float:
    """Gambar blok dari atas ke bawah; blok bertinggi nol tidak menambah jarak."""
    total = 0.0
    for blok in blok_daftar:
        tinggi = blok(k, x, y + total, lebar, 0.0)
        if tinggi > 0:
            total += tinggi + jarak
    return max(total - jarak, 0.0)


def _lebar_kolom(lebar: float, bobot: list, jarak: float) -> list:
    tersedia = lebar - jarak * (len(bobot) - 1)
    total = sum(bobot)
    return [tersedia * b / total for b in bobot]


def baris_kolom(k: Kanvas, x: float, y: float, lebar: float, kolom, jarak: float = JARAK_KOLOM) -> float:
    """Kolom bersisian dengan bobot pecahan (fr); semua kolom setinggi yang terbesar. kolom = [(bobot, blok)]."""
    lebar_kolom = _lebar_kolom(lebar, [bobot for bobot, _ in kolom], jarak)
    tinggi = max(ukur(blok, lk) for (_, blok), lk in zip(kolom, lebar_kolom))
    geser = x
    for (_, blok), lk in zip(kolom, lebar_kolom):
        blok(k, geser, y, lk, tinggi)
        geser += lk + jarak
    return tinggi


def halaman_berbaris(bagian, batas: float) -> list:
    """Alirkan baris ke halaman: tiap bagian mulai di halaman baru; baris yang tidak muat pindah ke halaman berikut.

    bagian = [[baris]], baris = fungsi (k, x, y, lebar) -> tinggi. Mengembalikan daftar Kanvas, satu per halaman.
    Baris setinggi lebih dari satu halaman tetap digambar sendiri di halaman baru (tidak dipotong pemanggil).
    """
    halaman = []
    for daftar in bagian:
        kanvas, y = Kanvas(), 0.0
        halaman.append(kanvas)
        for baris in daftar:
            tinggi = baris(Kanvas(simpan=False), 0.0, 0.0, LEBAR_ALUR)
            if tinggi <= 0:
                continue
            if y > 0 and y + tinggi > batas:
                kanvas, y = Kanvas(), 0.0
                halaman.append(kanvas)
            baris(kanvas, MARGIN_ALUR, MARGIN_ALUR + y, LEBAR_ALUR)
            y += tinggi + JARAK_BLOK
    return halaman


def blok_kosong(k: Kanvas, x: float, y: float, lebar: float, tinggi_min: float = 0.0) -> float:
    """Blok tanpa isi (bagian yang datanya tidak ada): tidak menggambar dan tidak memakan tempat."""
    return 0.0

"""Alat bersama cetakan TKA kelompok Data: gambar SVG berparameter, pengecoh pilihan ganda, dan klaim benar/salah.

Modul ini tidak punya cetakan sendiri; dipakai `tka_cetak_data` (pilihan ganda) dan `tka_cetak_data_b` (klaim).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable

import tka_cetak as C
import tka_gambar_bentuk as bentuk
from tka_gambar import _bingkai

JUMLAH_PENGECOH = 3
JUMLAH_URUTAN = 12
_LEBAR_GAMBAR = 320


def acak_urutan(rng) -> tuple:
    """Urutan acak untuk memilih pengecoh, disimpan di parameter supaya `bangun` tetap deterministik."""
    return tuple(rng.sample(range(JUMLAH_URUTAN), JUMLAH_URUTAN))


def bulat(nilai) -> bool:
    return nilai == int(nilai)


def pilihan_ganda(kunci, kandidat: tuple, urutan: tuple, tulis: Callable, wajar: Callable = bulat) -> tuple:
    """Jawaban benar + tiga pengecoh berbeda.

    `kandidat`: (keterangan, nilai, hitungan). Hitungan kosong = hanya dipakai sebagai jebakan, bukan pilihan.
    """
    terpilih = []
    for i in sorted(range(len(kandidat)), key=lambda n: urutan[n]):
        keterangan, nilai, hitungan = kandidat[i]
        layak = hitungan and len(hitungan) <= C.MAKS_HITUNGAN and nilai > 0 and wajar(nilai)
        if layak and nilai != kunci and nilai not in [n for _, n, _ in terpilih]:
            terpilih = terpilih + [(keterangan, nilai, hitungan)]
    C.syarat(len(terpilih) >= JUMLAH_PENGECOH, "pengecoh kurang dari tiga")
    return (C.Pilihan(tulis(kunci), kunci, benar=True),) + tuple(
        C.Pilihan(tulis(nilai), nilai, keliru=(keterangan, hitungan))
        for keterangan, nilai, hitungan in terpilih[:JUMLAH_PENGECOH])


def jebakan_ganda(kandidat: tuple) -> tuple:
    return tuple((keterangan, nilai) for keterangan, nilai, _ in kandidat)


# --- Klaim untuk bentuk "banyak" dan "bs" -------------------------------------------------------------------------
# Satu klaim = (jenis, argumen, angka yang disebut, nama cara salah atau None).


@dataclass(frozen=True)
class Metode:
    """Satu cara salah: `ukur(jenis, arg)` = hasil menurut anak, `hitung(jenis, arg)` = hitungannya."""

    nama: str
    ukur: Callable
    hitung: Callable


def buat_klaim(rng, daftar: tuple, ukur: Callable, metode: tuple, banyak_benar: tuple) -> tuple:
    """Pilih klaim mana yang benar; klaim salah memakai angka hasil salah satu cara salah."""
    benar = rng.sample(range(len(daftar)), rng.choice(banyak_benar))
    hasil = []
    for i, (jenis, arg) in enumerate(daftar):
        tepat = ukur(jenis, arg)
        C.syarat(tepat > 0, "nilai klaim harus lebih dari nol")
        if i in benar:
            hasil = hasil + [(jenis, arg, tepat, None)]
            continue
        cocok = [m for m in metode if m.ukur(jenis, arg) != tepat and m.ukur(jenis, arg) > 0]
        C.syarat(bool(cocok), "tidak ada cara salah untuk klaim ini")
        pakai = rng.choice(cocok)
        hasil = hasil + [(jenis, arg, pakai.ukur(jenis, arg), pakai.nama)]
    return tuple(hasil)


def pilihan_klaim(klaim: tuple, metode: tuple, tulis: Callable, cara: Callable) -> tuple:
    peta = {m.nama: m for m in metode}
    return tuple(
        C.Pilihan(tulis(jenis, arg, angka), (jenis, arg, angka), benar=nama is None,
                  keliru=() if nama is None else (nama, peta[nama].hitung(jenis, arg)),
                  cara=cara(jenis, arg))
        for jenis, arg, angka, nama in klaim)


def hitung_klaim(klaim: tuple, ukur_kedua: Callable) -> tuple:
    return tuple(ukur_kedua(jenis, arg) == angka for jenis, arg, angka, _ in klaim)


def jebakan_klaim(klaim: tuple, metode: tuple) -> tuple:
    return tuple((m.nama, tuple(m.ukur(jenis, arg) == angka for jenis, arg, angka, _ in klaim)) for m in metode)


# --- Hitungan pendek ----------------------------------------------------------------------------------------------


def jumlah_teks(bagian: tuple) -> str:
    return "%s = %s" % (" + ".join(C.angka(n) for n in bagian), C.angka(sum(bagian)))


def kurang_teks(a, b) -> str:
    besar, kecil = max(a, b), min(a, b)
    return "%s − %s = %s" % (C.angka(besar), C.angka(kecil), C.angka(besar - kecil))


def kali_teks(a, b) -> str:
    return "%s × %s = %s" % (C.angka(a), C.angka(b), C.angka(a * b))


# --- Gambar -------------------------------------------------------------------------------------------------------


def _poligon_bulat(x, y, jari, separuh) -> list:
    awal, akhir = (90, 270) if separuh else (0, 360)
    return [(x + jari * math.cos(math.radians(s)), y - jari * math.sin(math.radians(s)))
            for s in range(awal, akhir + 1, 20)]


def _ikon(x, y, jenis, separuh=False) -> str:
    if jenis == "bulat":
        return bentuk.bidang(_poligon_bulat(x, y, 11, separuh), 0.32)
    if jenis == "kotak":
        kanan = x if separuh else x + 10
        return bentuk.bidang([(x - 10, y - 10), (kanan, y - 10), (kanan, y + 10), (x - 10, y + 10)], 0.32)
    kiri = [(x, y - 12), (x - 8, y - 4), (x - 10, y + 3), (x - 6, y + 9), (x, y + 11)]
    kanan = [(2 * x - u, v) for u, v in kiri[-2:0:-1]]
    return bentuk.bidang(kiri if separuh else kiri + kanan, 0.32) + bentuk.garis((x, y - 12), (x, y + 13))


def _baris_piktogram(y, label, setengah, jenis) -> str:
    """`setengah` = banyak setengah gambar pada baris; None = baris belum digambar (tanda tanya)."""
    isi = [bentuk.teks(8, y + 5, label, 14, "start")]
    if setengah is None:
        return "".join(isi + [bentuk.teks(106, y + 7, "?", 20)])
    banyak = (setengah + 1) // 2
    for j in range(banyak):
        separuh = j == banyak - 1 and setengah % 2 == 1
        isi.append(_ikon(106 + 31 * j, y, jenis, separuh))
    return "".join(isi)


def _alt_piktogram(judul, baris, isi_satu, benda) -> str:
    daftar = ", ".join("%s %s" % (label, "belum digambar" if h is None else "%s gambar" % C.angka(Fraction(h, 2)))
                       for label, h in baris)
    return "Piktogram %s. %s. Satu gambar mewakili %d %s, setengah gambar %d." % (
        judul, daftar, isi_satu, benda, isi_satu // 2)


def piktogram(judul: str, jenis: str, baris: tuple, isi_satu: int, benda: str) -> tuple:
    """(SVG, teks alternatif); `baris` = ((label, banyak setengah gambar atau None), ...)."""
    alt = _alt_piktogram(judul, baris, isi_satu, benda)
    isi = [_baris_piktogram(24 + i * 36, label, setengah, jenis) for i, (label, setengah) in enumerate(baris)]
    pemisah = 24 + len(baris) * 36 - 10
    isi.append(bentuk.garis((8, pemisah), (312, pemisah)))
    for i, nilai in enumerate((isi_satu, isi_satu // 2)):
        y = pemisah + 24 + i * 32
        isi.append(_ikon(28, y, jenis, i == 1))
        isi.append(bentuk.teks(50, y + 5, "= %s %s" % (C.angka(nilai), benda), 14, "start"))
    return _bingkai(alt, "".join(isi), pemisah + 76), alt


def _garis_bantu(y) -> str:
    return ('<line x1="44" y1="%.1f" x2="312" y2="%.1f" stroke="currentColor" stroke-width="1" '
            'stroke-opacity="0.3"/>' % (y, y))


def diagram_batang(cerita: str, judul: str, data: tuple, skala: int) -> tuple:
    """(SVG, alt) diagram batang berskala `skala`; `data` = ((label, nilai), ...) dengan nilai kelipatan skala."""
    alt = "Diagram batang %s: %s." % (cerita, ", ".join("%s %s" % (label, C.angka(n)) for label, n in data))
    dasar, tinggi_bidang = 200, 162
    banyak_garis = max(nilai for _, nilai in data) // skala + 1
    jarak = tinggi_bidang / banyak_garis
    isi = [bentuk.teks(8, 20, judul, 14, "start")]
    for g in range(banyak_garis + 1):
        y = dasar - g * jarak
        isi.append(_garis_bantu(y) + bentuk.teks(38, y + 5, C.angka(g * skala), 13, "end"))
    isi.append(bentuk.garis((44, dasar - tinggi_bidang - 4), (44, dasar)) + bentuk.garis((44, dasar), (312, dasar)))
    lebar_slot = 264 / len(data)
    for i, (label, nilai) in enumerate(data):
        tengah = 46 + lebar_slot * (i + 0.5)
        tinggi = nilai / skala * jarak
        isi.append(bentuk.kotak(tengah - 15, dasar - tinggi, 30, tinggi, 0.35, "batang"))
        isi.append(bentuk.teks(tengah, dasar + 20, label, 13))
    return _bingkai(alt, "".join(isi), dasar + 30), alt


def tabel(judul: str, kepala: tuple, baris: tuple) -> tuple:
    """(SVG, alt) tabel dengan baris kepala berlatar gelap."""
    rincian = "; ".join(", ".join(str(nilai) for nilai in deret) for deret in baris)
    alt = "Tabel %s. Kolom: %s. Isi: %s." % (judul, ", ".join(kepala), rincian)
    semua = (kepala,) + tuple(baris)
    lebar = 300 / len(kepala)
    isi = []
    for i, deret in enumerate(semua):
        y = 6 + i * 32
        for j, nilai in enumerate(deret):
            x = (_LEBAR_GAMBAR - 300) / 2 + j * lebar
            isi.append(bentuk.kotak(x, y, lebar, 32, 0 if i else 0.15))
            isi.append(bentuk.teks(x + lebar / 2, y + 21, nilai, 14))
    return _bingkai(alt, "".join(isi), len(semua) * 32 + 12), alt


CETAKAN = ()

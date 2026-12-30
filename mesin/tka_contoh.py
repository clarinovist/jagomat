"""Soal CONTOH Tryout TKA untuk pratinjau dan tes: enam soal yang diulang sampai 30.

Bukan bahan latihan: soal asli disusun guru lalu diimpor lewat `scripts/tka_impor.py`.
"""
from __future__ import annotations

from dataclasses import replace

import tka_soal
from tka_soal import Soal

_AWALAN = "Contoh: "
_DIAGRAM = "contoh_diagram_batang"


def _butir(materi: str, bentuk: str, tanya: str, opsi: tuple, kunci: tuple, bahas: str, gambar: str = "") -> Soal:
    return Soal(1, materi, tka_soal.MATERI[materi], bentuk, _AWALAN + tanya, opsi, kunci, bahas, gambar)


_DASAR = (
    _butir("Pecahan senilai, dengan gambar dan simbol", "pg", "Pecahan yang senilai dengan 1/2 adalah ...",
           ("2/4", "2/3", "3/4", "1/4"), (0,), "Pembilang dan penyebut 1/2 sama-sama dikali 2, hasilnya 2/4."),
    _butir("Penyajian data: gambar, piktogram, diagram batang, tabel", "pg",
           "Pada hari apa buku paling banyak dipinjam?", ("Senin", "Selasa", "Rabu", "Kamis"), (1,),
           "Batang paling tinggi ada pada hari Selasa.", _DIAGRAM),
    _butir("Kelipatan, faktor, KPK, dan FPB", "banyak", "Pilih semua bilangan yang habis dibagi 4.",
           ("12", "14", "20", "22"), (0, 2), "12 dibagi 4 = 3 dan 20 dibagi 4 = 5, tanpa sisa."),
    _butir("Bentuk segitiga, segiempat, segi banyak", "banyak", "Pilih semua bangun yang punya empat sisi.",
           ("Persegi", "Segitiga", "Persegi panjang", "Segi lima"), (0, 2),
           "Persegi dan persegi panjang sama-sama punya empat sisi."),
    _butir("Hubungan satuan panjang (mm sampai km)", "bs", "Tentukan pernyataan yang benar.",
           ("1 m = 100 cm", "1 km = 100 m", "1 cm = 10 mm"), (0, 2), "1 km sama dengan 1.000 m."),
    _butir("Mengambil informasi dan memakai data", "bs", "Lihat diagram. Tentukan pernyataan yang benar.",
           ("Hari Selasa paling banyak.", "Hari Rabu dipinjam 5 buku.", "Senin dan Rabu berjumlah 7 buku."),
           (0, 2), "Hari Rabu hanya 3 buku, sedangkan 4 + 3 = 7.", _DIAGRAM),
)

SOAL = tuple(replace(_DASAR[i % len(_DASAR)], no=i + 1) for i in range(tka_soal.JUMLAH_SOAL))

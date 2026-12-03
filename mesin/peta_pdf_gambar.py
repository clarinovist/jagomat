"""Primitif gambar PDF Peta Kemampuan (F6): teks, kotak, lingkaran, busur, garis, poligon, lengkung, gambar, dan putar.

Koordinat dihitung dari pojok kiri atas halaman seperti CSS, dalam titik PDF. Operator content stream ditulis tanpa
kompresi agar teks tetap terbaca pemeriksa biasa (aliran gambar dikompres di peta_pdf_objek). Warna selalu datang dari
pemanggil sebagai heks token design_tokens. Kanvas(simpan=False) hanya dipakai untuk mengukur tinggi: pemanggilan yang
sama tetap berjalan tanpa keluaran.
"""
from __future__ import annotations

import math
import re

import peta_pdf_ttf as ttf
from peta_pdf_huruf import aman, lebar_teks

LEBAR_HALAMAN = 595.28
TINGGI_HALAMAN = 841.89
SPASI = 1.25  # tinggi baris relatif terhadap ukuran huruf (line-height)
GARIS_DASAR = 0.88  # jarak garis dasar dari sisi atas kotak baris, relatif terhadap ukuran huruf
KAPPA = 0.5523  # pendekatan Bezier untuk seperempat lingkaran
SAPUAN_SEGMEN = math.pi / 2  # busur dipecah per 90 derajat
FONT = {False: "F1", True: "F2", "judul": "F3"}  # Be Vietnam Pro 400/700 dan Plus Jakarta Sans 800 (peta_pdf_ttf)
_PEMISAH_SPASI = re.compile(r"(\s+)")


def _rgb(hexa: str) -> tuple:
    isi = hexa.lstrip("#")
    if len(isi) == 3:
        isi = "".join(dua * 2 for dua in isi)
    return tuple(int(isi[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _warna(hexa: str) -> str:
    return "%.3f %.3f %.3f" % _rgb(hexa)


def _titik(x: float, y: float) -> str:
    return "%.2f %.2f" % (x, y)


def _jalur_kotak(kiri: float, bawah: float, lebar: float, tinggi: float, jari: float) -> str:
    """Jalur kotak dengan sudut membulat (Bezier); jari dibatasi setengah sisi terpendek."""
    if lebar <= 0 or tinggi <= 0:
        return ""
    jari = min(jari, lebar / 2, tinggi / 2)
    if jari <= 0:
        return f"{_titik(kiri, bawah)} {lebar:.2f} {tinggi:.2f} re"
    k = KAPPA * jari
    kanan, atas = kiri + lebar, bawah + tinggi
    return " ".join([
        f"{_titik(kiri + jari, bawah)} m",
        f"{_titik(kanan - jari, bawah)} l",
        f"{_titik(kanan - jari + k, bawah)} {_titik(kanan, bawah + jari - k)} {_titik(kanan, bawah + jari)} c",
        f"{_titik(kanan, atas - jari)} l",
        f"{_titik(kanan, atas - jari + k)} {_titik(kanan - jari + k, atas)} {_titik(kanan - jari, atas)} c",
        f"{_titik(kiri + jari, atas)} l",
        f"{_titik(kiri + jari - k, atas)} {_titik(kiri, atas - jari + k)} {_titik(kiri, atas - jari)} c",
        f"{_titik(kiri, bawah + jari)} l",
        f"{_titik(kiri, bawah + jari - k)} {_titik(kiri + jari - k, bawah)} {_titik(kiri + jari, bawah)} c h",
    ])


def _jalur_busur(cx: float, cy: float, r: float, mulai: float, sapuan: float) -> str:
    """Busur lingkaran (koordinat PDF, y ke atas) dari sudut mulai; sapuan negatif searah jarum jam."""
    segmen = max(1, math.ceil(abs(sapuan) / SAPUAN_SEGMEN))
    langkah = sapuan / segmen
    k = 4.0 / 3.0 * math.tan(langkah / 4.0) * r
    theta = mulai
    p0 = (cx + r * math.cos(theta), cy + r * math.sin(theta))
    jalur = [f"{_titik(*p0)} m"]
    for _ in range(segmen):
        t1 = theta + langkah
        p1 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
        c1 = (p0[0] - k * math.sin(theta), p0[1] + k * math.cos(theta))
        c2 = (p1[0] + k * math.sin(t1), p1[1] - k * math.cos(t1))
        jalur.append(f"{_titik(*c1)} {_titik(*c2)} {_titik(*p1)} c")
        theta, p0 = t1, p1
    return " ".join(jalur)


def _jalur_titik(titik) -> str:
    """Jalur poligon dari titik (x, y) dengan koordinat atas-kiri."""
    return " ".join(f"{_titik(x, TINGGI_HALAMAN - y)} {'m' if i == 0 else 'l'}" for i, (x, y) in enumerate(titik))


def _tanpa_spasi_akhir(potongan: list) -> list:
    keluar = list(potongan)
    while keluar and keluar[-1][0].isspace():
        keluar.pop()
    return keluar


def _bungkus_runs(runs, ukuran: float, maks: float) -> list:
    """Bungkus potongan (isi, tebal, warna, latar) per kata ke baris selebar maks; mengembalikan daftar baris."""
    potongan = [(bagian, tebal, warna, latar)
                for isi, tebal, warna, latar in runs
                for bagian in _PEMISAH_SPASI.split(str(isi)) if bagian]
    baris, aktif, lebar_aktif = [], [], 0.0
    for bagian in potongan:
        isi, tebal = bagian[0], bagian[1]
        lebar_bagian = lebar_teks(isi, ukuran, tebal)
        if isi.isspace():
            if aktif:
                aktif.append(bagian)
                lebar_aktif += lebar_bagian
            continue
        if aktif and lebar_aktif + lebar_bagian > maks:
            baris.append(_tanpa_spasi_akhir(aktif))
            aktif, lebar_aktif = [], 0.0
        aktif.append(bagian)
        lebar_aktif += lebar_bagian
    if aktif or not baris:
        baris.append(_tanpa_spasi_akhir(aktif))
    return baris


def _gabung_sejenis(potongan: list) -> list:
    """Gabung potongan berurutan yang gayanya sama (tebal, warna, latar) agar satu frasa tetap satu operator Tj."""
    hasil = []
    for isi, tebal, warna, latar in potongan:
        if hasil and hasil[-1][1:] == (tebal, warna, latar):
            hasil[-1] = (hasil[-1][0] + isi, tebal, warna, latar)
        else:
            hasil.append((isi, tebal, warna, latar))
    return hasil


class Kanvas:
    """Operator content stream satu halaman; simpan=False hanya mengukur (tanpa keluaran)."""

    def __init__(self, simpan: bool = True):
        self.simpan = simpan
        self.perintah = []
        self.nama_gambar = set()

    def _tulis(self, baris: str) -> None:
        if self.simpan:
            self.perintah.append(baris)

    def teks(self, x, y, isi, ukuran, *, warna, tebal=False, rata="kiri") -> float:
        """Satu baris teks; y adalah sisi atas kotak baris. Mengembalikan lebar teks."""
        isi = str(isi)
        lebar = lebar_teks(isi, ukuran, tebal)
        if not isi.strip():
            return lebar
        x_awal = {"tengah": x - lebar / 2, "kanan": x - lebar}.get(rata, x)
        garis_dasar = TINGGI_HALAMAN - (y + ukuran * GARIS_DASAR)
        self._tulis(f"BT /{FONT[ttf.gaya(tebal)]} {ukuran:.2f} Tf {_warna(warna)} rg 1 0 0 1 "
                    f"{x_awal:.2f} {garis_dasar:.2f} Tm ({aman(isi)}) Tj ET")
        return lebar

    def paragraf_campur(self, x, y, lebar, runs, ukuran, *, spasi=SPASI) -> float:
        """Paragraf dari potongan (isi, tebal, warna, latar) yang dibungkus per kata; mengembalikan tinggi."""
        baris = _bungkus_runs(runs, ukuran, lebar)
        tinggi_baris = ukuran * spasi
        for indeks, potongan in enumerate(baris):
            cx, cy = x, y + indeks * tinggi_baris
            for isi, tebal, warna, latar in _gabung_sejenis(potongan):
                lebar_isi = lebar_teks(isi, ukuran, tebal)
                if latar:
                    self.kotak(cx, cy, lebar_isi, tinggi_baris, isi=latar)
                self.teks(cx, cy, isi, ukuran, warna=warna, tebal=tebal)
                cx += lebar_isi
        return len(baris) * tinggi_baris

    def paragraf(self, x, y, lebar, isi, ukuran, *, warna, tebal=False, spasi=SPASI) -> float:
        return self.paragraf_campur(x, y, lebar, [(isi, tebal, warna, None)], ukuran, spasi=spasi)

    def kotak(self, x, y, lebar, tinggi, *, isi=None, tepi=None, tebal_tepi=0.75, jari=0.0) -> None:
        """Kotak dengan latar isi dan tepi (garis di dalam kotak); jari 0 berarti sudut tajam."""
        bawah = TINGGI_HALAMAN - (y + tinggi)
        if isi and lebar > 0 and tinggi > 0:
            self._tulis(f"{_warna(isi)} rg {_jalur_kotak(x, bawah, lebar, tinggi, jari)} f")
        if tepi and lebar > tebal_tepi and tinggi > tebal_tepi:
            setengah = tebal_tepi / 2
            jalur = _jalur_kotak(x + setengah, bawah + setengah, lebar - tebal_tepi, tinggi - tebal_tepi,
                                 max(jari - setengah, 0.0))
            self._tulis(f"{_warna(tepi)} RG {tebal_tepi:.2f} w {jalur} S")

    def lingkaran(self, cx, cy, r, *, isi) -> None:
        self._tulis(f"{_warna(isi)} rg {_jalur_busur(cx, TINGGI_HALAMAN - cy, r, 0.0, 2 * math.pi)} h f")

    def cincin(self, cx, cy, r, *, warna, lebar) -> None:
        self._tulis(f"{_warna(warna)} RG {lebar:.2f} w {_jalur_busur(cx, TINGGI_HALAMAN - cy, r, 0.0, 2 * math.pi)} S")

    def busur(self, cx, cy, r, mulai, sapuan, *, warna, lebar) -> None:
        """Busur bergaris ujung bulat; sudut radian dari sumbu x PDF, berlawanan jarum jam."""
        self._tulis(f"{_warna(warna)} RG {lebar:.2f} w 1 J "
                    f"{_jalur_busur(cx, TINGGI_HALAMAN - cy, r, mulai, sapuan)} S 0 J")

    def garis(self, x1, y1, x2, y2, *, warna, lebar, putus=None) -> None:
        pola = f"[{putus[0]:.2f} {putus[1]:.2f}] 0 d " if putus else ""
        akhir = " [] 0 d" if putus else ""
        self._tulis(f"{_warna(warna)} RG {lebar:.2f} w {pola}{_titik(x1, TINGGI_HALAMAN - y1)} m "
                    f"{_titik(x2, TINGGI_HALAMAN - y2)} l S{akhir}")

    def segi(self, titik, *, isi) -> None:
        self._tulis(f"{_warna(isi)} rg {_jalur_titik(titik)} h f")

    def polilini(self, titik, *, warna, lebar) -> None:
        self._tulis(f"{_warna(warna)} RG {lebar:.2f} w 1 J 1 j {_jalur_titik(titik)} S 0 J 0 j")

    def bintang(self, cx, cy, r_luar, *, isi) -> None:
        """Bintang lima sudut dengan puncak di atas (koordinat atas-kiri)."""
        titik = []
        for indeks in range(10):
            jari = r_luar if indeks % 2 == 0 else r_luar * 0.5
            sudut = -math.pi / 2 + indeks * math.pi / 5
            titik.append((cx + jari * math.cos(sudut), cy + jari * math.sin(sudut)))
        self.segi(titik, isi=isi)

    def kurva(self, segmen, *, warna, lebar) -> None:
        """Garis lengkung ujung bulat; segmen ('M'|'L', x, y) atau ('C', x1, y1, x2, y2, x, y), koordinat atas-kiri."""
        bagian = []
        for potongan in segmen:
            perintah, angka = potongan[0], potongan[1:]
            if perintah == "C":
                titik = " ".join(_titik(angka[i], TINGGI_HALAMAN - angka[i + 1]) for i in (0, 2, 4))
                bagian.append(f"{titik} c")
            else:
                bagian.append(f"{_titik(angka[0], TINGGI_HALAMAN - angka[1])} {'m' if perintah == 'M' else 'l'}")
        self._tulis(f"{_warna(warna)} RG {lebar:.2f} w 1 J 1 j {' '.join(bagian)} S 0 J 0 j")

    def gambar(self, nama, x, y, lebar, tinggi) -> None:
        """Tempatkan Image XObject bernama nama di kotak atas-kiri (x, y)."""
        self.nama_gambar.add(nama)
        self._tulis(f"q {lebar:.2f} 0 0 {tinggi:.2f} {x:.2f} {TINGGI_HALAMAN - y - tinggi:.2f} cm /{nama} Do Q")

    def mulai_putar(self, cx, cy, derajat) -> None:
        """Putar isi di sekitar (cx, cy) dengan sudut gaya CSS (positif searah jarum jam)."""
        sudut = -math.radians(derajat)
        a, b = math.cos(sudut), math.sin(sudut)
        px, py = cx, TINGGI_HALAMAN - cy
        self._tulis(f"q {a:.5f} {b:.5f} {-b:.5f} {a:.5f} "
                    f"{px - a * px + b * py:.2f} {py - b * px - a * py:.2f} cm")

    def akhiri_putar(self) -> None:
        self._tulis("Q")

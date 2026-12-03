"""Halaman 1 PDF Peta Kemampuan (F6): kepala, hero dan skor, peta pulau, detail/temuan/urutan, dan perilaku belajar.

Urutan gambar, dan karena itu urutan teks di berkas, mengikuti _halaman_1 di peta_laporan_ortu_v3: kiri lebih dulu.
Susunan kolom mengikuti kisi cetak K8 (atas 1.1fr/1fr; bawah 1.6fr/1fr/0.9fr).
"""
from __future__ import annotations

import design_tokens as T
import peta_pdf_gaya as g
import peta_pdf_grafik as grafik
import peta_pdf_kartu as kt
import peta_pdf_materi as materi
import peta_pdf_merek as merek
import peta_pdf_perilaku as perilaku
from peta_pdf_proses import punya_proses
import peta_v3_aturan as aturan
import peta_v3_halaman1 as web
from peta_pdf_alur import JARAK_BLOK, baris_kolom, tumpuk, ukur
from peta_pdf_gambar import SPASI, Kanvas
from peta_pdf_huruf import lebar_teks
from peta_v3_html import tanggal

JARAK_JUDUL_INFO = 2.0
JARAK_MEREK_KEPALA = 12.0  # ruang antara merek dan kolom judul (kisi kepala web)
UKURAN_MEREK = 12.0
UKURAN_TAGLINE = 8.5
UKURAN_JUDUL = 13.8  # h2 v4: 1.15rem (peta_style_laporan_v4)
UKURAN_INFO = 11.0  # .92rem pada baris informasi di web
UKURAN_KATEGORI = 16.0
UKURAN_KALIMAT = 9.5
UKURAN_GELEMBUNG = 8.0
JARAK_HERO_BARIS = 4.0
PAD_HERO = 9.0
JARAK_HERO_TEKS = 10.0
DIAMETER_SKOR = 64.0
JARAK_SKOR = 12.0
JARAK_LEGENDA = 13.0
UKURAN_LEGENDA = 9.0
UKURAN_SKOR_KET = 8.5
JARAK_TITIK_LEGENDA = 11.0
DIAMETER_TITIK_LEGENDA = 6.0
KOLOM_ATAS = (1.1, 1.0)
KOLOM_BAWAH = (1.6, 1.0, 0.9)


def _baris_info(isi: dict) -> str:
    potongan = [web.COPY_INFO]
    if isi["kelas"] is not None:
        potongan.append(web.COPY_INFO_KELAS % isi["kelas"])
    potongan.append(tanggal(isi["tanggal_cek"]))
    return web.SEPARATOR_INFO.join(potongan)


def _teks_tengah(k, x: float, y: float, lebar: float, teks: str, ukuran: float, warna: str, *, tebal: bool = False):
    """Satu baris teks di tengah kolom; teks yang lebih lebar dari kolom mulai dari tepi kiri."""
    geser = max(0.0, (lebar - lebar_teks(teks, ukuran, tebal=tebal)) / 2)
    k.teks(x + geser, y, teks, ukuran, warna=warna, tebal=tebal)


def _blok_kepala(isi: dict):
    """Kepala seperti web: merek di kiri; judul dan baris informasi di tengah sisa lebar (kolom 1fr)."""
    def blok(k, x, y, lebar, tinggi_min=0.0):
        lebar_lambang = merek.tulis_lambang(k, x, y, g.LOGO_PT)
        gx = x + lebar_lambang + 8.0
        k.teks(gx, y + 2, T.NAMA_PRODUK, UKURAN_MEREK, warna=g.TEKS_JUDUL, tebal=g.JUDUL)
        k.teks(gx, y + 2 + UKURAN_MEREK * SPASI, T.TAGLINE, UKURAN_TAGLINE, warna=g.TEKS_ISI)
        lebar_merek = max(lebar_teks(T.NAMA_PRODUK, UKURAN_MEREK, tebal=g.JUDUL), lebar_teks(T.TAGLINE, UKURAN_TAGLINE))
        mulai = gx + lebar_merek + JARAK_MEREK_KEPALA
        lebar_kolom = x + lebar - mulai
        _teks_tengah(k, mulai, y, lebar_kolom, web.COPY_JUDUL, UKURAN_JUDUL, g.TEKS_JUDUL, tebal=g.JUDUL)
        y_info = y + UKURAN_JUDUL * SPASI + JARAK_JUDUL_INFO
        _teks_tengah(k, mulai, y_info, lebar_kolom, _baris_info(isi), UKURAN_INFO, g.TEKS_ISI)
        return max(tinggi_min, g.LOGO_PT, y_info + UKURAN_INFO * SPASI - y)
    return blok


def _isi_hero(isi: dict, daftar: list):
    """Teks hero: label gelembung, kategori tebal, lalu kalimat ringkas dari status per materi."""
    kalimat = web.kalimat_ringkas(daftar)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        kt.pil(k, x, y, web.COPY_GELEMBUNG, g.KARTU, ukuran=UKURAN_GELEMBUNG)
        y_kategori = y + kt.tinggi_pil(UKURAN_GELEMBUNG) + JARAK_HERO_BARIS
        cur = y_kategori + k.paragraf(x, y_kategori, lebar, isi["kategori"], UKURAN_KATEGORI,
                                      warna=g.TEKS_JUDUL, tebal=g.JUDUL)
        for teks in kalimat:
            cur += JARAK_HERO_BARIS
            cur += k.paragraf(x, cur, lebar, teks, UKURAN_KALIMAT, warna=g.TEKS_ISI)
        return max(tinggi_min, cur - y)
    return blok


def _blok_hero(isi: dict, daftar: list):
    """Panel hero: maskot di kiri, teks di kanan (kisi 96 px di web)."""
    isi_teks = _isi_hero(isi, daftar)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        lebar_teks = lebar - 2 * PAD_HERO - g.MASKOT_PT - JARAK_HERO_TEKS
        tinggi = max(tinggi_min, 2 * PAD_HERO + max(g.MASKOT_PT, ukur(isi_teks, lebar_teks)))
        k.kotak(x, y, lebar, tinggi, isi=g.HERO_ATAS, tepi=g.HERO_TEPI, tebal_tepi=g.TEBAL_TEPI,
                jari=g.JARI_KARTU)
        merek.tulis_maskot(k, x + PAD_HERO, y + PAD_HERO, g.MASKOT_PT)
        isi_teks(k, x + PAD_HERO + g.MASKOT_PT + JARAK_HERO_TEKS, y + PAD_HERO, lebar_teks, 0.0)
        return tinggi
    return blok


def _kalimat_benar(isi: dict) -> str:
    """Kalimat soal benar butuh butir per soal; laporan lama tidak menyebutnya."""
    if not punya_proses(isi):
        return ""
    return web.COPY_SKOR_BENAR % (isi["grid"].count(1), isi["jumlah_soal"])


def _isi_skor(isi: dict, daftar: list):
    """Teks kartu skor: judul, legenda per status dengan jumlah materi, lalu hitungan soal benar."""
    kalimat_benar = _kalimat_benar(isi)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        cur = y + k.paragraf(x, y, lebar, web.COPY_SKOR_JUDUL, g.UKURAN_H3, warna=g.TEKS_JUDUL, tebal=g.JUDUL)
        cur += 4.0
        for status in aturan.URUTAN_STATUS:
            jumlah = sum(1 for m in daftar if m["status"] == status)
            k.kotak(x, cur + 2.0, DIAMETER_TITIK_LEGENDA, DIAMETER_TITIK_LEGENDA,
                    isi=g.STATUS_WARNA[status]["titik"], jari=DIAMETER_TITIK_LEGENDA / 2)
            lebar_status = k.teks(x + JARAK_TITIK_LEGENDA, cur, status, UKURAN_LEGENDA, warna=g.TEKS_JUDUL)
            k.teks(x + JARAK_TITIK_LEGENDA + lebar_status + 4.0, cur, web.COPY_JUMLAH_MATERI % jumlah,
                   UKURAN_SKOR_KET, warna=g.TEKS_ISI, tebal=True)
            cur += JARAK_LEGENDA
        if kalimat_benar:
            cur += 2.0
            cur += k.paragraf(x, cur, lebar, kalimat_benar, UKURAN_SKOR_KET, warna=g.TEKS_ISI)
        return max(tinggi_min, cur - y)
    return blok


def _blok_skor(isi: dict, daftar: list):
    """Kartu skor: donat skor/100 di kiri, teks di kanan."""
    isi_teks = _isi_skor(isi, daftar)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        lebar_teks = lebar - 2 * g.PAD_KARTU - DIAMETER_SKOR - JARAK_SKOR
        tinggi = max(tinggi_min, 2 * g.PAD_KARTU + max(DIAMETER_SKOR, ukur(isi_teks, lebar_teks)))
        k.kotak(x, y, lebar, tinggi, isi=g.KARTU, tepi=g.TEPI_KARTU, tebal_tepi=g.TEBAL_TEPI, jari=g.JARI_KARTU)
        grafik.donat(k, x + g.PAD_KARTU, y + g.PAD_KARTU, DIAMETER_SKOR, int(isi["skor"]))
        isi_teks(k, x + g.PAD_KARTU + DIAMETER_SKOR + JARAK_SKOR, y + g.PAD_KARTU, lebar_teks, 0.0)
        return tinggi
    return blok


def baris_halaman1(isi: dict, daftar: list) -> list:
    """Baris halaman 1 dari atas ke bawah; tiap baris (k, x, y, lebar) -> tinggi, untuk dialirkan ke halaman."""
    return [
        _blok_kepala(isi),
        lambda k, x, y, lebar, tinggi_min=0.0: baris_kolom(k, x, y, lebar, [(KOLOM_ATAS[0], _blok_hero(isi, daftar)),
                                                            (KOLOM_ATAS[1], _blok_skor(isi, daftar))]),
        materi.blok_peta(daftar, isi["kelas"]),
        lambda k, x, y, lebar, tinggi_min=0.0: baris_kolom(k, x, y, lebar, [(KOLOM_BAWAH[0], materi.blok_detail(daftar)),
                                                            (KOLOM_BAWAH[1], materi.blok_temuan(daftar)),
                                                            (KOLOM_BAWAH[2], materi.blok_urutan(daftar))]),
        perilaku.blok_perilaku(isi, daftar),
    ]


def tulis_halaman1(k: Kanvas, isi: dict, daftar: list) -> float:
    """Gambar semua baris halaman 1 tanpa paginasi; mengembalikan tinggi isi tanpa margin (untuk uji ukuran)."""
    return tumpuk(k, g.MARGIN, g.MARGIN, g.LEBAR_ISI, baris_halaman1(isi, daftar))

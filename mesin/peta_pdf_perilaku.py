"""Kartu perilaku belajar PDF Peta Kemampuan (F6): empat butir dengan status dan kalimat dari peta_v3_perilaku.

Status dan ambang diambil dari peta_v3_aturan. Kalimat butir memakai tiga penolong privat peta_v3_perilaku
(_kalimat_ketekunan, _kalimat_sulit, _kalimat_periksa) karena kalimat itu hanya tersedia lewat fungsi tersebut;
tidak ada salinan kalimat di sini. Ikon memakai cincin tanpa glif.
"""
from __future__ import annotations

import peta_pdf_gaya as g
import peta_pdf_kartu as kt
import peta_v3_aturan as aturan
import peta_v3_perilaku as web
from peta_pdf_alur import baris_kolom, blok_kosong
from peta_pdf_gambar import SPASI
from peta_pdf_proses import punya_proses

JARAK_BUTIR = 8.0
JARAK_JUDUL_BUTIR = 3.0
UKURAN_BUTIR = 9.0
DIAMETER_IKON = 12.0
JARAK_IKON_TEKS = 5.0


def _blok_butir(judul: str, status: tuple, kalimat: str):
    """Butir: ikon cincin dan judul tebal, label status berpil, lalu kalimat (urutan seperti web)."""
    label, nada = status

    def blok(k, x, y, lebar, tinggi_min=0.0):
        dalam = lebar - DIAMETER_IKON - JARAK_IKON_TEKS
        h_judul = kt.tinggi_teks(judul, dalam, UKURAN_BUTIR, tebal=True)
        y_pil = y + max(h_judul, DIAMETER_IKON) + JARAK_JUDUL_BUTIR
        y_kalimat = y_pil + kt.tinggi_pil() + JARAK_JUDUL_BUTIR
        h_kalimat = kt.tinggi_teks(kalimat, lebar, g.UKURAN_KECIL)
        tinggi = max(tinggi_min, y_kalimat + h_kalimat - y)
        kt.cincin_ikon(k, x, y, DIAMETER_IKON, g.AKSEN_SOROT)
        k.paragraf(x + DIAMETER_IKON + JARAK_IKON_TEKS, y, dalam, judul, UKURAN_BUTIR,
                   warna=g.TEKS_JUDUL, tebal=True)
        kt.pil(k, x, y_pil, label, g.NADA_LATAR[nada])
        k.paragraf(x, y_kalimat, lebar, kalimat, g.UKURAN_KECIL, warna=g.TEKS_ISI)
        return tinggi
    return blok


def _butir_perilaku(isi: dict, daftar: list) -> list:
    soal = isi["soal"]
    jendela_benar, jendela = aturan.benar_di_akhir(soal)
    lemah, semua_dikenal = aturan.soal_cepat_di_materi_lemah(soal, daftar)
    total_ganti = sum(butir["ganti"] for butir in soal)
    maks_ganti = max((butir["ganti"] for butir in soal), default=0)
    return [
        _blok_butir(web.COPY_KETEKUNAN, aturan.status_ketekunan(isi["dilewati"]),
                    web._kalimat_ketekunan(isi["dilewati"], isi["jumlah_soal"])),
        _blok_butir(web.COPY_FOKUS, aturan.status_fokus_akhir(jendela_benar, jendela),
                    web.COPY_FOKUS_ISI % (jendela_benar, jendela)),
        _blok_butir(web.COPY_SULIT, aturan.status_saat_sulit(isi["jumlah_cepat"]),
                    web._kalimat_sulit(isi["jumlah_cepat"], lemah, semua_dikenal)),
        _blok_butir(web.COPY_PERIKSA, aturan.status_periksa_ulang(total_ganti),
                    web._kalimat_periksa(total_ganti, maks_ganti)),
    ]


def blok_perilaku(isi: dict, daftar: list):
    """Kartu perilaku: keterangan jumlah soal, lalu empat butir sebaris. Laporan lama tanpa butir tidak memuatnya."""
    if not punya_proses(isi):
        return blok_kosong
    butir = _butir_perilaku(isi, daftar)

    def isi_kartu(k, x, y, lebar, tinggi_min=0.0):
        tinggi_sub = k.paragraf(x, y, lebar, web.COPY_SUB % isi["jumlah_soal"], g.UKURAN_KECIL, warna=g.TEKS_ISI)
        atas = y + tinggi_sub + JARAK_BUTIR
        kolom = [(1.0, blok) for blok in butir]
        return tinggi_sub + JARAK_BUTIR + baris_kolom(k, x, atas, lebar, kolom, jarak=JARAK_BUTIR)
    return kt.blok_kartu(web.COPY_JUDUL, isi_kartu)

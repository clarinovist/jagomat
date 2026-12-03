"""Bagian materi PDF Peta Kemampuan (F6): peta pulau, detail penguasaan, temuan utama, dan urutan belajar.

Kalimat dan urutan teks sama dengan peta_v3_materi (web); konstanta dibaca dari sana, tidak disalin. Pulau dan baris
dilukis sebagai kotak dan pil; ikon tidak memakai glif.
"""
from __future__ import annotations

import peta_laporan_ortu_pages as v1
import peta_laporan_snapshot as snap
import peta_pdf_gaya as g
import peta_pdf_kartu as kt
import peta_v3_aturan as aturan
import peta_v3_materi as web
from peta_laporan_ortu_v2 import COPY_URUTAN
from peta_pdf_alur import baris_kolom, blok_kosong
from peta_pdf_gambar import SPASI
from peta_pdf_huruf import lebar_teks

JARAK_ISI = 4.0
JARAK_PULAU = 6.0
PAD_PULAU = 6.0
JARAK_BARIS = 8.0
TINGGI_METER = 5.0
LEBAR_MARKA = 12.0
JARAK_MARKA = 6.0


def urut_temuan(daftar: list) -> list:
    """Dikuasai dulu, lalu Perlu diperkuat, lalu Belum dikuasai; urutan di dalam status tetap dari daftar."""
    return sorted(daftar, key=lambda m: aturan.URUTAN_STATUS.index(m["status"]))


def _nilai(materi: dict) -> str:
    return v1.COPY_BENAR % (materi["benar"], materi["total"])


def _blok_pulau(indeks: int, materi: dict):
    """Pulau satu materi: nomor urut, nama tebal, nilai benar, dan label status berpil."""
    warna = g.STATUS_WARNA[materi["status"]]
    nilai = _nilai(materi)

    def blok(k, x, y, lebar, tinggi_min=0.0):
        dalam = lebar - 2 * PAD_PULAU
        lebar_nomor = lebar_teks(str(indeks), g.UKURAN_KECIL, True) + 4
        lebar_nama = dalam - lebar_nomor
        h_nama = kt.tinggi_teks(materi["materi"], lebar_nama, g.UKURAN_ISI, tebal=True)
        h_nilai = kt.tinggi_teks(nilai, dalam, g.UKURAN_KECIL)
        y_nilai = y + PAD_PULAU + max(h_nama, g.UKURAN_KECIL * SPASI) + 2
        y_pil = y_nilai + h_nilai + 4
        tinggi = max(tinggi_min, y_pil + kt.tinggi_pil() + PAD_PULAU - y)
        k.kotak(x, y, lebar, tinggi, isi=g.KARTU, tepi=warna["tepi"], tebal_tepi=1.0, jari=g.JARI_KARTU)
        k.teks(x + PAD_PULAU, y + PAD_PULAU, str(indeks), g.UKURAN_KECIL, warna=g.TEKS_ISI, tebal=True)
        k.paragraf(x + PAD_PULAU + lebar_nomor, y + PAD_PULAU, lebar_nama, materi["materi"], g.UKURAN_ISI,
                   warna=g.TEKS_JUDUL, tebal=True)
        k.paragraf(x + PAD_PULAU, y_nilai, dalam, nilai, g.UKURAN_KECIL, warna=g.TEKS_ISI)
        kt.pil(k, x + PAD_PULAU, y_pil, materi["status"], warna["latar"])
        return tinggi
    return blok


def _blok_ujung(kelas: int):
    """Bendera target di ujung jalur: judul tebal, lalu 'Siap materi Kelas N' (tanpa glif)."""
    judul, isi = web.COPY_TARGET_JUDUL, web.COPY_TARGET_ISI % kelas

    def blok(k, x, y, lebar, tinggi_min=0.0):
        dalam = lebar - 2 * PAD_PULAU - LEBAR_MARKA - 4
        h_judul = kt.tinggi_teks(judul, dalam, g.UKURAN_ISI, tebal=True)
        h_isi = kt.tinggi_teks(isi, dalam, g.UKURAN_KECIL)
        tinggi = max(tinggi_min, 2 * PAD_PULAU + max(h_judul + 2 + h_isi, LEBAR_MARKA))
        k.kotak(x, y, lebar, tinggi, isi=g.KARTU, tepi=g.TEPI_KARTU, tebal_tepi=1.0, jari=g.JARI_KARTU)
        kt.cincin_ikon(k, x + PAD_PULAU, y + PAD_PULAU, LEBAR_MARKA, g.AKSEN_SOROT)
        tx = x + PAD_PULAU + LEBAR_MARKA + 4
        k.paragraf(tx, y + PAD_PULAU, dalam, judul, g.UKURAN_ISI, warna=g.TEKS_JUDUL, tebal=True)
        k.paragraf(tx, y + PAD_PULAU + h_judul + 2, dalam, isi, g.UKURAN_KECIL, warna=g.TEKS_ISI)
        return tinggi
    return blok


def lebar_pulau_min() -> float:
    """Lebar pulau terkecil yang masih memuat pil status terpanjang (pengganti flex-wrap web; bukan angka tetap)."""
    pil_terlebar = max(kt.lebar_pil(status) for status in aturan.URUTAN_STATUS)
    return pil_terlebar + 2 * PAD_PULAU


def _per_baris(lebar: float) -> int:
    return max(1, int((lebar + JARAK_PULAU) // (lebar_pulau_min() + JARAK_PULAU)))


def _isi_peta(daftar: list, kelas):
    """Isi kartu peta: keterangan urutan, lalu jalur pulau (dan bendera target bila kelas diketahui).

    Pulau dibungkus ke baris berikut bila tidak muat (seperti flex-wrap web), jadi pil status tidak keluar kartu.
    """
    def blok(k, x, y, lebar, tinggi_min=0.0):
        tinggi_urut = k.paragraf(x, y, lebar, web.COPY_PETA_URUT, g.UKURAN_KECIL, warna=g.TEKS_ISI)
        kolom = [(1.0, _blok_pulau(indeks, materi)) for indeks, materi in enumerate(daftar, start=1)]
        if kelas is not None:
            kolom.append((1.0, _blok_ujung(kelas)))
        if not kolom:
            return tinggi_urut
        tinggi = tinggi_urut + JARAK_ISI
        n = _per_baris(lebar)
        for awal in range(0, len(kolom), n):
            tinggi += baris_kolom(k, x, y + tinggi, lebar, kolom[awal:awal + n], jarak=JARAK_PULAU) + JARAK_PULAU
        return tinggi - JARAK_PULAU
    return blok


def _baris_detail(k, x: float, y: float, lebar: float, materi: dict) -> float:
    """Nama dan label status, lalu batang meter, lalu angka benar dari total (urutan seperti web)."""
    status = materi["status"]
    lebar_label = kt.lebar_pil(status)
    h_nama = k.paragraf(x, y, lebar - lebar_label - 6, materi["materi"], g.UKURAN_ISI,
                        warna=g.TEKS_JUDUL, tebal=True)
    kt.pil(k, x + lebar - lebar_label, y, status, g.STATUS_WARNA[status]["latar"])
    y_meter = y + max(h_nama, kt.tinggi_pil()) + 3
    kt.batang_meter(k, x, y_meter, lebar, TINGGI_METER, materi["benar"], materi["total"],
                    g.STATUS_WARNA[status]["titik"])
    y_angka = y_meter + TINGGI_METER + 3
    k.teks(x + lebar, y_angka, _nilai(materi), g.UKURAN_KECIL, warna=g.TEKS_ISI, rata="kanan")
    return y_angka + g.UKURAN_KECIL * SPASI - y


def _isi_detail(daftar: list):
    def blok(k, x, y, lebar, tinggi_min=0.0):
        total = 0.0
        for materi in daftar:
            total += _baris_detail(k, x, y + total, lebar, materi) + JARAK_BARIS
        return max(total - JARAK_BARIS, 0.0)
    return blok


def _tanda(k, x: float, y: float, status: str) -> None:
    """Tanda status: centang vektor untuk Dikuasai, simbol teks untuk yang lain (bentuk, bukan warna saja)."""
    k.kotak(x, y, LEBAR_MARKA, LEBAR_MARKA, isi=g.STATUS_WARNA[status]["tanda"], jari=LEBAR_MARKA / 2)
    if status == aturan.STATUS_DIKUASAI:
        kt.centang(k, x + 2.5, y + 2.5, LEBAR_MARKA - 5, g.TEKS_PUTIH)
        return
    k.teks(x + LEBAR_MARKA / 2, y + (LEBAR_MARKA - g.UKURAN_KECIL * SPASI) / 2, web.SIMBOL_TEMUAN[status],
           g.UKURAN_KECIL, warna=g.TEKS_PUTIH, tebal=True, rata="tengah")


def _baris_temuan(k, x: float, y: float, lebar: float, materi: dict) -> float:
    _tanda(k, x, y, materi["status"])
    runs = [(f"{materi['materi']} {web.FRASA_TEMUAN[materi['status']]}.", True, g.TEKS_JUDUL, None),
            (" ", False, g.TEKS_ISI, None),
            (web.COPY_TEMUAN_SOAL % (materi["benar"], materi["total"]), False, g.TEKS_ISI, None)]
    tinggi = k.paragraf_campur(x + LEBAR_MARKA + JARAK_MARKA, y, lebar - LEBAR_MARKA - JARAK_MARKA, runs,
                               g.UKURAN_ISI)
    return max(tinggi, LEBAR_MARKA)


def _isi_temuan(daftar: list):
    def blok(k, x, y, lebar, tinggi_min=0.0):
        total = 0.0
        for materi in urut_temuan(daftar):
            total += _baris_temuan(k, x, y + total, lebar, materi) + JARAK_BARIS
        return max(total - JARAK_BARIS, 0.0)
    return blok


def _baris_langkah(k, x: float, y: float, lebar: float, indeks: int, materi: dict) -> float:
    k.kotak(x, y, LEBAR_MARKA, LEBAR_MARKA, isi=g.STATUS_WARNA[materi["status"]]["tanda"], jari=LEBAR_MARKA / 2)
    k.teks(x + LEBAR_MARKA / 2, y + (LEBAR_MARKA - g.UKURAN_KECIL * SPASI) / 2, str(indeks), g.UKURAN_KECIL,
           warna=g.TEKS_PUTIH, tebal=True, rata="tengah")
    tinggi = k.paragraf(x + LEBAR_MARKA + JARAK_MARKA, y, lebar - LEBAR_MARKA - JARAK_MARKA, materi["materi"],
                        g.UKURAN_ISI, warna=g.TEKS_JUDUL, tebal=True)
    return max(tinggi, LEBAR_MARKA)


def _isi_urutan(langkah: list):
    def blok(k, x, y, lebar, tinggi_min=0.0):
        tinggi_p = k.paragraf(x, y, lebar, COPY_URUTAN, g.UKURAN_KECIL, warna=g.TEKS_ISI)
        total = tinggi_p + JARAK_ISI
        for indeks, materi in enumerate(langkah, start=1):
            total += _baris_langkah(k, x, y + total, lebar, indeks, materi) + 4.0
        return total - 4.0
    return blok


def blok_peta(daftar: list, kelas):
    return kt.blok_kartu(web.COPY_PETA_JUDUL, _isi_peta(daftar, kelas))


def blok_detail(daftar: list):
    return kt.blok_kartu(web.COPY_DETAIL_JUDUL, _isi_detail(daftar))


def blok_temuan(daftar: list):
    return kt.blok_kartu(web.COPY_TEMUAN_JUDUL, _isi_temuan(daftar))


def blok_urutan(daftar: list):
    """Tiga materi teratas yang belum Dikuasai; kosong (tanpa kartu) bila semuanya sudah Dikuasai."""
    langkah = [materi for materi in daftar if materi["status"] != aturan.STATUS_DIKUASAI][:snap.MAKS_DILATIH]
    if not langkah:
        return blok_kosong
    return kt.blok_kartu(web.COPY_URUTAN_JUDUL, _isi_urutan(langkah))

"""Renderer halaman Laporan: dua kartu baca-saja "Pemasukan per bulan" dan "Honor guru per bulan", berdampingan.

Kartu pantauan (`pantauan_pages`) dirender di bawah keduanya.

Tabel memakai pola `admin-tabel-kartu` (setiap sel punya `data-l` untuk tampilan kartu di HP). Galat baca tampil
sebagai kartu galat (`admin_pola.galat_kartu`); pemasukan nol enam bulan tampil sebagai keadaan kosong. Pemasukan
punya grafik batang HTML/CSS (tinggi dari bulan terbesar, angka sama dengan tabel). Tanpa JavaScript dan tanpa warna hex.
"""
from __future__ import annotations

import html
from typing import Tuple

import admin_laporan_baca as baca
import admin_pola
import design_tokens as T
from pesanan_transfer_pages import rupiah

RUTE = "/admin/laporan"
SECTION = "laporan"
JUDUL = "Laporan"
SUBJUDUL = ("Rekap lintas fitur; uang memakai enam bulan terakhir (WIB). Fitur yang butuh rekap menambah satu kartu "
            "di sini, bukan dasbor sendiri.")
JUDUL_PEMASUKAN = "Pemasukan per bulan"
JUDUL_HONOR = "Honor guru per bulan"
JUDUL_GALAT_PEMASUKAN = "Laporan tidak bisa dimuat"
JUDUL_GALAT_HONOR = "Honor tidak bisa dimuat"
JUDUL_KOSONG_PEMASUKAN = "Belum ada pemasukan"
KALIMAT_KOSONG_PEMASUKAN = "Rekap muncul setelah pembayaran pertama disetujui di Kotak masuk."
JALUR_KOTAK_MASUK = "/admin/pesanan"
CATATAN_PEMASUKAN = "Hanya pembayaran yang sudah disetujui."
KALIMAT_HONOR_MATI = "Modul honor sedang mati. Nyalakan dulu di Sakelar fitur untuk melihat rekap honor."
JALUR_SAKELAR = "/admin/sakelar"
NAMA_GRAFIK = "Grafik pemasukan per bulan"
TINGGI_BATANG_MIN_PERSEN = 2.0  # bulan ber-nilai kecil tetap kelihatan sebagai batang
TINGGI_RUANG_GRAFIK = "10rem"  # 160 px seperti mockup; batang dihitung terhadap ruang ini
GAYA_HALAMAN = "display:grid;gap:%s;grid-template-columns:repeat(auto-fit,minmax(min(100%%,22rem),1fr))" % T.SP_5


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _kolom(dengan_jumlah: bool) -> Tuple[str, str]:
    """Dua kolom angka: pemasukan (Pemasukan, Transaksi) atau honor (Honor, Guru), seperti mockup."""
    return ("Pemasukan", "Transaksi") if dengan_jumlah else ("Honor", "Guru")


def _label_tabel(baris: baca.BarisBulan) -> str:
    """Nama bulan lengkap; bulan berjalan diberi tanda "(berjalan)" seperti mockup."""
    nama = baris.nama_penuh or baris.label
    return nama + " (berjalan)" if baris.berjalan else nama


def _label_pendek(baris: baca.BarisBulan) -> str:
    """Sumbu grafik: tiga huruf pertama nama bulan, mis. "Des 2026" -> "Des"."""
    return baris.label[:3]


def _baris(baris: baca.BarisBulan, dengan_jumlah: bool) -> str:
    kolom_nilai, kolom_kedua = _kolom(dengan_jumlah)
    kedua = baris.jumlah if dengan_jumlah else baris.guru
    return ('<tr><td data-l="Bulan">%s</td><td data-angka data-l="%s">%s</td>'
            '<td data-angka data-l="%s">%d</td></tr>'
            % (_e(_label_tabel(baris)), kolom_nilai, _e(rupiah(baris.total)), kolom_kedua, kedua or 0))


def tinggi_batang_persen(total: int, maks: int) -> float:
    """Tinggi batang dalam persen dari bulan terbesar: nol tetap nol, nilai kecil dinaikkan ke batas minimum."""
    if total <= 0 or maks <= 0:
        return 0.0
    return max(TINGGI_BATANG_MIN_PERSEN, round(100.0 * total / maks, 1))


def _batang(baris: baca.BarisBulan, maks: int) -> str:
    tinggi = "%.1f" % tinggi_batang_persen(baris.total, maks)
    return (
        '<div class="admin-grafik-kolom">'
        '<div class="admin-grafik-ruang" style="height:%s">'
        '<span class="admin-grafik-batang" role="img" aria-label="%s: %s" style="height:%s%%"></span>'
        '</div><span class="admin-grafik-label" aria-hidden="true">%s</span></div>'
        % (TINGGI_RUANG_GRAFIK, _e(baris.label), _e(rupiah(baris.total)), tinggi, _e(_label_pendek(baris))))


def _grafik(kartu: baca.Kartu) -> str:
    """Batang pemasukan dari baris yang sama dengan tabel; tinggi dihitung dari bulan terbesar."""
    maks = max((baris.total for baris in kartu.baris), default=0)
    isi = "".join(_batang(baris, maks) for baris in kartu.baris)
    return '<div class="admin-grafik" role="group" aria-label="%s">%s</div>' % (_e(NAMA_GRAFIK), isi)


def _tabel(judul: str, kartu: baca.Kartu, dengan_jumlah: bool) -> str:
    kolom_nilai, kolom_kedua = _kolom(dengan_jumlah)
    kepala = ['<th scope="col">Bulan</th>',
              '<th scope="col" data-angka>%s</th>' % kolom_nilai,
              '<th scope="col" data-angka>%s</th>' % kolom_kedua]
    isi = "".join(_baris(baris, dengan_jumlah) for baris in kartu.baris)
    grafik = _grafik(kartu) if dengan_jumlah else ""
    catatan = '<p class="admin-meta">%s</p>' % _e(CATATAN_PEMASUKAN) if dengan_jumlah else ""
    return (
        '<section class="admin-kartu admin-kartu-tabel" aria-label="%s">'
        '<div class="admin-kartu-kepala"><h2>%s</h2></div>%s'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
        '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
        '%s</section>' % (_e(judul), _e(judul), grafik, _e(judul), "".join(kepala), isi, catatan))


def _kosong_pemasukan() -> str:
    aksi = admin_pola.tombol_baris("Buka Kotak masuk", JALUR_KOTAK_MASUK)
    return admin_pola.kosong(JUDUL_KOSONG_PEMASUKAN, KALIMAT_KOSONG_PEMASUKAN, aksi)


def _semua_nol(kartu: baca.Kartu) -> bool:
    return not any(baris.total for baris in kartu.baris)


def _judul_galat(dengan_jumlah: bool) -> str:
    return JUDUL_GALAT_PEMASUKAN if dengan_jumlah else JUDUL_GALAT_HONOR


def _kartu(judul: str, kartu: baca.Kartu, dengan_jumlah: bool) -> str:
    if kartu.galat:
        return admin_pola.galat_kartu(_judul_galat(dengan_jumlah), kartu.galat, RUTE)
    if kartu.nonaktif:
        return admin_pola.kosong(judul, KALIMAT_HONOR_MATI, admin_pola.tombol_baris("Sakelar fitur", JALUR_SAKELAR))
    if dengan_jumlah and _semua_nol(kartu):
        return _kosong_pemasukan()
    return _tabel(judul, kartu, dengan_jumlah)


def halaman(pemasukan: baca.Kartu, honor: baca.Kartu, tambahan: str = "") -> str:
    """Isi <main> Laporan: dua kartu uang berdampingan (grid), lalu `tambahan` (kartu lain) di bawahnya."""
    return ('<div class="admin-laporan" style="%s">%s%s</div>%s'
            % (GAYA_HALAMAN, _kartu(JUDUL_PEMASUKAN, pemasukan, True), _kartu(JUDUL_HONOR, honor, False), tambahan))

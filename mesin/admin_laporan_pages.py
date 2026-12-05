"""Renderer halaman Laporan: dua kartu baca-saja "Pemasukan per bulan" dan "Honor guru per bulan".

Tabel memakai pola `admin-tabel-kartu` (setiap sel punya `data-l` untuk tampilan kartu di HP). Galat baca atau modul
honor yang mati tampil sebagai pesan di kartu (`admin_pola`), bukan tabel kosong. Pemasukan juga punya grafik
batang HTML/CSS (tinggi dari bulan terbesar, angka sama dengan tabel). Tanpa JavaScript dan tanpa warna hex.
"""
from __future__ import annotations

import html

import admin_laporan_baca as baca
import admin_pola
from pesanan_transfer_pages import rupiah

RUTE = "/admin/laporan"
SECTION = "laporan"
JUDUL = "Laporan"
SUBJUDUL = "Rekap lintas fitur. Fitur yang butuh rekap menambah satu kartu di sini, bukan dasbor sendiri."
JUDUL_PEMASUKAN = "Pemasukan per bulan"
JUDUL_HONOR = "Honor guru per bulan"
KETERANGAN_BULAN = "6 bulan terakhir · WIB"
KALIMAT_HONOR_MATI = "Modul honor sedang mati. Nyalakan dulu di Sakelar fitur untuk melihat rekap honor."
JALUR_SAKELAR = "/admin/sakelar"
NAMA_GRAFIK = "Grafik pemasukan per bulan"
TINGGI_BATANG_MIN_PERSEN = 2.0  # bulan ber-nilai kecil tetap kelihatan sebagai batang


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _baris(baris: baca.BarisBulan, dengan_jumlah: bool) -> str:
    sel = ['<td data-l="Bulan">%s</td>' % _e(baris.label),
           '<td data-angka data-l="%s">%s</td>' % (_e(_kolom_nilai(dengan_jumlah)), _e(rupiah(baris.total)))]
    if dengan_jumlah:
        sel.append('<td data-angka data-l="Pembayaran">%d</td>' % baris.jumlah)
    return "<tr>%s</tr>" % "".join(sel)


def _kolom_nilai(dengan_jumlah: bool) -> str:
    return "Pemasukan" if dengan_jumlah else "Honor"


def tinggi_batang_persen(total: int, maks: int) -> float:
    """Tinggi batang dalam persen dari bulan terbesar: nol tetap nol, nilai kecil dinaikkan ke batas minimum."""
    if total <= 0 or maks <= 0:
        return 0.0
    return max(TINGGI_BATANG_MIN_PERSEN, round(100.0 * total / maks, 1))


def _batang(baris: baca.BarisBulan, maks: int) -> str:
    tinggi = "%.1f" % tinggi_batang_persen(baris.total, maks)
    return (
        '<div class="admin-grafik-kolom">'
        '<div class="admin-grafik-ruang">'
        '<span class="admin-grafik-batang" role="img" aria-label="%s: %s" style="height:%s%%"></span>'
        '</div><span class="admin-grafik-label" aria-hidden="true">%s</span></div>'
        % (_e(baris.label), _e(rupiah(baris.total)), tinggi, _e(baris.label)))


def _grafik(kartu: baca.Kartu) -> str:
    """Batang pemasukan dari baris yang sama dengan tabel; tinggi dihitung dari bulan terbesar."""
    maks = max((baris.total for baris in kartu.baris), default=0)
    isi = "".join(_batang(baris, maks) for baris in kartu.baris)
    return '<div class="admin-grafik" role="group" aria-label="%s">%s</div>' % (_e(NAMA_GRAFIK), isi)


def _tabel(judul: str, kartu: baca.Kartu, dengan_jumlah: bool) -> str:
    kepala = ['<th scope="col">Bulan</th>',
              '<th scope="col" data-angka>%s</th>' % _kolom_nilai(dengan_jumlah)]
    if dengan_jumlah:
        kepala.append('<th scope="col" data-angka>Pembayaran</th>')
    isi = "".join(_baris(baris, dengan_jumlah) for baris in kartu.baris)
    grafik = _grafik(kartu) if dengan_jumlah else ""
    return (
        '<section class="admin-kartu admin-kartu-tabel" aria-label="%s">'
        '<div class="admin-kartu-kepala"><h2>%s</h2><span class="admin-meta">%s</span></div>'
        '%s'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
        '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
        '</section>' % (_e(judul), _e(judul), _e(KETERANGAN_BULAN), grafik, _e(judul), "".join(kepala), isi))


def _kartu(judul: str, kartu: baca.Kartu, dengan_jumlah: bool) -> str:
    if kartu.galat:
        return admin_pola.galat(judul, kartu.galat)
    if kartu.nonaktif:
        aksi = '<a class="admin-tombol admin-tombol-sekunder" href="%s">Sakelar fitur</a>' % _e(JALUR_SAKELAR)
        return admin_pola.kosong(judul, KALIMAT_HONOR_MATI, aksi)
    return _tabel(judul, kartu, dengan_jumlah)


def halaman(pemasukan: baca.Kartu, honor: baca.Kartu) -> str:
    """Isi <main> Laporan: kartu pemasukan di atas, kartu honor di bawahnya; tanpa tombol tulis."""
    return ('<div class="admin-laporan">%s%s</div>'
            % (_kartu(JUDUL_PEMASUKAN, pemasukan, True), _kartu(JUDUL_HONOR, honor, False)))

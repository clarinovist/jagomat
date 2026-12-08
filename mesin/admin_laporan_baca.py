"""Pembaca kartu Laporan: "Pemasukan per bulan" dan "Honor guru per bulan" untuk enam bulan WIB terakhir.

Baca-saja. Tiap kartu dibaca terpisah: galat baca, atau data pembayaran yang belum utuh, menjadi pesan di kartu itu
(`Kartu.galat`), bukan angka nol dan bukan kegagalan halaman. Honor hanya total dan banyak guru per bulan, tanpa nama.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import logging
from typing import Optional, Tuple

import admin_labels as L
import admin_pemasukan as pemasukan
import admin_transfer_menunggu as menunggu
import guru_honor_dasar as hd
import guru_honor_hitung as hitung
import jadwal_store as js
import kelas_store as ks

JUMLAH_BULAN = 6
BATAS_PEMASUKAN = pemasukan.BATAS_PEMASUKAN
PESAN_GALAT = "Data pembayaran sedang tidak terbaca. Coba muat ulang sebentar lagi."
PESAN_GALAT_HONOR = "Data honor sedang tidak terbaca. Coba muat ulang sebentar lagi."
_GALAT_BACA = menunggu.GALAT_BACA + (ValueError,)
_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class BarisBulan:
    """Satu bulan di kartu. `jumlah` = banyak pembayaran (pemasukan); `guru` = banyak guru yang dibayar (honor).

    `nama_penuh` dan `berjalan` hanya untuk kolom Bulan di tabel (bulan berjalan diberi tanda)."""

    label: str
    total: int
    jumlah: Optional[int] = None
    guru: Optional[int] = None
    nama_penuh: str = ""
    berjalan: bool = False


@dataclass(frozen=True)
class Kartu:
    """Isi satu kartu. `galat` terisi bila sumber tidak terbaca utuh; `nonaktif` bila modul honor dimatikan."""

    baris: Tuple[BarisBulan, ...] = ()
    galat: str = ""
    nonaktif: bool = False


def label_bulan(tahun: int, bulan: int) -> str:
    """Label singkat bulan, mis. "Des 2026"; sumbu grafik memakai tiga huruf pertamanya."""
    return "%s %d" % (L.BULAN[bulan - 1], tahun)


def nama_bulan_penuh(tahun: int, bulan: int) -> str:
    """Nama bulan lengkap untuk kolom tabel, mis. "Desember 2026"."""
    return "%s %d" % (L.BULAN_PENUH[bulan - 1], tahun)


def _baris(tahun: int, bulan: int, kini: Tuple[int, int], total: int, *, jumlah=None, guru=None) -> BarisBulan:
    return BarisBulan(label_bulan(tahun, bulan), total, jumlah, guru,
                      nama_penuh=nama_bulan_penuh(tahun, bulan), berjalan=(tahun, bulan) == kini)


def kartu_pemasukan(path_admin, sekarang: float) -> Kartu:
    """Total pembayaran lunas semua jenis per bulan WIB; galat baca atau data terpotong menjadi pesan."""
    try:
        hasil = pemasukan.baca_lunas(path_admin, sekarang, batas=BATAS_PEMASUKAN)
    except _GALAT_BACA as galat:
        _log.warning("Pemasukan Laporan tidak terbaca: %s", type(galat).__name__)
        return Kartu(galat=PESAN_GALAT)
    if hasil is None or hasil.terpotong:
        return Kartu(galat=PESAN_GALAT)
    kini = pemasukan.bulan_mundur(sekarang, 1)[0]
    per_bulan = pemasukan.hitung_per_bulan(hasil.pasangan, sekarang, JUMLAH_BULAN)
    return Kartu(baris=tuple(_baris(b.tahun, b.bulan, kini, b.total, jumlah=b.jumlah) for b in per_bulan))


@contextmanager
def _buka_jadwal_kelas(path_admin):
    """Dua koneksi yang dibutuhkan `hitung_semua`: jadwal dan kelas (sama seperti rekap honor di admin)."""
    with js.buka(path_admin) as kon_jadwal, ks.buka(path_admin) as kon_kelas:
        yield kon_jadwal, kon_kelas


def _periode(tahun: int, bulan: int) -> str:
    return "%04d-%02d" % (tahun, bulan)


def _ringkas_honor(per_guru: dict) -> Tuple[int, int]:
    """Total honor semua guru dan banyak guru yang dibayar (total > 0) pada satu periode; nama tidak dibawa keluar."""
    totals = [int(ringkasan["total_rupiah"]) for ringkasan in per_guru.values()]
    return sum(totals), sum(1 for total in totals if total > 0)


def _honor_per_bulan(path_admin, sekarang: float) -> Tuple[BarisBulan, ...]:
    bulan_terpilih = pemasukan.bulan_mundur(sekarang, JUMLAH_BULAN)
    kini = bulan_terpilih[0]
    baris = []
    with _buka_jadwal_kelas(path_admin) as (kon_jadwal, kon_kelas):
        for tahun, bulan in bulan_terpilih:
            per_guru = hitung.hitung_semua(kon_jadwal, kon_kelas, _periode(tahun, bulan))
            total, guru = _ringkas_honor(per_guru)
            baris.append(_baris(tahun, bulan, kini, total, guru=guru))
    return tuple(baris)


def kartu_honor(path_admin, sekarang: float) -> Kartu:
    """Total honor guru dan banyak guru per bulan WIB; modul honor mati tidak membaca sumber sama sekali."""
    try:
        if not hd.aktif():
            return Kartu(nonaktif=True)
        return Kartu(baris=_honor_per_bulan(path_admin, sekarang))
    except _GALAT_BACA as galat:
        _log.warning("Honor Laporan tidak terbaca: %s", type(galat).__name__)
        return Kartu(galat=PESAN_GALAT_HONOR)

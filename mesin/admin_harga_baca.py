"""Model baca halaman Harga & rekening admin: nilai aktif, sumber, riwayat, harga Latihan Harian, status skema.

Tanpa HTML dan tanpa tulis. Dipakai `admin_harga_http` (GET) dan tes. Harga Latihan Harian dibaca dari harga yang
berlaku (Pengaturan les `harga_harian_*`, bawaan katalog harian), bukan tabel harga_*; isian form ubahnya ikut
dibaca supaya halaman Harga bisa memakai form POST Pengaturan les yang sama.
Skema harga_* yang rusak melempar ValueError dari `schema_harga.validasi`; pemanggil yang memetakannya ke galat layanan.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Tuple

import admin_store
import harga
import harga_aturan as a
import harian_langganan_dasar as harian
import pengaturan_les
import schema_harga

LABEL_PRODUK = {"private": "Private", "mini": "Mini Class", "peta": "Peta Kemampuan"}
AWALAN_HARIAN = "Latihan Harian · "


@dataclass(frozen=True)
class BarisProduk:
    kode: str
    label: str
    rupiah: int
    bisa_diubah: bool
    diubah: str = ""  # waktu UTC perubahan terakhir oleh admin; "" = nilai awal
    setelah_deposit: Optional[int] = None  # info: tagihan setelah potongan deposit Peta (hanya Private/Mini)


@dataclass(frozen=True)
class BarisHarian:
    kode: str
    label: str
    rupiah: int
    diubah: str = ""  # waktu UTC penyimpanan terakhir harga ini; "" = masih nilai awal
    medan: str = ""   # nama field form Pengaturan les yang menyimpan harga ini


@dataclass(frozen=True)
class IsianHarian:
    """Isian form harga Latihan Harian: semua kunci Pengaturan les sebagai teks + revisi untuk tinjauan.

    Semua kunci dikirim ulang apa adanya (hanya dua kunci harga yang boleh diubah di sini), karena handler
    Pengaturan les menuntut isian yang persis sama dengan `pengaturan_les.DEFINISI`.
    """
    nilai: Mapping[str, str]
    revisi: int


@dataclass(frozen=True)
class Tampilan:
    terpasang: bool
    produk: Tuple[BarisProduk, ...]
    harian: Tuple[BarisHarian, ...]
    riwayat: Tuple[harga.RiwayatHarga, ...]
    isian_harian: Optional[IsianHarian] = None


def muat(path) -> Tampilan:
    """Baca halaman dari DB admin (read-only, tanpa membuat file atau migrasi)."""
    with admin_store.buka_baca(path) as kon:
        return baca(kon)


def baca(kon) -> Tampilan:
    terpasang = schema_harga.validasi(kon)
    aktif = harga.harga_semua(kon)
    diubah = _waktu_ubah(kon) if terpasang else {}
    harian_baris, isian = _bagian_harian()
    return Tampilan(
        terpasang=terpasang,
        produk=tuple(_baris_produk(kode, aktif[kode], diubah.get(kode, "")) for kode in a.KODE_PRODUK),
        harian=harian_baris,
        riwayat=harga.riwayat(kon, harga.BATAS_RIWAYAT_BAWAAN) if terpasang else (),
        isian_harian=isian,
    )


def _waktu_ubah(kon) -> Mapping[str, str]:
    return {kode: waktu for kode, waktu in kon.execute("SELECT kode, diubah FROM harga_produk")}


def _baris_produk(kode: str, rupiah: int, diubah: str) -> BarisProduk:
    bisa_diubah = kode in a.ALLOW_UBAH
    return BarisProduk(
        kode=kode, label=LABEL_PRODUK[kode], rupiah=rupiah, bisa_diubah=bisa_diubah, diubah=diubah,
        setelah_deposit=rupiah - a.RUPIAH_DEPOSIT if bisa_diubah else None,
    )


def _revisi_harian() -> int:
    try:
        return pengaturan_les.revisi()
    except RuntimeError as galat:
        raise OSError("revisi pengaturan les tidak terbaca") from galat


def _waktu_harian() -> Mapping[str, str]:
    """Waktu ubah harga harian; galat baca tidak menghentikan halaman (kolom "Berlaku sejak" jadi "—")."""
    try:
        return pengaturan_les.waktu_harga_harian()
    except OSError:
        return {}


def _bagian_harian() -> Tuple[Tuple[BarisHarian, ...], IsianHarian]:
    nilai = pengaturan_les.semua()
    isian = IsianHarian(
        nilai={kunci: pengaturan_les.ke_teks(nilai[kunci]) for kunci in pengaturan_les.DEFINISI},
        revisi=_revisi_harian(),
    )
    waktu = _waktu_harian()
    baris = tuple(
        BarisHarian(kode, AWALAN_HARIAN + harian.PAKET[kode].nama, int(isian.nilai[kunci]),
                    waktu.get(kunci, ""), kunci)
        for kode, kunci in pengaturan_les.KUNCI_HARGA_HARIAN.items()
    )
    return baris, isian


def _baris_harian() -> Tuple[BarisHarian, ...]:
    """Baris harga Latihan Harian yang berlaku sekarang (dipakai halaman Harga dan tes)."""
    return _bagian_harian()[0]

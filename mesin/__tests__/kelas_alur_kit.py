"""Bantuan uji alur pembelian kelas (Pilih, Ringkasan, Terdaftar, penanda langkah): data sintetis saja.

Guru fiktif di berkas sandi sementara, kelompok Mini dan penempatan di DB admin sintetis, dan kartu katalog untuk uji
render murni tanpa DB. Fixture `kidup` dan `server` datang dari `kelas_http_kit`.
"""
from __future__ import annotations

import admin_store
import auth
import jadwal_store as js
import kelas_putusan
import kelas_store
import paket_belajar_katalog as katalog
import schema_jadwal
from kelas_http_kit import ADMIN, AWAL, bukti_terakhir

SANDI_GURU = "sandi-guru-alur-sintetis-123"
TANGGAL = "2026-11-24"  # 09.00 WIB; sama dengan uji beranda anak (masih dalam masa akses dari AWAL)
JAM = "09:00"


def siapkan_jadwal() -> None:
    schema_jadwal.migrasikan(admin_store.BAWAAN)


def buat_guru(pengguna: str) -> str:
    auth.tambah_akun(pengguna, SANDI_GURU, "guru")
    return auth.cari_akun(pengguna)["id_akun"]


def buat_kelompok(guru_id: str, nama: str = "Mini A", lokasi: str = "Ruang Melati") -> str:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return js.buat_kelompok(kon, ADMIN, nama=nama, lokasi=lokasi, guru_id=guru_id, kuota=5,
                                tanggal=TANGGAL, jam=JAM, sekarang=AWAL)


def tempatkan_mini(order_id: str, kelompok_id: str) -> None:
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        js.tempatkan(kon, ADMIN, order_id, kelompok_id=kelompok_id, sekarang=AWAL)


def lunaskan(order_id: str) -> None:
    with kelas_store.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelas_putusan.setujui(kon, order_id, ADMIN, AWAL, bukti_dilihat=bukti_terakhir(order_id))


def kartu(kode: str, *, potongan: int = 0, ada_tagihan: bool = False) -> katalog.KartuPaket:
    """KartuPaket katalog untuk uji render: harga normal dari katalog, potongan dan tagihan terbuka sesuai argumen."""
    rincian = katalog.hitung_rincian(kode, potongan_deposit=potongan)
    return katalog.KartuPaket(katalog.paket_dengan_harga(kode, rincian.harga_dasar), rincian, ada_tagihan)

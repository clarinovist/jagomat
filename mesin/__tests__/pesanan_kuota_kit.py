"""Pembantu tes kuota antrean pesanan dari Aturan les (data sintetis; DB belajar BAWAAN per test)."""
from __future__ import annotations

import admin_store
import database
import pengaturan_les as pl
import pesanan
import pesanan_kit

AKTOR_UJI = "admin_uji"
WAKTU_SIMPAN = "2026-12-08T00:00:00"


def atur_kuota_admin(n: int) -> None:
    """Simpan kuota antrean dari Aturan les ke DB belajar sintetis, lalu pastikan pembacaannya berlaku."""
    with database.buka() as kon:
        pl.simpan(kon, {"kuota_antrean_peta": str(n)}, AKTOR_UJI, WAKTU_SIMPAN)
    assert pl.semua()["kuota_antrean_peta"] == n


def tambah_order_aktif_lain(kon, sekarang: str, siswa: int = 1001):
    """Satu order belum bayar milik akun lain, dibuka pada `sekarang` supaya jendelanya masih terbuka."""
    return pesanan_kit.buat(kon, 1, akun=pesanan_kit.AKUN_B, siswa=siswa, sekarang=sekarang)


def kuota_admin_penuh(sekarang: str) -> None:
    """Kuota admin 1 dan satu order aktif lain yang dibuka pada `sekarang`: slot antrean penuh."""
    atur_kuota_admin(1)
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        tambah_order_aktif_lain(kon, sekarang)

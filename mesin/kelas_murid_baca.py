"""Pembaca gagal-diam untuk halaman Paket Belajar murid (`kelas_murid_http`): pilihan kelompok Mini, label cocok Peta,
dan info paket lanjutan. Dipisah supaya `kelas_murid_http` tetap di bawah 800 baris; perilaku tidak berubah.

Semua fungsi hanya membaca, memakai id akun/anak dari sesi pemanggil, dan menelan galat baca menjadi nilai kosong
(halaman tidak pernah rusak karena bagian tambahan).
"""
from __future__ import annotations

import sqlite3
from typing import Optional

import admin_store
import admin_store_core
import bukti_berkas
import jadwal_pilih
import jadwal_anak_baca
import jadwal_store
import kelas_alur_baca as alur_baca
import kelas_dasar as dasar
import kelas_masa as km
import kelas_store as store
import pembayaran_identitas
import pesanan_alur as alur
import pesanan_dasar as d

# Sama dengan `kelas_murid_http._GALAT_LAYANAN`.
_GALAT_LAYANAN = (d.PesananError, sqlite3.Error, OSError, bukti_berkas.BuktiBerkasError, ValueError,
                  admin_store_core.StoreBelumSiap)


def _buka():
    return store.buka(admin_store.BAWAAN, tulis_data=False)


def _pilihan_jadwal(akun_id: str, siswa_id: int, kini: str):
    """Kelompok yang boleh dipilih orang tua, atau () (gagal-diam seperti kartu jadwal: tidak pernah merusak halaman)."""
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            return jadwal_pilih.pilihan_untuk(kon, akun_id, siswa_id, kini)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, d.PesananError):
        return ()


def _menunggu_kelompok(akun_id: str, siswa_id: int, kini: str) -> bool:
    """True bila ada order Mini lunas milik (akun, anak) yang belum ditempatkan; gagal-diam = False (tanpa kartu kabar)."""
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            return jadwal_pilih.order_mini_belum_ditempatkan(kon, akun_id, siswa_id, kini) is not None
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, d.PesananError):
        return False


def _cocok_peta(siswa_id: int, pilihan, kini: str) -> frozenset:
    """Id kelompok berlabel "Cocok dengan Peta Kemampuan" (P1 30 Nov 2026); gagal-diam = tanpa label."""
    if not pilihan:
        return frozenset()
    import kelompok_cocok
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            return kelompok_cocok.kelompok_cocok(kon, siswa_id, [p.kelompok_id for p in pilihan], kini)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError):
        return frozenset()


_GALAT_BACA_LANJUTAN = _GALAT_LAYANAN + (admin_store.StoreBelumSiap,)


def _lanjutan(principal, siswa_id: int, kode: str, kecuali_order: Optional[str] = None) -> Optional[str]:
    """Paket lanjutan: nama guru paket yang sedang aktif ("" bila belum berpenempatan); None = paket pertama.

    `kecuali_order` = order yang sedang ditampilkan; aksesnya sendiri tidak menjadikannya paket lanjutan.

    Baca-saja dan gagal-diam: galat baca = None (halaman bayar tetap tampil sebagai paket biasa). Slot jadwal TIDAK
    ditahan untuk perpanjangan (penempatan melekat per order), jadi yang ditampilkan hanya guru sebagai info.
    """
    kini = dasar.ke_baku(alur.waktu_sekarang())
    try:
        with _buka() as kon:
            if not km.pernah_aktif(kon, principal.id_akun, siswa_id, kode, kecuali_order):
                return None
            order = alur_baca.order_lunas(kon, principal.id_akun, siswa_id, kode, kini)
    except _GALAT_BACA_LANJUTAN:
        return None
    return "" if order is None else _nama_guru_order(order["id"])


def _berpenempatan(order_id: str) -> bool:
    """Order sudah punya jadwal/kelompok (jadwal dipilih). Baca-saja, gagal-diam: galat baca = False (layar Lunas biasa)."""
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon_jadwal:
            return jadwal_anak_baca.penempatan_order(kon_jadwal, order_id) is not None
    except _GALAT_BACA_LANJUTAN:
        return False


def _nama_guru_order(order_id: str) -> str:
    """Nama guru penempatan order; jadwal belum terpasang/galat baca = "" (paket tetap ditandai lanjutan)."""
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon_jadwal:
            guru_id = alur_baca.guru_penempatan(kon_jadwal, order_id)
        return alur_baca.nama_guru(guru_id) or ""
    except _GALAT_BACA_LANJUTAN:
        return ""


def _nama_guru_kelompok(pilihan) -> dict:
    """{kelompok_id: nama guru} untuk kelompok yang punya guru; galat baca = {} (halaman tetap tampil)."""
    try:
        nama = {}
        for p in pilihan:
            teks = alur_baca.nama_guru(p.guru_id) if p.guru_id is not None else None
            if teks:
                nama[p.kelompok_id] = teks
        return nama
    except _GALAT_LAYANAN:
        return {}


def _nama_anak_aman(siswa_id: int) -> str:
    """Nama anak untuk kalimat kartu; galat baca = "" (kalimat memakai "anak")."""
    try:
        return pembayaran_identitas.baca(siswa_id).nama
    except _GALAT_LAYANAN:
        return ""


def _materi_awal_aman(siswa_id: int) -> Optional[str]:
    """Materi pertama urutan belajar di Peta Kemampuan anak; tanpa Peta atau galat = None (kalimat fokus tidak tampil)."""
    import kelompok_cocok
    try:
        return kelompok_cocok.peta_pertama([siswa_id]).get(siswa_id)
    except _GALAT_LAYANAN:
        return None

"""Rute admin ruang kelas Private per guru (`POST /admin/kelas/ruang-guru`): ubah satu tautan Zoom/Meet per guru.

Keputusan Pemilik O2 (29 Nov 2026). Sejak P12 daftar ruang kelas tinggal di detail tiap guru
(`/admin?section=guru&id=...`); alias GET lamanya dihapus 2 Des 2026 (P2-F, jadi 404 seperti rute tak dikenal).
Rute POST tetap menerima form yang sama (CSRF + tinjauan bertanda tangan, tanpa sandi ulang; tautan bukan aksi uang). `guru_id` hanya dari
tinjauan (`target_id`), harus guru aktif; isian form hanya `tautan` (kosong = dikosongkan). Galat dipetakan
ke pesan tetap tanpa gema isian.
"""
from __future__ import annotations

import sqlite3

import admin_guru_akun_pages as guru_ui
import admin_http as h
import admin_pesanan_aksi as aksi
import jadwal_admin_http as jah
import jadwal_private_dasar as dsr
import pesanan_alur as alur
import ruang_guru

RUTE = "/admin/kelas/ruang-guru"
AKSI_UBAH = "ruang_guru_ubah"
SECTION = "kelas_belajar"
JUDUL = "Ruang kelas Private per guru"
SUBJUDUL = "Satu tautan Zoom atau Google Meet per guru, dipakai semua murid Private guru itu."
COPY_ISIAN = "Tautan tidak sah: pakai tautan https Zoom atau Google Meet (maks. 200 karakter). Tidak ada yang diubah."
COPY_KONFLIK = "Guru tidak aktif atau sudah berubah. Muat ulang halaman. Tidak ada yang diubah."
COPY_LAYANAN = "Penyimpanan ruang kelas belum siap. Coba lagi beberapa saat; tidak ada yang diubah."
_GALAT_LAYANAN = (dsr.GalatJadwalPrivate, sqlite3.Error, OSError)


def _simpan(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_UBAH)
    aksi.wajib_field(data, frozenset({"tautan"}))
    guru_id = tinjauan["data"].get("target_id")
    if guru_id not in jah.guru_map():
        raise LookupError("guru tidak aktif")
    try:
        ruang_guru.simpan(guru_id, data["tautan"], oleh=principal.id_akun, kini=alur.waktu_sekarang())
    except _GALAT_LAYANAN as galat:
        raise OSError("ruang guru tidak bisa ditulis") from galat
    h._redirect(penangan, guru_ui.alamat_guru(guru_id) + "&pesan=ruang")


def tangani_post(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _simpan(penangan, principal), copy_konflik=COPY_KONFLIK,
                       copy_isian=COPY_ISIAN, copy_layanan=COPY_LAYANAN)
    return True

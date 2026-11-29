"""Rute admin ruang kelas Private per guru (/admin/kelas/ruang-guru): lihat dan ubah satu tautan Zoom/Meet per guru.

Keputusan Pemilik O2 (29 Nov 2026). Non-admin = 404 identik. Aksi memakai CSRF + tinjauan bertanda tangan tanpa sandi
ulang (pola `jadwal_admin_http`; tautan kelas bukan aksi uang). `guru_id` hanya dari tinjauan (`target_id`), harus guru aktif; isian
form hanya `tautan` (kosong = dikosongkan). Galat dipetakan ke pesan tetap tanpa gema isian.
"""
from __future__ import annotations

import html
import sqlite3
from typing import Mapping, Optional

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_verifikasi_pages as vp
import jadwal_admin_http as jah
import jadwal_private_dasar as dsr
import pesanan_alur as alur
import ruang_guru

RUTE = "/admin/kelas/ruang-guru"
AKSI_UBAH = "ruang_guru_ubah"
SECTION = "kelas_belajar"
JUDUL = "Ruang kelas Private per guru"
SUBJUDUL = "Satu tautan Zoom atau Google Meet per guru, dipakai semua murid Private guru itu."
COPY_PETUNJUK = ("Anak menekan Masuk kelas di beranda 10 menit sebelum les sampai les selesai; server lalu membuka tautan "
                 "ini. Tautan tidak pernah tampil di halaman anak. Kosongkan isian untuk menghapus tautan.")
COPY_KOSONG = "Belum ada akun guru aktif."
COPY_BELUM = "Belum diisi"
COPY_ISIAN = "Tautan tidak sah: pakai tautan https Zoom atau Google Meet (maks. 200 karakter). Tidak ada yang diubah."
COPY_KONFLIK = "Guru tidak aktif atau sudah berubah. Muat ulang halaman. Tidak ada yang diubah."
COPY_LAYANAN = "Penyimpanan ruang kelas belum siap. Coba lagi beberapa saat; tidak ada yang diubah."
_GALAT_LAYANAN = (dsr.GalatJadwalPrivate, sqlite3.Error, OSError)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _baris(guru_id: str, nama: str, tautan: Optional[str], token) -> str:
    form = ""
    if token is not None:
        form = ('<form method="post" action="%s" class="admin-form-pendek">%s'
                '<label>Tautan<input type="url" inputmode="url" name="tautan" maxlength="200" autocomplete="off" '
                'placeholder="https://..." value="%s"></label><button class="admin-tombol" type="submit">Simpan</button>'
                '</form>' % (RUTE, vp._hidden(token["csrf"], token["tinjauan"]), _e(tautan or "")))
    return "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (_e(nama), _e(tautan or COPY_BELUM), form)


def halaman(guru: Mapping[str, str], tautan: Mapping[str, Optional[str]], token: Mapping[str, object]) -> str:
    baris = "".join(_baris(g, nama, tautan.get(g), token.get(g))
                    for g, nama in sorted(guru.items(), key=lambda x: x[1].casefold()))
    return ('<section class="admin-kartu"><h2>%s</h2><p class="admin-meta">%s</p></section>%s'
            % (_e(JUDUL), _e(COPY_PETUNJUK), vp._tabel(JUDUL, ("Guru", "Tautan sekarang", "Ubah"), baris, COPY_KOSONG)))


def _kirim(penangan, principal, isi: str, kode: int = 200) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION, isi, penangan=penangan, skrip=True, judul=JUDUL, subjudul=SUBJUDUL), kode, skrip=True)


def _get(penangan, principal) -> None:
    if principal.metode != "cookie":
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    try:
        h._query(penangan, diizinkan=frozenset())
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        guru = jah.guru_map()
        tautan = ruang_guru.semua(guru)
        token = {g: jah.bentuk_token(penangan, principal, AKSI_UBAH, {"target_id": g}) for g in guru}
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_LAYANAN:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    _kirim(penangan, principal, halaman(guru, tautan, token))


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
    h._redirect(penangan, RUTE)


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _get(penangan, principal)
    return True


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

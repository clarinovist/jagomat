"""Rute admin Pengaturan les (/admin/kelas/pengaturan-les): sakelar fitur Ruang Anak les dan angka aturannya.

Non-admin = 404 identik. Satu form berisi semua pengaturan (`pengaturan_les.DEFINISI`); simpan memakai CSRF + tinjauan
bertanda tangan (pola `ruang_guru_admin_http`), isian harus persis kunci yang dikenal, hanya nilai yang berubah yang
dicatat (append-only, siapa dan kapan tersimpan). Halaman ini sendiri TIDAK di balik sakelar yang diaturnya, supaya
fitur yang dimatikan selalu bisa dinyalakan lagi. Galat dipetakan ke pesan tetap tanpa gema isian.
"""
from __future__ import annotations

import html
import sqlite3
from typing import Mapping

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_verifikasi_pages as vp
import admin_store
import database
import harga
import harga_aturan
import harga_validasi
import jadwal_admin_http as jah
import pengaturan_les as pl
import pesanan_alur as alur

RUTE = "/admin/kelas/pengaturan-les"
AKSI_SIMPAN = "pengaturan_les_simpan"
SECTION = "kelas_belajar"
JUDUL = "Pengaturan les"
SUBJUDUL = "Sakelar fitur Ruang Anak les dan angka aturannya. Berlaku di permintaan berikutnya, tanpa rilis."
COPY_PETUNJUK = ("Mematikan sakelar langsung menyembunyikan fiturnya (rute jadi tidak ada) tanpa menghapus data. "
                 "Batas keamanan foto dan coretan tidak diatur di sini.")
COPY_ISIAN = "Isian tidak sah: periksa batas angka dan panjang nama. Tidak ada yang diubah."
COPY_KONFLIK = "Pengaturan berubah di tab lain. Muat ulang halaman."
COPY_LAYANAN = "Pengaturan belum bisa disimpan. Coba lagi beberapa saat; tidak ada yang diubah."
_GALAT_LAYANAN = (sqlite3.Error, OSError)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _medan(kunci: str, nilai) -> str:
    jenis, _bawaan, label, batas = pl.DEFINISI[kunci]
    if jenis == pl.BOOL:
        pilihan = "".join(f'<option value="{v}"{" selected" if (v == "1") == bool(nilai) else ""}>{t}</option>'
                          for v, t in (("1", "Hidup"), ("0", "Mati")))
        return f'<label>{_e(label)}<select name="{kunci}">{pilihan}</select></label>'
    if jenis == pl.RUPIAH:
        return (f'<label>{_e(label)}<input type="number" name="{kunci}" min="{batas[0]}" max="{batas[1]}" '
                f'step="{harga_aturan.KELIPATAN}" value="{_e(nilai)}" required></label>')
    if jenis == pl.ANGKA:
        return (f'<label>{_e(label)}<input type="number" name="{kunci}" min="{batas[0]}" max="{batas[1]}" '
                f'value="{_e(nilai)}" required></label>')
    return (f'<label>{_e(label)}<input type="text" name="{kunci}" minlength="{batas[0]}" maxlength="{batas[1]}" '
            f'value="{_e(nilai)}" required></label>')


def halaman(atur: Mapping[str, object], token) -> str:
    medan = "".join(_medan(k, atur[k]) for k in pl.DEFINISI)
    if token is None:
        form = f'<div class="admin-form">{medan}</div><p class="admin-meta">Masuk dengan sesi cookie untuk mengubah.</p>'
    else:
        form = (f'<form method="post" action="{RUTE}" class="admin-form">{vp._hidden(token["csrf"], token["tinjauan"])}'
                f'{medan}<button class="admin-tombol" type="submit">Simpan pengaturan</button></form>')
    return (f'<section class="admin-kartu"><h2>{_e(JUDUL)}</h2><p class="admin-meta">{_e(COPY_PETUNJUK)}</p>'
            f'{form}</section>')


def _kirim(penangan, principal, isi: str, kode: int = 200) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION, isi, penangan=penangan, skrip=True, judul=JUDUL, subjudul=SUBJUDUL), kode, skrip=True)


def _get(penangan, principal) -> None:
    try:
        h._query(penangan, diizinkan=frozenset())
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        atur = pl.semua()
        token = jah.bentuk_token(penangan, principal, AKSI_SIMPAN,
                                 {"target_id": "pengaturan", "target_revisi": pl.revisi()})
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    _kirim(penangan, principal, halaman(atur, token))


def _harga_kelas_aktif() -> dict:
    """Harga aktif Private, Mini, dan Peta untuk memeriksa pita nominal; tabel harga belum dipasang = harga awal."""
    try:
        with admin_store.buka_baca(h._path_admin()) as kon:
            return dict(harga.harga_semua(kon))
    except admin_store.StoreBelumSiap:
        return dict(harga.HARGA_AWAL)
    except (ValueError, sqlite3.Error, OSError) as galat:
        raise OSError("harga kelas tidak terbaca") from galat


def _periksa_harga_harian(data) -> None:
    """Harga harian yang berubah harus lolos aturan harga (rentang, kelipatan, pita nominal lintas produk).

    Dicek sebelum menulis apa pun; ValueError = isian tidak sah (400), galat baca harga kelas = layanan (503).
    Harga harian yang tidak berubah tidak diperiksa, supaya pengaturan lain tetap bisa disimpan.
    """
    sekarang = pl.semua()
    kandidat = {kode: pl.ubah_nilai(kunci, data[kunci]) for kode, kunci in pl.KUNCI_HARGA_HARIAN.items()}
    if all(kandidat[kode] == sekarang[kunci] for kode, kunci in pl.KUNCI_HARGA_HARIAN.items()):
        return
    harga_validasi.validasi_harga_harian(kandidat, _harga_kelas_aktif())


def _wajib_revisi_sama(revisi_form: int, revisi_kini: int) -> None:
    """Form dibuka pada revisi lain dari keadaan sekarang = KonflikOperasi (409, tanpa tulis)."""
    if revisi_form != revisi_kini:
        raise admin_store.KonflikOperasi("pengaturan les berubah sejak form dibuka")


def _simpan(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_SIMPAN, maks=len(pl.DEFINISI) + 2)
    revisi_form = tinjauan["data"].get("target_revisi")
    if tinjauan["data"].get("target_id") != "pengaturan" or type(revisi_form) is not int:
        raise PermissionError("Tinjauan tidak cocok.")
    aksi.wajib_field(data, frozenset(pl.DEFINISI))
    _wajib_revisi_sama(revisi_form, pl.revisi())     # form usang ditolak sebelum validasi apa pun
    _periksa_harga_harian(data)
    try:
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            _wajib_revisi_sama(revisi_form, pl.revisi(kon))   # ulang di dalam transaksi tulis: tidak ada penyimpanan di sela
            pl.simpan(kon, data, principal.id_akun, alur.waktu_sekarang())
    except _GALAT_LAYANAN as galat:
        raise OSError("pengaturan les tidak bisa ditulis") from galat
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

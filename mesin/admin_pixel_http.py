"""Kartu dan POST `/admin/iklan/pixel`: ID Meta Pixel diisi di Pengaturan layanan. Tanpa GET sendiri.

POST dijawab `admin_http` sebelum palang guru: anonim/murid/guru/orang tua = 404 identik rute admin tak dikenal
sebelum penyimpanan dibaca. Pola sama dengan aksi rekening: CSRF + tinjauan terikat aksi dan sesi + sandi ulang,
sesi berkuki, same-origin, tepat satu field isian. Revisi hanya dari tinjauan bertanda tangan. Isian yang ditolak
tidak digemakan ke respons maupun log.
"""
from __future__ import annotations

import sqlite3

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pixel_pages as ui
import admin_sakelar_pages as sakelar_ui
import admin_security
import database
import meta_pixel_atur as atur
import nama_akun
import pesanan_alur as alur

_FIELD = frozenset({ui.FIELD_ID})
_GALAT_BACA = (RuntimeError, sqlite3.Error, OSError)


def _token(penangan, principal, revisi: int):
    """(csrf, tinjauan) untuk form; None bila bukan sesi berkuki."""
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    return (h._csrf(akun, sesi),
            admin_security.buat_tinjauan(akun, sesi, ui.AKSI_SIMPAN, {"revisi": revisi}))


def kartu(penangan, principal) -> str:
    """Kartu untuk halaman Pengaturan layanan; penyimpanan tak terbaca = kartu galat tanpa form."""
    try:
        keadaan = atur.keadaan()
    except _GALAT_BACA:
        return ui.kartu_galat()
    peta_nama = nama_akun.peta() if keadaan.pixel else None
    return ui.kartu(keadaan, _token(penangan, principal, keadaan.revisi), peta_nama=peta_nama)


def _revisi_tinjauan(tinjauan) -> int:
    revisi = tinjauan["data"].get("revisi")
    if type(revisi) is not int:
        raise ValueError("snapshot tidak sah")
    return revisi


def _simpan(penangan, principal) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, ui.AKSI_SIMPAN)
    aksi.wajib_field(data, _FIELD)
    revisi = _revisi_tinjauan(tinjauan)
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        atur.simpan(kon, data[ui.FIELD_ID], revisi, principal.id_akun, alur.waktu_sekarang())
    h._redirect(penangan, "%s?hasil=%s#%s" % (sakelar_ui.RUTE, ui.HASIL_TERSIMPAN, ui.ID_KARTU))


def tangani_post(penangan, jalur) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(penangan, lambda: _simpan(penangan, principal), copy_konflik=ui.COPY_GALAT_KONFLIK,
                       copy_isian=ui.COPY_GALAT_ISIAN, copy_layanan=ui.COPY_GALAT_LAYANAN)
    return True

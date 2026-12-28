"""Rute admin baca-saja `/admin/laporan`: kartu pemasukan dan honor per bulan (enam bulan WIB terakhir).

Dilindungi persis seperti rute admin lain: anonim, guru, dan murid mendapat respons 404 admin generik yang sama
dengan rute admin tak dikenal, sebelum apa pun dibaca. Query string apa pun ditolak (404) supaya tidak ada
parameter yang bisa menyamar sebagai data. Tidak ada tulis; galat baca hanya menggagalkan kartunya sendiri.
"""
from __future__ import annotations

import time

import admin_http as h
import admin_laporan_baca as baca
import admin_laporan_pages as ui
import pantauan_corong
import pantauan_pages

RUTE = ui.RUTE


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        h._query(penangan, diizinkan=set())
    except ValueError:
        h._tidak_ada(penangan)
        return True
    path_admin = h._path_admin()
    sekarang = time.time()
    pantauan = pantauan_pages.bagian(pantauan_corong.kartu_corong(path_admin, sekarang),
                                     pantauan_corong.kartu_materi(sekarang))
    isi = ui.halaman(baca.kartu_pemasukan(path_admin, sekarang), baca.kartu_honor(path_admin, sekarang), pantauan)
    h._kirim_privat(
        penangan,
        h._halaman_admin(principal, ui.SECTION, isi, penangan=penangan,
                         judul=ui.JUDUL, subjudul=ui.SUBJUDUL),
    )
    return True

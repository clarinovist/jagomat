"""Rute admin baca-saja `/admin/laporan`: satu halaman Laporan kosong (belum ada data).

Dilindungi persis seperti rute admin lain: anonim, guru, dan murid mendapat respons 404 admin generik yang sama
dengan rute admin tak dikenal, sebelum apa pun dibaca. Query string apa pun ditolak (404) supaya tidak ada
parameter yang bisa menyamar sebagai data.
"""
from __future__ import annotations

import admin_http as h
import admin_laporan_pages as ui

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
    h._kirim_privat(
        penangan,
        h._halaman_admin(principal, ui.SECTION, ui.halaman(), penangan=penangan,
                         judul=ui.JUDUL, subjudul=ui.SUBJUDUL),
    )
    return True

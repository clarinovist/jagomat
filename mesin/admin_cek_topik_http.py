"""Rute admin `/admin/cek-topik` (baca-saja): isi soal cek gratis per kelas.

Tanpa aksi tulis dan tanpa query: kunci query apa pun = 404 identik rute admin tak dikenal.
"""
from __future__ import annotations

import admin_cek_topik_pages as ui
import admin_http as h

RUTE = ui.RUTE
JUDUL = "Topik Cek Kemampuan"


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        h._query(penangan, diizinkan=frozenset())
    except ValueError:
        h._tidak_ada(penangan)
        return True
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "cek-topik", ui.halaman(), penangan=penangan,
        judul=JUDUL, subjudul=ui.COPY_KEPALA))
    return True

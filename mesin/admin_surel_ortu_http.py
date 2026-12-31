"""Rute admin baca-saja `GET /admin/email`: pantauan email orang tua.

Dilindungi seperti rute admin lain: anonim, guru, murid, dan orang tua mendapat 404 admin generik yang sama dengan
rute admin tak dikenal, sebelum apa pun dibaca. Query string ditolak (404). Tidak ada tulis; respons `no-store`.
"""
from __future__ import annotations

import time

import admin_http as h
import admin_pola
import admin_surel_ortu as baca
import admin_surel_ortu_pages as ui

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
    isi = ui.halaman(baca.baca(time.time()))
    h._kirim_privat(
        penangan,
        h._halaman_admin(principal, ui.SECTION, isi, penangan=penangan, judul=ui.JUDUL, subjudul=ui.SUBJUDUL,
                         jejak=admin_pola.jejak(ui.JEJAK)),
    )
    return True

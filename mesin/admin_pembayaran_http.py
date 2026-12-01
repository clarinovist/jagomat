"""Rute lama admin `/admin/pembayaran` ("Semua pembayaran"): kini 303 ke Kotak masuk (`/admin/pesanan`).

Sejak F2 daftar tiga jalur pembayaran tinggal satu di Kotak masuk, jadi URL lama tidak dirender lagi — tapi tetap
menjawab (invariant: tidak ada 404 baru). Saringan `?status=` lama dipetakan apa adanya karena kunci kelompoknya
sengaja dipertahankan (`menunggu`, `belum_bayar`, `dibayar`, `ditolak`); tanpa `?status=` dulu tampil semua baris,
jadi dialihkan ke `?status=semua`.

Dijawab `admin_http` sebelum palang guru: anonim, murid, dan guru tetap menerima 404 yang sama dengan rute admin tak
dikenal SEBELUM apa pun dibaca. Query selain `status` (atau `status` ganda/tak dikenal) tetap 404 seperti dulu.
"""
from __future__ import annotations

import admin_http as h
import admin_pembayaran_semua as semua

RUTE = "/admin/pembayaran"
RUTE_TUJUAN = semua.RUTE_KOTAK_MASUK
# Peta status lama -> kunci status Kotak masuk. Nilai lama dipertahankan; tanpa status = dulu "semua".
PETA_STATUS = {None: "semua", "menunggu": "menunggu", "belum_bayar": "belum_bayar",
               "dibayar": "dibayar", "ditolak": "ditolak"}


def _status(penangan) -> str:
    nilai = h._query(penangan, diizinkan={"status"}).get("status")
    if nilai not in PETA_STATUS:
        raise ValueError("status tidak sah")
    return PETA_STATUS[nilai]


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    if h._principal_admin(penangan) is None:
        h._tidak_ada(penangan)
        return True
    try:
        status = _status(penangan)
    except ValueError:
        h._tidak_ada(penangan)
        return True
    h._redirect(penangan, "%s?status=%s" % (RUTE_TUJUAN, status))
    return True

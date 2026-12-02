"""Pengirim berkas gambar lampiran tugas untuk anak: `GET /murid/tugas/<sesi_id>/lampiran/<lampiran_id>`.

Palang murid: hanya melayani bila gerbang `GURU_TUGAS_AKTIF` menyala, `siswa_id` berasal dari sesi murid, sesi itu
merupakan tugas milik anak (`tugas_anak_baca.tugas_satu`), `tugas_lampiran.ambil` mengembalikan berkas milik sesi
tersebut, dan MIME termasuk daftar-putih (`image/png`, `image/jpeg`). Selain itu selalu 404 identik.
"""
from __future__ import annotations

import re
import sqlite3

import guru_tugas_aturan
import tugas_anak_baca as tab
import tugas_lampiran

POLA_RUTE = re.compile(r"/murid/tugas/([1-9][0-9]{0,17})/lampiran/([1-9][0-9]{0,17})")
_MIME_SAH = {
    tugas_lampiran.MIME_PNG: tugas_lampiran.MIME_PNG,
    tugas_lampiran.MIME_JPEG: tugas_lampiran.MIME_JPEG,
}


def tangani_get(penangan, kon, siswa_id: int, sesi_id: int, lampiran_id: int, tidak_ada: bytes) -> None:
    """Kirim gambar lampiran atau 404 identik bila gerbang mati, bukan milik anak, atau tidak sah."""
    if not guru_tugas_aturan.guru_tugas_aktif():
        penangan._kirim(tidak_ada, 404)
        return
    if tab.tugas_satu(kon, siswa_id, sesi_id) is None:
        penangan._kirim(tidak_ada, 404)
        return
    try:
        hasil = tugas_lampiran.ambil(kon, sesi_id, lampiran_id)
    except (sqlite3.Error, OSError, ValueError):
        hasil = None
    if hasil is None:
        penangan._kirim(tidak_ada, 404)
        return
    isi, mime_mentah = hasil
    mime = _MIME_SAH.get(mime_mentah)
    if mime is None:
        penangan._kirim(tidak_ada, 404)
        return
    penangan.send_response(200)
    penangan.send_header("Content-Type", mime)
    penangan.send_header("Content-Length", str(len(isi)))
    penangan.send_header("X-Content-Type-Options", "nosniff")
    penangan.send_header("Cache-Control", "private, no-store")
    penangan.send_header("Content-Disposition", "inline")
    penangan.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
    penangan.end_headers()
    penangan.wfile.write(isi)

"""Baca saja untuk layar admin Mini (mockup L.mini dan L.miniD). Tanpa tulis dan tanpa nama anak.

Dipanggil handler admin dengan koneksi yang sudah dibuka. Waktu "sekarang" sudah dalam bentuk baku
(`kelas_dasar.ke_baku`), sama dengan pembanding `jadwal_pertemuan.mulai`.
"""
from __future__ import annotations

from typing import Dict


def pertemuan_berikut(kon, kini: str) -> Dict[str, int]:
    """{kelompok_id: ke} untuk pertemuan aktif pertama yang belum mulai; kelompok tanpa sisa pertemuan tidak ada."""
    baris = kon.execute(
        "SELECT kelompok_id, ke FROM jadwal_pertemuan WHERE kelompok_id IS NOT NULL AND dibatalkan=0 AND mulai>=? "
        "ORDER BY kelompok_id, mulai, ke", (kini,)).fetchall()
    hasil: Dict[str, int] = {}
    for b in baris:
        hasil.setdefault(b["kelompok_id"], int(b["ke"]))
    return hasil

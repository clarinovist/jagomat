"""Pembacaan refund kelas (SELECT saja) untuk tampilan pembukuan admin.

Refund kelas hanya catatan uang kembali (lihat `pengembalian_kelas`); tidak ada keputusan akses yang membaca modul ini.
Tanpa tabel (belum dimigrasikan) tidak ada refund, sehingga pembacaan tidak pernah gagal karena tabel absen.
"""
from __future__ import annotations

import schema_pengembalian_kelas as spk

TABEL = spk.TABEL


def order_direfund(kon) -> frozenset:
    """Id order kelas yang punya catatan refund; kosong bila tabel belum dimigrasikan."""
    if not spk.terpasang(kon):
        return frozenset()
    return frozenset(r[0] for r in kon.execute("SELECT order_id FROM %s" % TABEL))

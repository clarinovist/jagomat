"""Pembacaan refund kelas untuk keputusan akses (SELECT saja): waktu berlaku refund dan filter SQL.

Refund berlaku sejak waktu pencatatannya (`berlaku`). Sebelum waktu itu order masih berjalan seperti biasa; sesudahnya
akses berhenti. Tanpa tabel (belum dimigrasikan) tidak ada refund, sehingga pembacaan tidak pernah gagal karena tabel absen.
"""
from __future__ import annotations

from typing import Optional, Tuple

import schema_pengembalian_kelas as spk

TABEL = spk.TABEL


def berlaku_refund(kon, order_id: str) -> Optional[str]:
    """Waktu refund berlaku (`berlaku`) untuk order, atau None bila belum direfund."""
    if not spk.terpasang(kon):
        return None
    baris = kon.execute("SELECT berlaku FROM %s WHERE order_id=?" % TABEL, (order_id,)).fetchone()
    return None if baris is None else baris[0]


def sudah_direfund(kon, order_id: str, kini: str) -> bool:
    """True bila refund order sudah berlaku pada `kini` (format waktu baku yang sama)."""
    berlaku = berlaku_refund(kon, order_id)
    return berlaku is not None and berlaku <= kini


def filter_belum_direfund(kon, kolom_order: str, kini: str) -> Tuple[str, tuple]:
    """Klausa SQL `AND NOT EXISTS(...)` untuk kolom order (mis. 'a.order_id') dan parameternya.

    `kolom_order` berasal dari kode pemanggil (konstanta), bukan input pengguna. Kosong bila tabel belum ada.
    """
    if not spk.terpasang(kon):
        return "", ()
    klausa = (" AND NOT EXISTS(SELECT 1 FROM %s r WHERE r.order_id=%s AND r.berlaku<=?)"
              % (TABEL, kolom_order))
    return klausa, (kini,)


def filter_tanpa_refund(kon, kolom_order: str) -> Tuple[str, tuple]:
    """Klausa SQL `AND NOT EXISTS(...)` untuk order yang punya catatan refund apa pun (tanpa pembandingan waktu)."""
    if not spk.terpasang(kon):
        return "", ()
    return " AND NOT EXISTS(SELECT 1 FROM %s r WHERE r.order_id=%s)" % (TABEL, kolom_order), ()

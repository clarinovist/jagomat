"""Waktu tahap pembayaran (tagihan dibuat, bukti terakhir, putusan terakhir) untuk daftar tahap halaman Pembayaran.

BACA-SAJA, satu SELECT per produk pada tabel ledger yang sudah ada (tanpa skema baru). Pemanggil HANYA memberi
`order_id` yang sudah terbukti milik akun sesi (dari tagihan/tampilan milik akun itu), tidak pernah dari URL/form.
Galat baca = waktu kosong: halaman bayar tetap tampil, hanya jam di daftar tahap yang hilang.
"""
from __future__ import annotations

import sqlite3
from typing import Tuple

from pembayaran_pages import WAKTU_KOSONG as KOSONG

_SQL_PETA = ("SELECT t.dibuat,"
             " (SELECT MAX(b.diunggah) FROM transfer_bukti b WHERE b.order_id=t.order_id AND b.urutan=t.urutan),"
             " (SELECT v.dibuat FROM transfer_verifikasi v WHERE v.order_id=t.order_id AND v.urutan=t.urutan"
             "  ORDER BY v.id DESC LIMIT 1)"
             " FROM transfer_tagihan t WHERE t.order_id=? ORDER BY t.urutan DESC LIMIT 1")
_SQL_KELAS = ("SELECT t.dibuat, (SELECT MAX(b.diunggah) FROM kelas_bukti b WHERE b.order_id=t.order_id),"
              " (SELECT v.dibuat FROM kelas_verifikasi v WHERE v.order_id=t.order_id ORDER BY v.id DESC LIMIT 1)"
              " FROM kelas_tagihan t WHERE t.order_id=?")
_SQL_HARIAN = ("SELECT t.dibuat, (SELECT MAX(b.diunggah) FROM harian_bukti b WHERE b.order_id=t.order_id),"
               " (SELECT v.dibuat FROM harian_verifikasi v WHERE v.order_id=t.order_id ORDER BY v.id DESC LIMIT 1)"
               " FROM harian_tagihan t WHERE t.order_id=?")


def _baca(kon, sql: str, order_id: str) -> Tuple[str, str, str]:
    try:
        baris = kon.execute(sql, (order_id,)).fetchone()
    except sqlite3.Error:
        return KOSONG
    if baris is None:
        return KOSONG
    return tuple("" if x is None else str(x) for x in baris)


def peta(kon, order_id: str) -> Tuple[str, str, str]:
    """Jendela bayar transfer terbaru order Peta."""
    return _baca(kon, _SQL_PETA, order_id)


def kelas(kon, order_id: str) -> Tuple[str, str, str]:
    return _baca(kon, _SQL_KELAS, order_id)


def harian(kon, order_id: str) -> Tuple[str, str, str]:
    return _baca(kon, _SQL_HARIAN, order_id)

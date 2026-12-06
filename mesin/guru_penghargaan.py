"""Penyimpanan penghargaan "Guru bintang" (keputusan Pemilik 7 Des 2026): satu baris per (guru, bulan WIB).

Modul ini sengaja tanpa bintang: Panel Guru membacanya lewat `milik`, jadi tidak boleh menarik pembaca bintang.
Hanya lapisan HTTP admin yang menulis (`admin_guru_penghargaan_http`), setelah peringkat dihitung ulang di server.
Yang tersimpan judul dan bulan; angka bintang tidak pernah disimpan atau ditampilkan di sini.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Dict, FrozenSet, List

_log = logging.getLogger(__name__)

TABEL = "guru_penghargaan"
SKEMA = (
    "CREATE TABLE IF NOT EXISTS guru_penghargaan ("
    "id INTEGER PRIMARY KEY, "
    "guru_id TEXT NOT NULL, "
    "bulan TEXT NOT NULL, "
    "judul TEXT NOT NULL, "
    "oleh TEXT NOT NULL, "
    "dibuat TEXT NOT NULL, "
    "UNIQUE(guru_id, bulan))"
)
_SQL_ADA_TABEL = "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?"


def _ada_tabel(kon) -> bool:
    return kon.execute(_SQL_ADA_TABEL, (TABEL,)).fetchone() is not None


def beri(kon, guru_id: str, bulan: str, judul: str, oleh: str, kini: str) -> bool:
    """Catat penghargaan; True bila baris baru, False bila guru itu sudah menerimanya di bulan itu.

    Pemanggil membuka transaksi dan memastikan tabel ada (`SKEMA`).
    """
    kursor = kon.execute(
        "INSERT OR IGNORE INTO guru_penghargaan (guru_id, bulan, judul, oleh, dibuat) VALUES (?, ?, ?, ?, ?)",
        (guru_id, bulan, judul, oleh, kini),
    )
    return kursor.rowcount == 1


def sudah(kon, bulan: str) -> FrozenSet[str]:
    """Id guru yang sudah menerima penghargaan di `bulan` (`YYYY-MM`); tabel belum ada atau galat baca = kosong."""
    try:
        if not _ada_tabel(kon):
            return frozenset()
        baris = kon.execute("SELECT guru_id FROM guru_penghargaan WHERE bulan = ?", (bulan,)).fetchall()
    except sqlite3.Error as galat:
        _log.error("Penghargaan guru gagal dibaca: %s", type(galat).__name__)
        return frozenset()
    return frozenset(item[0] for item in baris)


def milik(kon, guru_id: str) -> List[Dict[str, str]]:
    """Penghargaan milik `guru_id`, terbaru dulu; tabel belum ada atau galat baca = kosong."""
    try:
        if not _ada_tabel(kon):
            return []
        baris = kon.execute(
            "SELECT bulan, judul FROM guru_penghargaan WHERE guru_id = ? ORDER BY bulan DESC", (guru_id,)
        ).fetchall()
    except sqlite3.Error as galat:
        _log.error("Penghargaan guru gagal dibaca: %s", type(galat).__name__)
        return []
    return [{"bulan": item[0], "judul": item[1]} for item in baris]

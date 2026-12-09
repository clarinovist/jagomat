"""Aktivasi jurnal WAL di luar transaksi.

`PRAGMA journal_mode = WAL` di dalam transaksi diabaikan SQLite tanpa error:
mode yang dikembalikan tetap mode lama. Karena itu WAL harus disetel pada
koneksi yang belum membuka transaksi, sekali saja per berkas — mode tersimpan
di header basis data, bukan di koneksi.
"""
from __future__ import annotations

import sqlite3
import time

# Pengalihan ke WAL butuh kunci eksklusif sesaat. Saat beberapa proses/thread
# membuka berkas baru bersamaan, busy_timeout tidak selalu ditunggu oleh
# pragma ini, jadi galat "locked" dicoba ulang beberapa kali.
PERCOBAAN_WAL = 5
JEDA_WAL_DETIK = 0.1
MODE_WAL = "wal"


def _mode_tersimpan(kon: sqlite3.Connection) -> str:
    return str(kon.execute("PRAGMA journal_mode").fetchone()[0]).lower()


def _setel_wal(kon: sqlite3.Connection) -> str:
    """Coba setel WAL; galat "locked" dicoba ulang, galat lain langsung diteruskan."""
    for percobaan in range(PERCOBAAN_WAL):
        try:
            return str(kon.execute("PRAGMA journal_mode = WAL").fetchone()[0]).lower()
        except sqlite3.OperationalError as galat:
            if "locked" not in str(galat) or percobaan == PERCOBAAN_WAL - 1:
                raise
            time.sleep(JEDA_WAL_DETIK)
    return _mode_tersimpan(kon)


def aktifkan(kon: sqlite3.Connection) -> str:
    """Setel jurnal WAL dan pastikan benar-benar berlaku.

    Bila berkas sudah WAL (mode tersimpan di header), pengaturan tidak diulang.
    """
    mode = _mode_tersimpan(kon)
    if mode != MODE_WAL:
        mode = _setel_wal(kon)
    if mode != MODE_WAL:
        raise sqlite3.OperationalError(f"jurnal SQLite bukan WAL: {mode}")
    return mode

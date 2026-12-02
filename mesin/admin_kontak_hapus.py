"""Kontak WhatsApp ikut hilang bersama login yang dihapus admin (AKSI_HAPUS_LOGIN).

Auth (sandi.json) dan DB aplikasi adalah dua penyimpanan berbeda. Urutan: transaksi
DB dibuka (BEGIN IMMEDIATE) dan kontak dihapus, lalu auth ditulis, lalu DB di-commit.
- Auth gagal sebelum tertulis -> rollback DB, kontak tetap (akun masih ada).
- Auth sudah tertulis (CrashSetelahReplace) -> commit DB, kontak hilang bersama akun.
- Commit DB gagal setelah auth tertulis -> kontak yatim; disapu `kontak_sapuan`.
- Hasil auth tak pasti (CommitDomainTakPasti) -> rollback: akun mungkin masih ada;
  bila ternyata sudah hilang, sapuan yang membersihkan.
Tidak pernah mencatat id atau nomor.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

import admin_accounts
import kontak_akun
from admin_contracts import AKSI_HAPUS_LOGIN

_TIMEOUT_DB_DETIK = 5.0


@contextmanager
def ikut_hapus_login(path_db, perintah):
    """Bungkus penulisan auth untuk AKSI_HAPUS_LOGIN; aksi lain/tanpa path_db = no-op."""
    if path_db is None or perintah.aksi != AKSI_HAPUS_LOGIN:
        yield
        return
    try:
        kon = sqlite3.connect(Path(path_db).resolve().as_uri() + "?mode=rw", uri=True, timeout=_TIMEOUT_DB_DETIK)
        try:
            kon.execute("BEGIN IMMEDIATE")
            kontak_akun.hapus_bila_ada(kon, perintah.target_id)
        except Exception:
            kon.close()
            raise
    except sqlite3.Error as galat:
        # Belum ada efek apa pun: operasi gagal bersih, bukan setengah jalan.
        raise admin_accounts.BelumCommit("kontak akun tidak dapat dikunci") from galat
    try:
        try:
            yield
        except admin_accounts.CrashSetelahReplace:
            _selesaikan(kon)
            raise
        except BaseException:
            kon.rollback()
            raise
        _selesaikan(kon)
    finally:
        kon.close()


def _selesaikan(kon) -> None:
    """Commit hapus kontak setelah auth tertulis; galat commit tidak membatalkan operasi
    yang sudah terjadi di auth (kontak yatim disapu terjadwal)."""
    try:
        kon.commit()
    except sqlite3.Error:
        if kon.in_transaction:
            kon.rollback()

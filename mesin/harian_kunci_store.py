"""Fase 7-1: kunci tingkat Latihan Harian yang dipasang guru per murid.

Dua tabel **aditif lazy** di `latihan.db` yang sama dengan `harian_sesi`: dibuat hanya pada tulis pertama,
tanpa mengubah `schema_harian_latihan.py`, `VERSI_SKEMA`, atau `PROBE_SKEMA`. `harian_kunci_log` append-only
(hanya INSERT); tidak ada update/delete kecuali penghapusan keluarga oleh `family_deletion`.

Tidak menyimpan nama, kontak, jawaban, kunci soal, malrule, atau diagnosis. Yang disimpan hanya `siswa_id`,
kode tingkat, akun guru, dan waktu (baku UTC). Pembaca gagal-diam: DB lama tanpa tabel = tanpa kunci.
"""
from __future__ import annotations

import sqlite3
from typing import List, Optional

import database
import harian_tingkat

_KODE = "', '".join(harian_tingkat.KODE_SAH)
_DDL = (
    "CREATE TABLE IF NOT EXISTS harian_kunci_tingkat ("
    " siswa_id INTEGER PRIMARY KEY CHECK (siswa_id >= 1),"
    " tingkat TEXT NOT NULL CHECK (tingkat IN ('%s')),"
    " guru_akun TEXT NOT NULL CHECK (length(guru_akun) BETWEEN 1 AND 64),"
    " dibuat TEXT NOT NULL CHECK (dibuat GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]'),"
    " diubah TEXT NOT NULL"
    ")" % _KODE,
    "CREATE TABLE IF NOT EXISTS harian_kunci_log ("
    " id INTEGER PRIMARY KEY AUTOINCREMENT,"
    " siswa_id INTEGER NOT NULL CHECK (siswa_id >= 1),"
    " tingkat TEXT NOT NULL CHECK (tingkat IN ('%s')),"
    " aksi TEXT NOT NULL CHECK (aksi IN ('pasang','lepas')),"
    " guru_akun TEXT NOT NULL CHECK (length(guru_akun) BETWEEN 1 AND 64),"
    " dibuat TEXT NOT NULL"
    ")" % _KODE,
)


class KunciTidakSah(ValueError):
    """Kode tingkat atau siswa_id tidak sah."""


def _pastikan(kon: sqlite3.Connection) -> None:
    for ddl in _DDL:
        kon.execute(ddl)


def _ada_tabel(kon: sqlite3.Connection) -> bool:
    return kon.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='harian_kunci_tingkat'"
    ).fetchone() is not None


def kunci_untuk(kon, siswa_id: int) -> Optional[str]:
    """Kode tingkat yang dikunci guru, atau None bila tidak ada/DB lama. Hanya baca, gagal-diam."""
    if type(siswa_id) is not int or siswa_id < 1:
        return None
    try:
        if not _ada_tabel(kon):
            return None
        baris = kon.execute("SELECT tingkat FROM harian_kunci_tingkat WHERE siswa_id=?", (siswa_id,)).fetchone()
    except sqlite3.Error:
        return None
    return None if baris is None else baris["tingkat"]


def riwayat(kon, siswa_id: int) -> List[dict]:
    """Riwayat pasang/lepas terbaru dulu; kosong bila DB lama. Hanya baca."""
    if type(siswa_id) is not int or siswa_id < 1:
        return []
    try:
        if not _ada_tabel(kon):
            return []
        return [dict(b) for b in kon.execute(
            "SELECT tingkat, aksi, dibuat FROM harian_kunci_log WHERE siswa_id=? ORDER BY id DESC LIMIT 10",
            (siswa_id,)).fetchall()]
    except sqlite3.Error:
        return []


def pasang(siswa_id: int, kode: str, guru_akun: str, kini: str) -> str:
    """Pasang/ganti kunci. Mengembalikan kode. Menu tulis lewat `database.buka()` (auto-commit)."""
    if type(siswa_id) is not int or siswa_id < 1 or not isinstance(kode, str) or kode not in harian_tingkat.KODE_SAH:
        raise KunciTidakSah(str(kode)[:20])
    if not isinstance(guru_akun, str) or not guru_akun.strip():
        raise KunciTidakSah("guru")
    with database.buka() as kon:
        _pastikan(kon)
        kon.execute(
            "INSERT INTO harian_kunci_tingkat (siswa_id, tingkat, guru_akun, dibuat, diubah) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT(siswa_id) DO UPDATE SET "
            "tingkat=excluded.tingkat, guru_akun=excluded.guru_akun, diubah=excluded.diubah",
            (siswa_id, kode, guru_akun, kini, kini))
        kon.execute(
            "INSERT INTO harian_kunci_log (siswa_id, tingkat, aksi, guru_akun, dibuat) VALUES (?, ?, 'pasang', ?, ?)",
            (siswa_id, kode, guru_akun, kini))
    return kode


def lepas(siswa_id: int, guru_akun: str, kini: str) -> bool:
    """Lepas kunci; mengembalikan True bila memang ada kunci yang dilepas. Idempoten."""
    if type(siswa_id) is not int or siswa_id < 1:
        raise KunciTidakSah("siswa")
    with database.buka() as kon:
        _pastikan(kon)
        baris = kon.execute("SELECT tingkat FROM harian_kunci_tingkat WHERE siswa_id=?", (siswa_id,)).fetchone()
        if baris is None:
            return False
        kode = baris["tingkat"]
        kon.execute("DELETE FROM harian_kunci_tingkat WHERE siswa_id=?", (siswa_id,))
        kon.execute(
            "INSERT INTO harian_kunci_log (siswa_id, tingkat, aksi, guru_akun, dibuat) VALUES (?, ?, 'lepas', ?, ?)",
            (siswa_id, kode, guru_akun, kini))
    return True


def hapus_untuk_siswa(kon: sqlite3.Connection, siswa_ids: List[int]) -> None:
    """Dipanggil `family_deletion` untuk anak yang dianonimkan (cascade FK tidak berlaku)."""
    if not siswa_ids or not _ada_tabel(kon):
        return
    tanda = ",".join("?" for _ in siswa_ids)
    kon.execute("DELETE FROM harian_kunci_tingkat WHERE siswa_id IN (%s)" % tanda, siswa_ids)
    kon.execute("DELETE FROM harian_kunci_log WHERE siswa_id IN (%s)" % tanda, siswa_ids)

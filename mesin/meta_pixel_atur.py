"""ID Meta Pixel yang diisi admin di Pengaturan layanan: baca dan simpan, tanpa HTTP.

Disimpan di tabel append-only `pengaturan_les` (latihan.db, ikut cadangan; tanpa perubahan skema) dengan kunci
`meta_pixel_id` yang sengaja TIDAK masuk `pengaturan_les.DEFINISI`: tidak tampil di Aturan les dan tidak ikut form
sakelar, dan image lama mengabaikannya. Nilai = 10-20 angka ASCII atau `mati`; format diperiksa saat simpan DAN saat
baca. Baca tidak pernah membuat berkas atau tabel. Nilai ditolak tidak pernah digemakan ke pesan atau log.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from typing import Optional

import admin_store
import pengaturan_les as pl

_log = logging.getLogger(__name__)

KUNCI = "meta_pixel_id"
MATI = "mati"
POLA_ID = re.compile(r"[0-9]{10,20}", re.ASCII)
PANJANG_PELAKU_MAKS = 64
TIMEOUT_DETIK = 2
_SQL_ADA_TABEL = "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?"
_SQL_TERBARU = "SELECT id, nilai, dibuat, oleh FROM pengaturan_les WHERE kunci = ? ORDER BY id DESC LIMIT 1"
_SQL_SIMPAN = "INSERT INTO pengaturan_les (kunci, nilai, dibuat, oleh) VALUES (?, ?, ?, ?)"


@dataclass(frozen=True)
class Keadaan:
    """Baris terbaru kunci Pixel. `revisi` = id baris itu (0 bila belum ada); `pixel` None = mati."""

    pixel: Optional[str]
    revisi: int
    diperbarui: Optional[str]
    oleh: Optional[str]


BELUM_DIISI = Keadaan(None, 0, None, None)


def _pixel_dari(nilai) -> Optional[str]:
    if type(nilai) is str and POLA_ID.fullmatch(nilai):
        return nilai
    if nilai != MATI:
        _log.warning("ID Meta Pixel tersimpan tidak sah; Pixel dimatikan")
    return None


def _baca(kon) -> Keadaan:
    if kon.execute(_SQL_ADA_TABEL, (pl.TABEL,)).fetchone() is None:
        return BELUM_DIISI
    baris = kon.execute(_SQL_TERBARU, (KUNCI,)).fetchone()
    if baris is None:
        return BELUM_DIISI
    revisi, nilai, dibuat, oleh = baris
    return Keadaan(_pixel_dari(nilai), int(revisi), dibuat, oleh)


def keadaan(kon=None) -> Keadaan:
    """Keadaan tersimpan. Berkas/tabel tidak ada = belum diisi; galat baca = RuntimeError atau OSError.

    `kon` diberi = baca dari koneksi itu (galat SQLite diteruskan apa adanya); selain itu latihan.db baca-saja.
    """
    if kon is not None:
        return _baca(kon)
    path = pl._path()
    if not path.exists():
        return BELUM_DIISI
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=TIMEOUT_DETIK)) as k:
            k.execute("PRAGMA query_only = ON")
            return _baca(k)
    except sqlite3.Error as galat:
        raise RuntimeError("ID Meta Pixel tidak terbaca") from galat


def pixel_berlaku() -> Optional[str]:
    """Untuk jalur publik: galat apa pun = None (mati), dan log hanya memuat nama tipe galatnya."""
    try:
        return keadaan().pixel
    except Exception as galat:  # noqa: BLE001  halaman publik harus tetap tampil, tanpa Pixel
        _log.warning("ID Meta Pixel tidak terbaca; Pixel dimatikan: %s", type(galat).__name__)
        return None


def _nilai_dari_isian(isian) -> str:
    """Isian form -> nilai tersimpan. Kosong = mati; selain 10-20 angka ASCII = ValueError tanpa gema isian."""
    if type(isian) is not str:
        raise ValueError("ID Pixel tidak sah")
    bersih = isian.strip(" ")
    if not bersih:
        return MATI
    if not POLA_ID.fullmatch(bersih):
        raise ValueError("ID Pixel tidak sah")
    return bersih


def simpan(kon, isian: str, revisi: int, oleh: str, kini: str) -> bool:
    """Catat di dalam transaksi pemanggil; True bila ada baris baru, False bila nilainya sama.

    Isian atau pelaku tak sah = ValueError; `revisi` bukan yang terbaru = `admin_store.KonflikOperasi`.
    """
    baru = _nilai_dari_isian(isian)
    if type(oleh) is not str or not 1 <= len(oleh) <= PANJANG_PELAKU_MAKS:
        raise ValueError("pelaku tidak sah")
    sekarang = keadaan(kon)
    if sekarang.revisi != revisi:
        raise admin_store.KonflikOperasi("ID Pixel berubah sejak halaman dibuka")
    if baru == (sekarang.pixel or MATI):
        return False
    kon.execute(pl.DDL)
    kon.execute(_SQL_SIMPAN, (KUNCI, baru, kini, oleh))
    return True

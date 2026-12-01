"""Jurnal perubahan nomor WhatsApp guru oleh admin, append-only, di DB SQLite terpisah.

Hanya id akun guru dan id pengelola yang disimpan, tanpa nomor WA mentah atau nama pengguna.
Trigger menolak UPDATE dan DELETE. Tanpa WAL, mengikuti pola `guru_status_jurnal.py`.
"""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
import os
from pathlib import Path
import sqlite3
from typing import Tuple

import auth

ENV_BERKAS_DB = "GURU_KONTAK_JURNAL_DB"
BERKAS_BAWAAN = "/data/guru-kontak-jurnal.db"
VERSI_SKEMA = 1
AKSI_UBAH = "ubah"
AKSI_HAPUS = "hapus"
AKSI_SAH = (AKSI_UBAH, AKSI_HAPUS)
MAKS_PANJANG_OLEH = 80
TIMEOUT_DETIK = 5.0
_KOLOM = "id, aksi, id_akun, oleh, pada"
_PESAN_TOLAK_UBAH = "jurnal kontak guru hanya boleh ditambah"
_DDL_TABEL = (
    "CREATE TABLE IF NOT EXISTS guru_kontak_jurnal (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    aksi TEXT NOT NULL CHECK (aksi IN ('ubah', 'hapus')),\n"
    "    id_akun TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL,\n"
    "    pada INTEGER NOT NULL\n"
    ")"
)
_DDL_TRIGGER = (
    "CREATE TRIGGER IF NOT EXISTS guru_kontak_jurnal_tolak_ubah BEFORE UPDATE ON guru_kontak_jurnal "
    f"BEGIN SELECT RAISE(ABORT, '{_PESAN_TOLAK_UBAH}'); END",
    "CREATE TRIGGER IF NOT EXISTS guru_kontak_jurnal_tolak_hapus BEFORE DELETE ON guru_kontak_jurnal "
    f"BEGIN SELECT RAISE(ABORT, '{_PESAN_TOLAK_UBAH}'); END",
)


class GalatJurnal(Exception):
    """Berkas jurnal rusak, skemanya tak dikenali, atau tidak bisa dibaca / ditulis."""


@dataclass(frozen=True)
class EntriJurnal:
    id: int
    aksi: str
    id_akun: str
    oleh: str
    pada: int


def _path_db(path) -> Path:
    if path is not None:
        return Path(path)
    return Path(os.environ.get(ENV_BERKAS_DB, BERKAS_BAWAAN))


def _validasi(aksi, id_akun, oleh, pada) -> None:
    if aksi not in AKSI_SAH:
        raise ValueError("Aksi jurnal kontak guru tidak sah.")
    if not auth.id_akun_sah(id_akun):
        raise ValueError("ID akun jurnal kontak guru tidak sah.")
    if type(oleh) is not str or not oleh.strip() or len(oleh) > MAKS_PANJANG_OLEH:
        raise ValueError("ID pengelola jurnal kontak guru tidak sah.")
    if type(pada) is not int or pada < 1:
        raise ValueError("Waktu jurnal kontak guru tidak sah.")


def _buka_tulis(path: Path) -> sqlite3.Connection:
    baru = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    kon = sqlite3.connect(str(path), timeout=TIMEOUT_DETIK, isolation_level=None)
    try:
        if baru:
            os.chmod(path, 0o600)
        kon.execute("PRAGMA busy_timeout = 5000")
        versi = kon.execute("PRAGMA user_version").fetchone()[0]
        if versi not in (0, VERSI_SKEMA):
            raise GalatJurnal("Versi skema jurnal kontak guru tidak dikenal.")
        ada = kon.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='guru_kontak_jurnal'"
        ).fetchone()
        if ada is None:
            kon.execute("BEGIN IMMEDIATE")
            kon.execute(_DDL_TABEL)
            for trg in _DDL_TRIGGER:
                kon.execute(trg)
            kon.execute(f"PRAGMA user_version = {VERSI_SKEMA}")
            kon.execute("COMMIT")
        return kon
    except sqlite3.Error as galat:
        kon.close()
        raise GalatJurnal("Jurnal kontak guru tidak bisa dibuka.") from galat
    except Exception:
        kon.close()
        raise


def catat(aksi: str, id_akun: str, oleh: str, pada: int, *, path=None) -> int:
    """Catat satu entri audit tanpa nomor WA. Mengembalikan id baris."""
    _validasi(aksi, id_akun, oleh, pada)
    tujuan = _path_db(path)
    with closing(_buka_tulis(tujuan)) as kon:
        try:
            kon.execute("BEGIN IMMEDIATE")
            baris_id = kon.execute(
                "INSERT INTO guru_kontak_jurnal (aksi, id_akun, oleh, pada) VALUES (?, ?, ?, ?)",
                (aksi, id_akun, oleh, pada),
            ).lastrowid
            kon.execute("COMMIT")
            return int(baris_id)
        except sqlite3.Error as galat:
            if kon.in_transaction:
                kon.execute("ROLLBACK")
            raise GalatJurnal("Gagal mencatat jurnal kontak guru.") from galat


def daftar(*, id_akun=None, batas: int = 25, path=None) -> Tuple[EntriJurnal, ...]:
    """Baca entri terbaru dahulu; berkas belum ada -> tuple kosong."""
    if id_akun is not None and not auth.id_akun_sah(id_akun):
        raise ValueError("ID akun tidak sah.")
    if type(batas) is not int or not 1 <= batas <= 200:
        raise ValueError("Batas tidak sah.")
    tujuan = _path_db(path)
    if not tujuan.exists():
        return ()
    try:
        uri = tujuan.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=TIMEOUT_DETIK)) as kon:
            kon.execute("PRAGMA query_only = ON")
            ada = kon.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='guru_kontak_jurnal'"
            ).fetchone()
            if ada is None:
                return ()
            if id_akun is None:
                baris = kon.execute(
                    f"SELECT {_KOLOM} FROM guru_kontak_jurnal ORDER BY id DESC LIMIT ?", (batas,)
                ).fetchall()
            else:
                baris = kon.execute(
                    f"SELECT {_KOLOM} FROM guru_kontak_jurnal WHERE id_akun = ? ORDER BY id DESC LIMIT ?",
                    (id_akun, batas),
                ).fetchall()
            return tuple(EntriJurnal(int(b[0]), b[1], b[2], b[3], int(b[4])) for b in baris)
    except sqlite3.Error as galat:
        raise GalatJurnal("Jurnal kontak guru tidak terbaca.") from galat

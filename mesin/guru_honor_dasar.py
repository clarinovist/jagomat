"""Penyimpanan modul Honor Guru (Fase 5b): aturan, rekening tersamar, & status bayar.

DB terpisah `/data/guru-honor.db` (env `GURU_HONOR_DB`, lazy 0600, `user_version=1`, tanpa WAL).
Nama modul bebas `*store*/*schema*/*migrat*/database*` agar kontrak recovery tidak bergeser.
Nomor rekening hanya disimpan di DB ini; Panel Guru hanya menerima bentuk tersamar `****1234`.
"""
from __future__ import annotations

from contextlib import closing
import logging
import os
from pathlib import Path
import re
import sqlite3
from typing import Dict, List, Optional

import auth
import jadwal_dasar as jd

_log = logging.getLogger(__name__)
ENV_BERKAS_DB = "GURU_HONOR_DB"
BERKAS_BAWAAN = "/data/guru-honor.db"
VERSI_SKEMA = 1
TIMEOUT_DETIK = 5.0
SAKELAR = "honor_guru_aktif"

PERSEN_PRIVATE_BAWAAN = 50
PERSEN_MINI_BAWAAN = 25
TANGGAL_BAYAR_BAWAAN = 5
_POLA_PERIODE = re.compile(r"\d{4}-(?:0[1-9]|1[0-2])")
_POLA_REKENING = re.compile(r"[0-9]{4,24}")

_DDL = (
    "CREATE TABLE IF NOT EXISTS honor_aturan (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    persen_private INTEGER NOT NULL CHECK(persen_private BETWEEN 1 AND 100),\n"
    "    persen_mini INTEGER NOT NULL CHECK(persen_mini BETWEEN 1 AND 100),\n"
    "    tanggal_bayar INTEGER NOT NULL CHECK(tanggal_bayar BETWEEN 1 AND 28),\n"
    "    berlaku_sejak TEXT NOT NULL,\n"
    "    diubah_pada TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL\n"
    ")",
    "CREATE TABLE IF NOT EXISTS honor_rekening (\n"
    "    guru_id TEXT PRIMARY KEY,\n"
    "    bank TEXT NOT NULL CHECK(length(bank) BETWEEN 2 AND 40),\n"
    "    nomor_rekening TEXT NOT NULL CHECK(length(nomor_rekening) BETWEEN 4 AND 24),\n"
    "    nama_pemilik TEXT NOT NULL CHECK(length(nama_pemilik) BETWEEN 2 AND 80),\n"
    "    diubah_pada TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL\n"
    ")",
    "CREATE TABLE IF NOT EXISTS honor_bayar (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    guru_id TEXT NOT NULL,\n"
    "    periode TEXT NOT NULL,\n"
    "    jumlah_sesi INTEGER NOT NULL CHECK(jumlah_sesi >= 0),\n"
    "    total_rupiah INTEGER NOT NULL CHECK(total_rupiah >= 0),\n"
    "    status TEXT NOT NULL CHECK(status IN ('dihitung','dibayar')),\n"
    "    dibayar_pada TEXT,\n"
    "    oleh TEXT NOT NULL,\n"
    "    UNIQUE(guru_id, periode)\n"
    ")",
)


class GalatHonor(Exception):
    """Berkas honor tidak bisa dibaca atau ditulis."""


def aktif() -> bool:
    import pengaturan_les
    return pengaturan_les.nilai(SAKELAR) is True


def periode_sah(nilai: str) -> bool:
    return type(nilai) is str and _POLA_PERIODE.fullmatch(nilai) is not None


def masking(nomor: Optional[str]) -> str:
    """Samarkan nomor rekening menjadi `****1234` (atau `****` bila < 4 digit)."""
    bersih = "".join(c for c in (nomor or "") if c.isdigit())
    if len(bersih) < 4:
        return "****"
    return "****" + bersih[-4:]


def _path_db(path) -> Path:
    if path is not None:
        return Path(path)
    return Path(os.environ.get(ENV_BERKAS_DB, BERKAS_BAWAAN))


def _buka_tulis(path: Path) -> sqlite3.Connection:
    baru = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    kon = sqlite3.connect(str(path), timeout=TIMEOUT_DETIK, isolation_level=None)
    try:
        if baru:
            os.chmod(path, 0o600)
        kon.row_factory = sqlite3.Row
        kon.execute("PRAGMA busy_timeout = 5000")
        versi = kon.execute("PRAGMA user_version").fetchone()[0]
        if versi not in (0, VERSI_SKEMA):
            raise GalatHonor("Versi skema honor tidak dikenal.")
        ada = kon.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='honor_aturan'"
        ).fetchone()
        if ada is None:
            kon.execute("BEGIN IMMEDIATE")
            for ddl in _DDL:
                kon.execute(ddl)
            kon.execute(f"PRAGMA user_version = {VERSI_SKEMA}")
            kon.execute("COMMIT")
        return kon
    except sqlite3.Error as galat:
        kon.close()
        raise GalatHonor("DB honor tidak bisa dibuka.") from galat


def _baca(path, fungsi, kosong):
    tujuan = _path_db(path)
    if not tujuan.exists():
        return kosong
    try:
        uri = tujuan.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=TIMEOUT_DETIK)) as kon:
            kon.row_factory = sqlite3.Row
            kon.execute("PRAGMA query_only = ON")
            ada = kon.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='honor_aturan'"
            ).fetchone()
            if ada is None:
                return kosong
            return fungsi(kon)
    except sqlite3.Error:
        return kosong


def aturan_aktif(*, path=None) -> dict:
    bawaan = {
        "persen_private": PERSEN_PRIVATE_BAWAAN,
        "persen_mini": PERSEN_MINI_BAWAAN,
        "tanggal_bayar": TANGGAL_BAYAR_BAWAAN,
        "berlaku_sejak": "",
    }
    def _f(kon):
        b = kon.execute("SELECT * FROM honor_aturan ORDER BY id DESC LIMIT 1").fetchone()
        return dict(b) if b else bawaan
    return _baca(path, _f, bawaan)


def simpan_aturan(persen_private: int, persen_mini: int, tanggal_bayar: int,
                  oleh: str, kini: str, *, path=None) -> dict:
    if not (1 <= int(persen_private) <= 100) or not (1 <= int(persen_mini) <= 100):
        raise jd.JadwalTidakSah("Persentase honor harus antara 1 dan 100.")
    if not (1 <= int(tanggal_bayar) <= 28):
        raise jd.JadwalTidakSah("Tanggal bayar harus antara 1 dan 28.")
    sejak = jd.tanggal_wib(kini).isoformat()
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(
            "INSERT INTO honor_aturan (persen_private, persen_mini, tanggal_bayar, berlaku_sejak, diubah_pada, oleh) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (int(persen_private), int(persen_mini), int(tanggal_bayar), sejak, kini, oleh),
        )
        b = dict(kon.execute("SELECT * FROM honor_aturan ORDER BY id DESC LIMIT 1").fetchone())
        kon.execute("COMMIT")
        return b


def ambil_rekening(guru_id: str, *, path=None) -> Optional[dict]:
    if not auth.id_akun_sah(guru_id):
        return None
    return _baca(path, lambda kon: (
        dict(b) if (b := kon.execute("SELECT * FROM honor_rekening WHERE guru_id=?", (guru_id,)).fetchone())
        else None
    ), None)


def semua_rekening(*, path=None) -> Dict[str, dict]:
    return _baca(path, lambda kon: {
        b["guru_id"]: dict(b) for b in kon.execute("SELECT * FROM honor_rekening").fetchall()
    }, {})


def simpan_rekening(guru_id: str, bank: str, nomor_rekening: str, nama_pemilik: str,
                    oleh: str, kini: str, *, path=None) -> dict:
    if not auth.id_akun_sah(guru_id):
        raise jd.JadwalTidakSah("ID guru tidak sah.")
    bank_b = " ".join((bank or "").split())
    nomor_b = "".join(c for c in (nomor_rekening or "") if c.isdigit())
    pemilik_b = " ".join((nama_pemilik or "").split())
    if not (2 <= len(bank_b) <= 40) or any(ord(c) < 32 for c in bank_b):
        raise jd.JadwalTidakSah("Nama bank wajib 2–40 karakter.")
    if not _POLA_REKENING.fullmatch(nomor_b):
        raise jd.JadwalTidakSah("Nomor rekening wajib 4–24 digit angka.")
    if not (2 <= len(pemilik_b) <= 80) or any(ord(c) < 32 for c in pemilik_b):
        raise jd.JadwalTidakSah("Nama pemilik rekening wajib 2–80 karakter.")
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(
            "INSERT INTO honor_rekening (guru_id, bank, nomor_rekening, nama_pemilik, diubah_pada, oleh) "
            "VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(guru_id) DO UPDATE SET bank=excluded.bank, nomor_rekening=excluded.nomor_rekening, "
            "nama_pemilik=excluded.nama_pemilik, diubah_pada=excluded.diubah_pada, oleh=excluded.oleh",
            (guru_id, bank_b, nomor_b, pemilik_b, kini, oleh),
        )
        b = dict(kon.execute("SELECT * FROM honor_rekening WHERE guru_id=?", (guru_id,)).fetchone())
        kon.execute("COMMIT")
        return b


def hapus_rekening(guru_id: str, *, path=None) -> None:
    if not auth.id_akun_sah(guru_id):
        return
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute("DELETE FROM honor_rekening WHERE guru_id=?", (guru_id,))
        kon.execute("COMMIT")


def status_bayar_periode(periode: str, *, path=None) -> Dict[str, dict]:
    if not periode_sah(periode):
        return {}
    return _baca(path, lambda kon: {
        b["guru_id"]: dict(b)
        for b in kon.execute("SELECT * FROM honor_bayar WHERE periode=?", (periode,)).fetchall()
    }, {})


def riwayat_bayar_guru(guru_id: str, *, path=None) -> List[dict]:
    if not auth.id_akun_sah(guru_id):
        return []
    return _baca(path, lambda kon: [
        dict(b)
        for b in kon.execute("SELECT * FROM honor_bayar WHERE guru_id=? ORDER BY periode DESC", (guru_id,)).fetchall()
    ], [])


def tandai_dibayar(guru_id: str, periode: str, jumlah_sesi: int, total_rupiah: int,
                   oleh: str, kini: str, *, path=None) -> dict:
    if not auth.id_akun_sah(guru_id) or not periode_sah(periode):
        raise jd.JadwalTidakSah("Data pembayaran honor tidak sah.")
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(
            "INSERT INTO honor_bayar (guru_id, periode, jumlah_sesi, total_rupiah, status, dibayar_pada, oleh) "
            "VALUES (?, ?, ?, ?, 'dibayar', ?, ?) "
            "ON CONFLICT(guru_id, periode) DO UPDATE SET jumlah_sesi=excluded.jumlah_sesi, "
            "total_rupiah=excluded.total_rupiah, status='dibayar', dibayar_pada=excluded.dibayar_pada, oleh=excluded.oleh",
            (guru_id, periode, int(jumlah_sesi), int(total_rupiah), kini, oleh),
        )
        b = dict(kon.execute(
            "SELECT * FROM honor_bayar WHERE guru_id=? AND periode=?", (guru_id, periode)
        ).fetchone())
        kon.execute("COMMIT")
        return b

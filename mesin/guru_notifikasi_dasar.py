"""Penyimpanan Notifikasi Guru, WA Admin->Guru (K9), & Serah Terima Murid (K8) (Fase 6).

DB terpisah `/data/guru-panel-v2.db` (env `GURU_PANEL_V2_DB`, lazy 0600, `user_version=1`, tanpa WAL).
Nama modul bebas `*store*/*schema*/*migrat*/database*` agar kontrak recovery tidak bergeser.
"""
from __future__ import annotations

from contextlib import closing
import logging
import os
from pathlib import Path
import sqlite3
from typing import List, Optional, Set

import auth
import jadwal_dasar as jd

_log = logging.getLogger(__name__)
ENV_BERKAS_DB = "GURU_PANEL_V2_DB"
BERKAS_BAWAAN = "/data/guru-panel-v2.db"
VERSI_SKEMA = 1
TIMEOUT_DETIK = 5.0
SAKELAR = "notifikasi_guru_aktif"

_DDL = (
    "CREATE TABLE IF NOT EXISTS notifikasi_guru_baca (\n"
    "    guru_id TEXT NOT NULL,\n"
    "    kunci TEXT NOT NULL,\n"
    "    dibaca_pada TEXT NOT NULL,\n"
    "    PRIMARY KEY (guru_id, kunci)\n"
    ")",
    "CREATE TABLE IF NOT EXISTS wa_guru_terkirim (\n"
    "    kunci TEXT PRIMARY KEY,\n"
    "    guru_id TEXT NOT NULL,\n"
    "    momen TEXT NOT NULL,\n"
    "    dikirim_pada TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL\n"
    ")",
    "CREATE TABLE IF NOT EXISTS serah_terima_murid (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    order_id TEXT NOT NULL,\n"
    "    siswa_id INTEGER NOT NULL,\n"
    "    guru_asal TEXT NOT NULL,\n"
    "    guru_tujuan TEXT NOT NULL,\n"
    "    ringkasan_teks TEXT NOT NULL CHECK(length(ringkasan_teks) BETWEEN 1 AND 4000),\n"
    "    status TEXT NOT NULL CHECK(status IN ('draf','terbit')),\n"
    "    dibuat TEXT NOT NULL,\n"
    "    diterbitkan_pada TEXT,\n"
    "    dibaca_pada TEXT,\n"
    "    oleh TEXT NOT NULL\n"
    ")",
)


class GalatNotifikasi(Exception):
    """Berkas notifikasi/serah terima tidak bisa dibaca atau ditulis."""


def aktif() -> bool:
    import pengaturan_les
    return pengaturan_les.nilai(SAKELAR) is True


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
            raise GalatNotifikasi("Versi skema notifikasi tidak dikenal.")
        ada = kon.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='notifikasi_guru_baca'"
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
        raise GalatNotifikasi("DB notifikasi tidak bisa dibuka.") from galat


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
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='notifikasi_guru_baca'"
            ).fetchone()
            if ada is None:
                return kosong
            return fungsi(kon)
    except sqlite3.Error:
        return kosong


def tandai_notifikasi_dibaca(guru_id: str, kunci: str, kini: str, *, path=None) -> None:
    if not auth.id_akun_sah(guru_id) or not kunci or len(kunci) > 80:
        raise jd.JadwalTidakSah("Kunci notifikasi tidak sah.")
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(
            "INSERT OR IGNORE INTO notifikasi_guru_baca (guru_id, kunci, dibaca_pada) VALUES (?, ?, ?)",
            (guru_id, kunci, kini),
        )
        kon.execute("COMMIT")


def kunci_dibaca(guru_id: str, *, path=None) -> Set[str]:
    if not auth.id_akun_sah(guru_id):
        return set()
    return _baca(path, lambda kon: {
        b["kunci"] for b in kon.execute(
            "SELECT kunci FROM notifikasi_guru_baca WHERE guru_id=?", (guru_id,)
        ).fetchall()
    }, set())


def tandai_wa_guru(kunci: str, guru_id: str, momen: str, oleh: str, kini: str, *, path=None) -> None:
    if not kunci or len(kunci) > 80 or not auth.id_akun_sah(guru_id):
        raise jd.JadwalTidakSah("Data WA guru tidak sah.")
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(
            "INSERT OR IGNORE INTO wa_guru_terkirim (kunci, guru_id, momen, dikirim_pada, oleh) "
            "VALUES (?, ?, ?, ?, ?)",
            (kunci, guru_id, momen, kini, oleh),
        )
        kon.execute("COMMIT")


def wa_guru_sudah(*, path=None) -> Set[str]:
    return _baca(path, lambda kon: {
        b["kunci"] for b in kon.execute("SELECT kunci FROM wa_guru_terkirim").fetchall()
    }, set())


def simpan_serah_terima(order_id: str, siswa_id: int, guru_asal: str, guru_tujuan: str,
                        ringkasan_teks: str, terbit: bool, oleh: str, kini: str, *, path=None) -> dict:
    teks = (ringkasan_teks or "").strip()
    if not (1 <= len(teks) <= 4000):
        raise jd.JadwalTidakSah("Ringkasan serah terima wajib 1–4000 karakter.")
    if not auth.id_akun_sah(guru_asal) or not auth.id_akun_sah(guru_tujuan):
        raise jd.JadwalTidakSah("Guru asal/tujuan tidak sah.")
    status = "terbit" if terbit else "draf"
    terbit_pada = kini if terbit else None
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        ada = kon.execute(
            "SELECT id FROM serah_terima_murid WHERE order_id=? ORDER BY id DESC LIMIT 1",
            (order_id,),
        ).fetchone()
        if ada is None:
            sid = kon.execute(
                "INSERT INTO serah_terima_murid "
                "(order_id, siswa_id, guru_asal, guru_tujuan, ringkasan_teks, status, dibuat, diterbitkan_pada, oleh) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (order_id, int(siswa_id), guru_asal, guru_tujuan, teks, status, kini, terbit_pada, oleh),
            ).lastrowid
        else:
            sid = int(ada["id"])
            kon.execute(
                "UPDATE serah_terima_murid SET guru_tujuan=?, ringkasan_teks=?, status=?, "
                "diterbitkan_pada=COALESCE(?, diterbitkan_pada), oleh=? WHERE id=?",
                (guru_tujuan, teks, status, terbit_pada, oleh, sid),
            )
        b = dict(kon.execute("SELECT * FROM serah_terima_murid WHERE id=?", (sid,)).fetchone())
        kon.execute("COMMIT")
        return b


def ambil_serah_terima_order(order_id: str, *, path=None) -> Optional[dict]:
    return _baca(path, lambda kon: (
        dict(b) if (b := kon.execute(
            "SELECT * FROM serah_terima_murid WHERE order_id=? ORDER BY id DESC LIMIT 1", (order_id,)
        ).fetchone()) else None
    ), None)


def serah_terima_untuk_guru(guru_id: str, *, path=None) -> List[dict]:
    if not auth.id_akun_sah(guru_id):
        return []
    return _baca(path, lambda kon: [
        dict(b) for b in kon.execute(
            "SELECT * FROM serah_terima_murid WHERE guru_tujuan=? AND status='terbit' ORDER BY id DESC",
            (guru_id,),
        ).fetchall()
    ], [])


def tandai_serah_terima_dibaca(st_id: int, guru_id: str, kini: str, *, path=None) -> dict:
    """K8: hanya `guru_tujuan` yang boleh menandai dibaca; selain itu `JadwalTidakDitemukan` (404)."""
    if type(st_id) is not int or st_id < 1 or not auth.id_akun_sah(guru_id):
        raise jd.JadwalTidakDitemukan()
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        b = kon.execute("SELECT * FROM serah_terima_murid WHERE id=?", (st_id,)).fetchone()
        if b is None or b["guru_tujuan"] != guru_id or b["status"] != "terbit":
            kon.execute("ROLLBACK")
            raise jd.JadwalTidakDitemukan()
        kon.execute(
            "UPDATE serah_terima_murid SET dibaca_pada=COALESCE(dibaca_pada, ?) WHERE id=?",
            (kini, st_id),
        )
        b2 = dict(kon.execute("SELECT * FROM serah_terima_murid WHERE id=?", (st_id,)).fetchone())
        kon.execute("COMMIT")
        return b2

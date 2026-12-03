"""Isolasi test: DB bawaan (`database.BAWAAN`) tidak pernah `mesin/latihan.db` lokal (4f-2, 3 Des 2026)."""
import sqlite3
from pathlib import Path

import database
import pengaturan_les

DB_SUMBER = (Path(database.__file__).resolve().parent / "latihan.db").resolve()


def test_bawaan_bukan_db_lokal_sumber():
    assert Path(database.BAWAAN).resolve() != DB_SUMBER
    assert DB_SUMBER.parent not in Path(database.BAWAAN).resolve().parents


def test_baca_pengaturan_tanpa_koneksi_tidak_membuka_db_lokal(monkeypatch):
    dibuka = []
    asli = sqlite3.connect

    def catat(db, *a, **k):
        dibuka.append(str(db))
        return asli(db, *a, **k)

    monkeypatch.setattr(sqlite3, "connect", catat)
    pengaturan_les.semua()
    with database.buka() as kon:
        kon.execute("SELECT 1")
    assert dibuka and not any(str(DB_SUMBER) in d for d in dibuka)

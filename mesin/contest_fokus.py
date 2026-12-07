"""Tanda sesi "Latihan Fokus" (soal yang perlu diulang): tabel aditif `lomba_sesi_fokus` di latihan.db.

Pola sama dengan `contest_ragu`: tabel dipasang lazily di dalam transaksi tulis (`pasang`), jadi `schema.py` dan
`schema_lomba.py` tidak berubah. Satu baris per sesi Fokus; sesi tanpa baris adalah sesi Latihan biasa. Sesi Fokus
disimpan `mode='latihan'` di `lomba_sesi`, jadi tanda inilah satu-satunya pembeda. Baris ikut terhapus lewat ON DELETE
CASCADE dan dihapus eksplisit oleh `family_deletion` (`hapus_siswa`). Pembaca memeriksa tabel dulu (`ada`): database
yang belum punya tabel berarti tidak ada sesi Fokus. Modul ini tidak mengimpor `contest_store` atau `contest_results`.
"""
from __future__ import annotations

import sqlite3
from typing import FrozenSet, Iterable

TABEL = "lomba_sesi_fokus"
MIN_JENIS_FOKUS = 3           # Latihan Fokus baru tersedia bila anak punya minimal tiga jenis yang sering salah
KUNCI_SAKELAR = "lomba_fokus_aktif"   # sakelar Pengaturan les; bawaan mati
DDL = (
    "CREATE TABLE IF NOT EXISTS lomba_sesi_fokus (\n"
    "    sesi_id      INTEGER PRIMARY KEY REFERENCES lomba_sesi(id) ON DELETE CASCADE,\n"
    "    dibuat_epoch INTEGER NOT NULL\n"
    ")"
)


def pasang(kon: sqlite3.Connection) -> None:
    """Idempoten; dipanggil di dalam transaksi tulis."""
    kon.execute(DDL)


def ada(kon: sqlite3.Connection) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def sesi_fokus(kon: sqlite3.Connection, sesi_ids: Iterable[int]) -> FrozenSet[int]:
    """Subset `sesi_ids` yang merupakan sesi Fokus; tabel belum ada = kosong. Pemanggil memastikan sesi itu milik anak."""
    ids = tuple(sesi_ids)
    if not ids or not ada(kon):
        return frozenset()
    penampung = ",".join("?" * len(ids))
    return frozenset(int(baris[0]) for baris in kon.execute(
        f"SELECT sesi_id FROM lomba_sesi_fokus WHERE sesi_id IN ({penampung})", ids))


def tandai(kon: sqlite3.Connection, sesi_id: int, sekarang: int) -> None:
    """Tandai sesi sebagai Fokus. Dipanggil di dalam transaksi tulis yang juga membuat sesi itu."""
    pasang(kon)
    kon.execute("INSERT INTO lomba_sesi_fokus(sesi_id, dibuat_epoch) VALUES (?, ?)", (sesi_id, sekarang))


def hapus_siswa(kon: sqlite3.Connection, siswa_ids: Iterable[int]) -> None:
    """Untuk penghapusan keluarga: buang tanda Fokus semua sesi anak-anak ini. Tabel belum ada = dilewati."""
    ids = tuple(siswa_ids)
    if not ids or not ada(kon):
        return
    q = ",".join("?" for _ in ids)
    kon.execute("DELETE FROM lomba_sesi_fokus WHERE sesi_id IN (SELECT id FROM lomba_sesi WHERE siswa_id IN (%s))" % q, ids)

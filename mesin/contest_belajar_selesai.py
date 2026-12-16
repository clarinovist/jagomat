"""Tanda "Sudah" Belajar jenis soal: tabel aditif `lomba_belajar_selesai` di latihan.db.

Pola sama dengan `contest_fokus`: tabel dipasang lazily di dalam transaksi tulis (`pasang`, hanya dari `tandai`), jadi
`schema.py` dan `schema_lomba.py` tidak berubah. Satu baris per (anak, event, jenis); menandai ulang tidak mengubah apa pun.
Pembaca memeriksa tabel dulu (`ada`): database yang belum punya tabel berarti belum ada tanda, dan membaca tidak pernah
membuat tabel. Baris dihapus eksplisit oleh `family_deletion` (`hapus_siswa`). Tabel ini tidak punya kunci asing ke sesi
lomba karena Belajar memang tidak membuat sesi (`lomba_sesi`/`lomba_soal` tidak disentuh).
"""
from __future__ import annotations

import sqlite3
from typing import FrozenSet, Iterable

TABEL = "lomba_belajar_selesai"
DDL = (
    "CREATE TABLE IF NOT EXISTS lomba_belajar_selesai (\n"
    "    siswa_id      INTEGER NOT NULL,\n"
    "    paket_id      TEXT NOT NULL,\n"
    "    template_id   TEXT NOT NULL,\n"
    "    selesai_epoch INTEGER NOT NULL,\n"
    "    PRIMARY KEY (siswa_id, paket_id, template_id)\n"
    ")"
)


def pasang(kon: sqlite3.Connection) -> None:
    """Idempoten; dipanggil di dalam transaksi tulis."""
    kon.execute(DDL)


def ada(kon: sqlite3.Connection) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def sudah(kon: sqlite3.Connection, siswa_id: int, paket_id: str) -> FrozenSet[str]:
    """Id jenis yang sudah selesai dipelajari anak ini di event ini; tabel belum ada = kosong. SELECT saja."""
    if not ada(kon):
        return frozenset()
    return frozenset(str(baris[0]) for baris in kon.execute(
        "SELECT template_id FROM lomba_belajar_selesai WHERE siswa_id = ? AND paket_id = ?", (int(siswa_id), paket_id)))


def tandai(kon: sqlite3.Connection, siswa_id: int, paket_id: str, template_id: str, sekarang: int) -> None:
    """Tandai jenis ini Sudah. Idempoten (kirim ulang form tidak menggandakan atau mengubah baris). Pemanggil memegang transaksi."""
    pasang(kon)
    kon.execute("INSERT OR IGNORE INTO lomba_belajar_selesai(siswa_id, paket_id, template_id, selesai_epoch) "
                "VALUES (?, ?, ?, ?)", (int(siswa_id), paket_id, template_id, int(sekarang)))


def hapus_siswa(kon: sqlite3.Connection, siswa_ids: Iterable[int]) -> None:
    """Untuk penghapusan keluarga: buang tanda Sudah anak-anak ini. Tabel belum ada = dilewati."""
    ids = tuple(int(i) for i in siswa_ids)
    if not ids or not ada(kon):
        return
    penampung = ",".join("?" for _ in ids)
    kon.execute(f"DELETE FROM lomba_belajar_selesai WHERE siswa_id IN ({penampung})", ids)

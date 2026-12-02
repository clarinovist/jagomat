"""Tanda "Aku masih ragu" per soal Latihan Lomba: tabel aditif `lomba_ragu` di latihan.db.

Pola sama dengan `tugas_ragu`: tabel dipasang lazily di dalam transaksi tulis, jadi `schema.py` dan
`schema_lomba.py` tidak berubah dan sidik kontrak recovery tidak bergeser. Satu baris per (sesi, nomor) berisi
keadaan terkini, bukan bukti. Baris ikut terhapus lewat ON DELETE CASCADE saat sesi dihapus, dan dihapus eksplisit
oleh `family_deletion` (`hapus_siswa`) untuk anak yang dianonimkan. Hanya isian anak sendiri: tidak ada kunci,
kebenaran, atau diagnosis.

Kepemilikan dicek di dalam fungsi tulis (`K.ambil_sesi`), bukan hanya oleh pemanggil HTTP: sesi anak lain
ditolak dengan `SesiTidakDitemukan` sebelum baris apa pun ditulis.
"""
from __future__ import annotations

import sqlite3
from typing import FrozenSet, Iterable

import contest_store as K

TABEL = "lomba_ragu"
DDL = (
    "CREATE TABLE IF NOT EXISTS lomba_ragu (\n"
    "    sesi_id      INTEGER NOT NULL REFERENCES lomba_sesi(id) ON DELETE CASCADE,\n"
    "    nomor        INTEGER NOT NULL CHECK (nomor BETWEEN 1 AND 35),\n"
    "    ragu         INTEGER NOT NULL CHECK (ragu IN (0, 1)),\n"
    "    diubah_epoch INTEGER NOT NULL,\n"
    "    PRIMARY KEY (sesi_id, nomor)\n"
    ")"
)
_UPSERT = (
    "INSERT INTO lomba_ragu(sesi_id, nomor, ragu, diubah_epoch) VALUES (?, ?, ?, ?) "
    "ON CONFLICT(sesi_id, nomor) DO UPDATE SET ragu=excluded.ragu, diubah_epoch=excluded.diubah_epoch"
)


def pasang(kon: sqlite3.Connection) -> None:
    """Idempoten; dipanggil di dalam transaksi tulis."""
    kon.execute(DDL)


def ada(kon: sqlite3.Connection) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def ragu_untuk_sesi(kon: sqlite3.Connection, siswa_id: int, sesi_id: int) -> FrozenSet[int]:
    """Nomor soal yang ditandai ragu di sesi milik anak ini; sesi orang lain atau tabel belum ada = kosong."""
    if not ada(kon):
        return frozenset()
    return frozenset(int(baris[0]) for baris in kon.execute(
        "SELECT r.nomor FROM lomba_ragu r JOIN lomba_sesi s ON s.id = r.sesi_id "
        "WHERE r.sesi_id = ? AND s.siswa_id = ? AND r.ragu = 1", (sesi_id, siswa_id)))


def atur_ragu(kon: sqlite3.Connection, siswa_id: int, sesi_id: int, nomor: int, nyala: bool, sekarang: int) -> None:
    """Nyalakan atau matikan tanda untuk satu nomor. Hanya sesi milik anak ini yang masih berjalan.

    Sesi anak lain atau nomor di luar soal sesi = `SesiTidakDitemukan`; sesi sudah dikumpul/habis = `SesiSelesai`.
    Tidak ada baris yang ditulis pada kedua kasus itu.
    """
    sesi = K.ambil_sesi(kon, siswa_id, sesi_id, sekarang)
    if sesi.status != K.BERJALAN:
        raise K.SesiSelesai(sesi_id)
    if not K.NOMOR_PERTAMA <= nomor <= sesi.jumlah_soal:
        raise K.SesiTidakDitemukan((sesi_id, nomor))
    pasang(kon)
    kon.execute(_UPSERT, (sesi_id, nomor, 1 if nyala else 0, sekarang))


def hapus_siswa(kon: sqlite3.Connection, siswa_ids: Iterable[int]) -> None:
    """Untuk penghapusan keluarga: buang tanda ragu semua sesi anak-anak ini. Tabel belum ada = dilewati."""
    ids = tuple(siswa_ids)
    if not ids or not ada(kon):
        return
    q = ",".join("?" for _ in ids)
    kon.execute("DELETE FROM lomba_ragu WHERE sesi_id IN (SELECT id FROM lomba_sesi WHERE siswa_id IN (%s))" % q, ids)

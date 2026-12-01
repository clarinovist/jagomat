"""Hapus sesi Latihan Harian berjalan yang belum punya jawaban ("Ganti latihan") tanpa perubahan skema.

Sengaja bukan modul `*store*`/`schema*` supaya sidik kontrak recovery tidak bergeser. Dipanggil di dalam transaksi
tulis pemanggil (`BEGIN IMMEDIATE`). Kepemilikan, status, dan syarat "tanpa jawaban" dicek di satu DELETE atomik:
sesi milik anak itu, status `berjalan`, dan TIDAK punya baris `harian_jawaban`. Selain itu `HarianTidakDitemukan`
(404 identik) tanpa efek. Sesi berjawaban TIDAK PERNAH terhapus. `harian_soal` ikut terhapus lewat ON DELETE CASCADE.

Bukan bukti siklus belajar: tidak menyentuh tabel sesi/diagnosis/learning_cycle. Sesi yang dihapus juga tidak lagi
dihitung `harian_latihan_store.sesi_dikerjakan_hari_ini`, jadi anak gratis boleh memilih tingkat lain di hari yang sama.
"""
from __future__ import annotations

import sqlite3

import harian_latihan_store as hs

_SQL_BUANG = (
    "DELETE FROM harian_sesi WHERE id = ? AND siswa_id = ? AND status = 'berjalan' "
    "AND NOT EXISTS (SELECT 1 FROM harian_jawaban WHERE sesi_id = ?)"
)


def buang_sesi_kosong(kon: sqlite3.Connection, siswa_id: int, sesi_id: int) -> None:
    """Hapus sesi berjalan tanpa jawaban milik `siswa_id`; selain itu `HarianTidakDitemukan`.

    Satu pernyataan: dua permintaan bersamaan tetap aman (yang kedua `rowcount == 0`). Bila jawaban masuk lebih dulu
    dalam transaksi lain, syarat "tanpa jawaban" gagal dan sesi tetap utuh.
    """
    if not kon.in_transaction:
        raise RuntimeError("operasi tulis Latihan Harian wajib di dalam transaksi (BEGIN IMMEDIATE)")
    kursor = kon.execute(_SQL_BUANG, (sesi_id, siswa_id, sesi_id))
    if kursor.rowcount == 0:
        raise hs.HarianTidakDitemukan(sesi_id)

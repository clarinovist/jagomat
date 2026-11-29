"""Tanda "ragu" per soal di sesi tugas guru (Ruang Anak les 1c): tabel aditif `tugas_ragu` di latihan.db.

Dipasang lazily di dalam transaksi tulis (pola `cek_perilaku.cek_ganti_jawaban`): tidak mengubah `schema.py`, jadi
sidik kontrak recovery tidak bergeser. Satu baris per `sesi_soal_id` (keadaan terkini, bukan bukti), ikut terhapus
lewat ON DELETE CASCADE saat sesi dihapus, dan dihapus eksplisit oleh `family_deletion` untuk sesi yang dilindungi.
Hanya isian anak sendiri: tidak ada kunci, kebenaran, atau diagnosis.
"""
from __future__ import annotations

import sqlite3
from typing import Dict, Iterable, List

TABEL = "tugas_ragu"
AWALAN_RAGU = "ragu_"
AWALAN_HADIR = "hadir_ragu_"
DDL = (
    "CREATE TABLE IF NOT EXISTS tugas_ragu (\n"
    "    sesi_soal_id INTEGER PRIMARY KEY REFERENCES sesi_soal(id) ON DELETE CASCADE,\n"
    "    ragu INTEGER NOT NULL CHECK(ragu IN (0,1)),\n"
    "    diubah TEXT NOT NULL DEFAULT (datetime('now'))\n"
    ")"
)


def pasang(kon: sqlite3.Connection) -> None:
    """Idempoten; dipanggil di dalam transaksi tulis."""
    kon.execute(DDL)


def ada(kon: sqlite3.Connection) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def _id_soal_sesi(kon, sesi_id: int) -> Dict[str, int]:
    return {str(b[0]): int(b[0]) for b in kon.execute("SELECT id FROM sesi_soal WHERE sesi_id=?", (sesi_id,))}


def ambil_dari_form(data: dict) -> Dict[str, str]:
    """Pisahkan field ragu dari isian form (dikembalikan; `data` tidak diubah)."""
    return {k: v for k, v in data.items() if k.startswith(AWALAN_RAGU) or k.startswith(AWALAN_HADIR)}


def simpan_dari_form(kon, sesi_id: int, isian: Dict[str, str]) -> int:
    """Simpan tanda ragu untuk soal yang kartunya hadir di form (`hadir_ragu_<id>`). Id asing = ValueError."""
    sah = _id_soal_sesi(kon, sesi_id)
    for nama in isian:
        akhiran = nama[len(AWALAN_HADIR):] if nama.startswith(AWALAN_HADIR) else nama[len(AWALAN_RAGU):]
        if akhiran not in sah:
            raise ValueError("Butir bukan milik sesi ini.")
    hadir = [sah[n[len(AWALAN_HADIR):]] for n in isian if n.startswith(AWALAN_HADIR)]
    if not hadir:
        return 0
    pasang(kon)
    for ssid in hadir:
        nilai = 1 if f"{AWALAN_RAGU}{ssid}" in isian else 0
        kon.execute("INSERT INTO tugas_ragu (sesi_soal_id, ragu) VALUES (?, ?) "
                    "ON CONFLICT(sesi_soal_id) DO UPDATE SET ragu=excluded.ragu, diubah=datetime('now')",
                    (ssid, nilai))
    return len(hadir)


def ragu_per_soal(kon, sesi_id: int) -> Dict[int, bool]:
    """`{sesi_soal_id: True}` untuk soal yang ditandai ragu. Tabel belum ada = kosong."""
    if not ada(kon):
        return {}
    return {int(b[0]): True for b in kon.execute(
        "SELECT r.sesi_soal_id FROM tugas_ragu r JOIN sesi_soal ss ON ss.id=r.sesi_soal_id "
        "WHERE ss.sesi_id=? AND r.ragu=1", (sesi_id,))}


def nomor_ragu(kon, siswa_id: int, sesi_id: int) -> List[int]:
    """Nomor soal yang ditandai ragu di sesi milik anak ini."""
    if not ada(kon):
        return []
    return [int(b[0]) for b in kon.execute(
        "SELECT ss.nomor FROM tugas_ragu r JOIN sesi_soal ss ON ss.id=r.sesi_soal_id "
        "JOIN sesi s ON s.id=ss.sesi_id AND s.siswa_id=? WHERE ss.sesi_id=? AND r.ragu=1 ORDER BY ss.nomor",
        (siswa_id, sesi_id))]


def hapus_siswa(kon, siswa_ids: Iterable[int]) -> None:
    """Untuk penghapusan keluarga: buang tanda ragu semua sesi anak-anak ini. Tabel belum ada = dilewati."""
    ids = tuple(siswa_ids)
    if not ids or not ada(kon):
        return
    q = ",".join("?" for _ in ids)
    kon.execute("DELETE FROM tugas_ragu WHERE sesi_soal_id IN (SELECT ss.id FROM sesi_soal ss JOIN sesi s "
                "ON s.id=ss.sesi_id WHERE s.siswa_id IN (%s))" % q, ids)

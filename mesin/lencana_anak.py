"""Lencana permanen anak (Ruang Anak les 1d, keputusan Pemilik O3): tabel aditif `lencana_anak` di latihan.db.

Append-only: baris hanya disisipkan (INSERT OR IGNORE), tidak pernah diubah. Satu baris per (anak, kode lencana,
paket), jadi lencana yang sama dari paket berbeda terkumpul lintas paket dan ikut backup DB belajar. Dipasang lazily di
dalam transaksi tulis (pola `tugas_ragu`): `schema.py` tidak berubah, sidik kontrak recovery tidak bergeser.
Penghapusan akun: `family_deletion._ubah_belajar` memanggil `hapus_siswa` (baris siswa dipseudonimkan, bukan dihapus,
jadi ON DELETE CASCADE saja tidak cukup). Tidak ada nama, teks bebas, kunci, atau diagnosis.
"""
from __future__ import annotations

import re
import sqlite3
from typing import Dict, Iterable, List

TABEL = "lencana_anak"
RAJIN = "rajin"
TEPAT_WAKTU = "tepat_waktu"
KODE_SAH = (RAJIN, TEPAT_WAKTU)
_POLA_ORDER = re.compile(r"kor_[0-9a-f]{32}")   # = kelas_dasar (order paket kelas)
DDL = (
    "CREATE TABLE IF NOT EXISTS lencana_anak (\n"
    "    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,\n"
    "    kode TEXT NOT NULL CHECK(kode IN ('rajin','tepat_waktu')),\n"
    "    order_id TEXT NOT NULL CHECK(length(order_id) BETWEEN 1 AND 64),\n"
    "    diraih TEXT NOT NULL DEFAULT (datetime('now')),\n"
    "    PRIMARY KEY (siswa_id, kode, order_id)\n"
    ")"
)


def ada(kon: sqlite3.Connection) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def _periksa(siswa_id, kode, order_id) -> None:
    if type(siswa_id) is not int or siswa_id < 1:
        raise ValueError("ID siswa tidak sah.")
    if kode not in KODE_SAH:
        raise ValueError("Kode lencana tidak dikenal.")
    if type(order_id) is not str or _POLA_ORDER.fullmatch(order_id) is None:
        raise ValueError("ID paket tidak sah.")


def catat(kon: sqlite3.Connection, siswa_id: int, kodes: Iterable[str], order_id: str) -> int:
    """Sisipkan lencana yang belum ada; mengembalikan jumlah baris baru. Tanpa kode = tanpa tulis (tabel tak dibuat)."""
    kodes = tuple(kodes)
    for kode in kodes:
        _periksa(siswa_id, kode, order_id)
    if not kodes:
        return 0
    kon.execute(DDL)
    baru = 0
    for kode in kodes:
        baru += kon.execute("INSERT OR IGNORE INTO lencana_anak (siswa_id, kode, order_id) VALUES (?, ?, ?)",
                            (siswa_id, kode, order_id)).rowcount
    return baru


def jumlah_per_kode(kon: sqlite3.Connection, siswa_id: int) -> Dict[str, int]:
    """`{kode: berapa paket}` lencana anak ini, lintas paket. Tabel belum ada = kosong."""
    if not ada(kon):
        return {}
    return {str(b[0]): int(b[1]) for b in kon.execute(
        "SELECT kode, COUNT(*) FROM lencana_anak WHERE siswa_id=? GROUP BY kode", (siswa_id,))}


def kode_paket(kon: sqlite3.Connection, siswa_id: int, order_id: str) -> List[str]:
    """Lencana yang diraih anak ini di satu paket."""
    if not ada(kon):
        return []
    return [str(b[0]) for b in kon.execute(
        "SELECT kode FROM lencana_anak WHERE siswa_id=? AND order_id=? ORDER BY kode", (siswa_id, order_id))]


def hapus_siswa(kon: sqlite3.Connection, siswa_ids) -> None:
    """Penghapusan akun keluarga: buang semua lencana anak-anak ini."""
    if not siswa_ids or not ada(kon):
        return
    kon.execute("DELETE FROM lencana_anak WHERE siswa_id IN (%s)" % ",".join("?" for _ in siswa_ids), tuple(siswa_ids))

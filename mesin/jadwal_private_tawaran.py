"""Tawaran jam lain Private (F2, 3 Des 2026): catatan tawaran terbuka di tabel private_tawaran (DB Private).

Dua sumber: pola (pengajuan pola orang tua, P9-5; guru dan tanggal mulai dari chip) dan minta_admin (permintaan jam
penuh; satu kode grid yang tidak penuh, tanpa guru dan tanggal). Satu tawaran terbuka per (sumber, ref). Tawaran yang
dibuat lebih dari JAM_KEDALUWARSA_TAWARAN jam lalu dianggap kedaluwarsa saat baca (tanpa cron) dan boleh ditimpa.
Tanpa nama dan tanpa nomor. Sumber yang sudah diputuskan dan order yang sudah berjadwal disaring di
jadwal_private_tawaran_antrean.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import List, Optional

import jadwal_private_dasar as dsr

TABEL = "private_tawaran"
SUMBER_POLA = "pola"
SUMBER_MINTA = "minta_admin"
STATUS_TERBUKA = "terbuka"
STATUS_DIBATALKAN = "dibatalkan"
JAM_KEDALUWARSA_TAWARAN = 24
FORMAT = "%Y-%m-%dT%H:%M:%S"
_KOLOM = "id, sumber, ref_id, order_id, slot, tanggal, guru_id, oleh, dibuat"


def batas_kedaluwarsa(kini: str) -> str:
    """Tawaran yang dibuat sebelum batas ini sudah kedaluwarsa (waktu baku UTC naif, format FORMAT)."""
    return (datetime.strptime(kini, FORMAT) - timedelta(hours=JAM_KEDALUWARSA_TAWARAN)).strftime(FORMAT)


def _terbuka(kon, sumber: str, ref_id: int) -> Optional[dict]:
    baris = kon.execute("SELECT %s FROM %s WHERE sumber=? AND ref_id=? AND status=?" % (_KOLOM, TABEL),
                        (sumber, ref_id, STATUS_TERBUKA)).fetchone()
    return None if baris is None else dict(baris)


def _masih_berlaku(baris: dict, kini: str) -> bool:
    return baris["dibuat"] >= batas_kedaluwarsa(kini)


def _sama(baris: dict, slot, tanggal, guru_id) -> bool:
    return (baris["slot"], baris["tanggal"], baris["guru_id"]) == (slot, tanggal, guru_id)


def catat(kon, *, sumber: str, ref_id: int, order_id: str, slot: str, tanggal: Optional[str],
          guru_id: Optional[str], oleh: str, kini: str) -> int:
    """Catat tawaran terbuka dan kembalikan id-nya. Pemanggil membuka transaksi tulis.

    Tawaran terbuka yang sama dan belum kedaluwarsa = id itu tanpa tulis (idempoten). Selain itu tawaran terbuka lama
    untuk (sumber, ref) dibatalkan lebih dulu, dalam transaksi yang sama.
    """
    lama = _terbuka(kon, sumber, ref_id)
    if lama is not None and _masih_berlaku(lama, kini) and _sama(lama, slot, tanggal, guru_id):
        return lama["id"]
    if lama is not None:
        kon.execute("UPDATE %s SET status=? WHERE id=?" % TABEL, (STATUS_DIBATALKAN, lama["id"]))
    return kon.execute(
        "INSERT INTO %s (sumber, ref_id, order_id, slot, tanggal, guru_id, oleh, dibuat, status) "
        "VALUES (?,?,?,?,?,?,?,?,?)" % TABEL,
        (sumber, ref_id, order_id, slot, tanggal, guru_id, oleh, kini, STATUS_TERBUKA)).lastrowid


def baca_terbuka(kon, kini: str, jenis_minta: str) -> List[dict]:
    """Tawaran terbuka yang belum kedaluwarsa dan sumbernya masih berlaku (pola masih diajukan; minta belum ditutup).

    Hanya membaca. Tabel belum ada (berkas lama) = kosong. jenis_minta = jenis permintaan jam penuh.
    """
    if not dsr.ada_tabel(kon, TABEL):
        return []
    return [dict(b) for b in kon.execute(
        "SELECT t.* FROM %s t WHERE t.status=? AND t.dibuat>=? AND ("
        "(t.sumber=? AND EXISTS (SELECT 1 FROM private_pola_pengajuan p WHERE p.id=t.ref_id AND p.status=?)) OR "
        "(t.sumber=? AND EXISTS (SELECT 1 FROM private_minta_admin m "
        "WHERE m.id=t.ref_id AND m.ditutup IS NULL AND m.jenis=?))) ORDER BY t.id" % TABEL,
        (STATUS_TERBUKA, batas_kedaluwarsa(kini), SUMBER_POLA, dsr.STATUS_DIAJUKAN, SUMBER_MINTA, jenis_minta))]

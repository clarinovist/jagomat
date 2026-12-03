"""Hasil resmi Lomba per anak per event (7f): satu baris per (event, anak), dicatat Guru.

Modul ini satu-satunya pemilik SQL tabel `lomba_hasil_resmi`. Kepemilikan anak (`guru_akses`), token, dan
penugasan diperiksa pemanggil (`guru_lomba_http`) SEBELUM `catat`. Tidak commit sendiri; pemanggil memegang transaksi.

Baca selalu JOIN ke `lomba_event` untuk nama dan tanggal event. Tampilan: orang tua memakai nama lengkap event,
murid memakai nama pendek dan tanpa catatan Guru. Tabel yang belum ada (basis lama) dibaca sebagai kosong.
"""
from __future__ import annotations

import datetime
import logging
import sqlite3
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

_log = logging.getLogger(__name__)

LABEL_HASIL: Dict[str, str] = {
    "emas": "Medali emas", "perak": "Medali perak", "perunggu": "Medali perunggu", "peserta": "Peserta"}
HASIL_RESMI: Tuple[str, ...] = tuple(LABEL_HASIL)
MAKS_CATATAN = 200
MAKS_PANJANG_OLEH = 64
_TANPA_TABEL = "no such table"
_SQL_BACA = ("SELECT h.event_id, h.siswa_id, h.hasil, h.catatan, h.dicatat_epoch, "
             "e.nama, e.nama_pendek, e.tanggal, e.status "
             "FROM lomba_hasil_resmi h JOIN lomba_event e ON e.id = h.event_id")
_URUT = "ORDER BY e.tanggal IS NULL, e.tanggal DESC, h.event_id"


@dataclass(frozen=True)
class HasilResmi:
    event_id: str
    siswa_id: int
    hasil: str
    catatan: Optional[str]
    dicatat_epoch: int
    nama: str
    nama_pendek: str
    tanggal: Optional[datetime.date]
    status: Optional[str] = None      # status event (`lomba_event.status`); None bila tidak dibaca


def periksa_hasil(hasil: str) -> str:
    """Hasil harus salah satu dari `HASIL_RESMI`; selain itu ValueError."""
    if hasil not in LABEL_HASIL:
        raise ValueError("hasil resmi tidak dikenal")
    return hasil


def bersihkan_catatan(mentah: str) -> Optional[str]:
    """Catatan tanpa spasi tepi; kosong menjadi None. Lebih dari `MAKS_CATATAN` atau berisi baris baru = ValueError."""
    teks = mentah.strip()
    if len(teks) > MAKS_CATATAN or not teks.isprintable():
        raise ValueError("catatan hasil tidak valid")
    return teks or None


def catat(kon, event_id: str, siswa_id: int, hasil: str, catatan: Optional[str], oleh: str, sekarang: int) -> None:
    """Simpan atau ganti hasil satu anak di satu event (upsert); id baris yang sudah ada tetap."""
    kon.execute(
        "INSERT INTO lomba_hasil_resmi(event_id, siswa_id, hasil, catatan, dicatat_oleh, dicatat_epoch) "
        "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(event_id, siswa_id) DO UPDATE SET "
        "hasil = excluded.hasil, catatan = excluded.catatan, dicatat_oleh = excluded.dicatat_oleh, "
        "dicatat_epoch = excluded.dicatat_epoch",
        (event_id, siswa_id, periksa_hasil(hasil), catatan, oleh[:MAKS_PANJANG_OLEH], sekarang))


def _dari_baris(baris) -> HasilResmi:
    tanggal = baris["tanggal"]
    return HasilResmi(
        event_id=baris["event_id"], siswa_id=int(baris["siswa_id"]), hasil=baris["hasil"],
        catatan=baris["catatan"], dicatat_epoch=int(baris["dicatat_epoch"]), nama=baris["nama"],
        nama_pendek=baris["nama_pendek"], status=baris["status"],
        tanggal=None if tanggal is None else datetime.date.fromisoformat(tanggal))


def _baca(kon, sql: str, arg: tuple) -> Tuple[HasilResmi, ...]:
    try:
        baris = kon.execute(sql, arg).fetchall()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        _log.warning("hasil resmi lomba belum ada di basis data ini")
        return ()
    return tuple(_dari_baris(b) for b in baris)


def untuk_siswa(kon, siswa_id: int) -> Tuple[HasilResmi, ...]:
    """Hasil resmi satu anak, terbaru dulu (tanggal event menurun)."""
    return _baca(kon, f"{_SQL_BACA} WHERE h.siswa_id = ? {_URUT}", (siswa_id,))


def untuk_event(kon, event_id: str) -> Dict[int, HasilResmi]:
    """Hasil resmi seluruh anak di satu event, dikunci per id anak."""
    return {h.siswa_id: h for h in _baca(kon, f"{_SQL_BACA} WHERE h.event_id = ? {_URUT}", (event_id,))}

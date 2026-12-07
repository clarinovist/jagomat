"""Kehadiran dan tanda "laporan terkirim" per pertemuan Mini untuk detail kelompok admin (baca-saja).

Membaca lewat pembaca guru yang sudah ada (mode=ro, tanpa tulis): jurnal `guru_pertemuan_dasar.terkini` dan catatan
sesi `guru_catatan_dasar.terkini_per_siswa`. Galat baca dicatat tanpa data lalu menjadi `None`, sehingga kolom tampil
kosong dan tidak mengarang angka. Hanya pertemuan yang sudah mulai dan tidak dibatalkan yang dibaca.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime
from typing import Dict, Iterable, Mapping, Optional, Sequence

import guru_catatan_dasar as catatan
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as jurnal

FORMAT_WAKTU = "%Y-%m-%dT%H:%M:%S"
STATUS_HADIR = "hadir"
STATUS_TERKIRIM = "terkirim"
KOSONG = {"hadir": None, "jumlah": None, "laporan": None}
_GALAT_BACA = (jurnal.GalatCatatan, catatan.GalatCatatanSesi, ValueError, OSError, sqlite3.Error)
_log = logging.getLogger(__name__)


def _sudah_mulai(mulai: str, kini: str) -> bool:
    return datetime.strptime(mulai, FORMAT_WAKTU) <= datetime.strptime(kini, FORMAT_WAKTU)


def _jurnal(kunci: str, mulai: str, path) -> Dict[str, Optional[int]]:
    try:
        hadir = jurnal.terkini(kunci, mulai, path=path)["hadir"]
    except _GALAT_BACA as galat:
        _log.warning("kehadiran pertemuan tidak terbaca: %s", type(galat).__name__)
        return {"hadir": None, "jumlah": None}
    return {"hadir": sum(1 for status in hadir.values() if status == STATUS_HADIR), "jumlah": len(hadir)}


def _laporan(kunci: str, mulai: str, siswa_ids: Sequence[int], path) -> Optional[bool]:
    try:
        versi = catatan.terkini_per_siswa(kunci, mulai, siswa_ids, path=path)
    except _GALAT_BACA as galat:
        _log.warning("laporan pertemuan tidak terbaca: %s", type(galat).__name__)
        return None
    return any(isi.get("status") == STATUS_TERKIRIM for isi in versi.values())


def _satu_pertemuan(kelompok_id: str, sesi: Mapping, siswa_ids: Sequence[int], path_jurnal, path_catatan) -> dict:
    try:
        kunci = aturan.kunci_pertemuan(kelompok_id, sesi["ke"])
    except ValueError:
        return dict(KOSONG)
    return {**_jurnal(kunci, sesi["mulai"], path_jurnal),
            "laporan": _laporan(kunci, sesi["mulai"], siswa_ids, path_catatan)}


def kehadiran_pertemuan(kelompok_id: str, sesi: Sequence[Mapping], siswa_ids: Iterable[int], kini: str, *,
                        path_jurnal=None, path_catatan=None) -> Dict[int, dict]:
    """{ke: {"hadir": int|None, "jumlah": int|None, "laporan": bool|None}} untuk pertemuan yang sudah mulai.

    `jumlah` = catatan kehadiran (status terakhir per anak) pada pertemuan itu; 0 bila belum ada jurnal.
    """
    siswa = list(siswa_ids)
    return {s["ke"]: _satu_pertemuan(kelompok_id, s, siswa, path_jurnal, path_catatan)
            for s in sesi if not s["dibatalkan"] and _sudah_mulai(s["mulai"], kini)}

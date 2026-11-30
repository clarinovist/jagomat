"""Peringatan "di luar jam tetap guru" untuk halaman admin. Baca saja: tanpa tulis berkas, tanpa mengubah jadwal.

Jadwal tetap hanya ACUAN di sini. Modul ini menandai pertemuan (kunci `luar_jam` pada dict sesi) dan slot Private
yang berada di luar jam tetap guru. Tidak pernah menolak penyimpanan. Gerbang mati, guru tanpa jadwal, dan galat baca
tidak menghasilkan tanda apa pun. Sejak tanggal mulai berlaku (F3), tiap pertemuan dibandingkan dengan jadwal yang
BERLAKU pada tanggal WIB-nya (`Linimasa`); pertemuan sebelum jadwal pertama berlaku tidak ditandai.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, List, Optional, Union

import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as dasar
import jadwal_dasar as jd

_log = logging.getLogger(__name__)

KUNCI_LUAR_JAM = "luar_jam"
# Durasi bawaan bila sesi tidak membawa kunci `menit`, dan durasi seluruh pertemuan slot Private (sesuai brief).
MENIT_PERTEMUAN_BAWAAN = 60


@dataclass(frozen=True)
class Linimasa:
    """Semua jadwal tetap guru yang disetujui (`aturan.linimasa`); blok per tanggal lewat `aturan.berlaku_pada`."""
    versi: tuple


def linimasa_aktif(guru_akun) -> Optional[Linimasa]:
    """Linimasa jadwal tetap guru; None bila gerbang mati, guru kosong, belum pernah berjadwal, atau galat baca."""
    if not aturan.guru_jadwal_tetap_aktif() or not guru_akun:
        return None
    try:
        versi = dasar.versi(guru_akun)
        return None if versi is None else Linimasa(aturan.linimasa(versi))
    except (dasar.GalatTetap, ValueError) as galat:
        _log.warning("jadwal tetap guru tidak bisa dibaca: %s", type(galat).__name__)
        return None


def _blok_di(jadwal, mulai_baku: str) -> Optional[tuple]:
    """Blok yang berlaku saat `mulai_baku`: Linimasa = per tanggal WIB; tuple blok = berlaku untuk semua tanggal."""
    if isinstance(jadwal, Linimasa):
        return aturan.berlaku_pada(jadwal.versi, jd.tanggal_wib(mulai_baku))
    return jadwal


def blok_aktif(guru_akun) -> Optional[tuple]:
    """Blok jadwal tetap dari putusan setuju TERAKHIR sebagai tuple terurut. None bila tidak ada.

    Abaikan tanggal mulai; untuk menandai pertemuan pakai `linimasa_aktif` (lewat `tandai` / `slot_luar_jam`).

    None: gerbang mati, guru kosong, guru belum punya jadwal aktif, atau galat baca (dicatat dengan nama tipe saja).
    Tuple kosong berarti jadwal aktif tanpa blok: semua pertemuan berada di luar jam.
    """
    if not aturan.guru_jadwal_tetap_aktif() or not guru_akun:
        return None
    try:
        aktif = dasar.aktif(guru_akun)
        if aktif is None:
            return None
        return aturan.urai_blok(aktif["blok"])
    except (dasar.GalatTetap, ValueError) as galat:
        _log.warning("jadwal tetap guru tidak bisa dibaca: %s", type(galat).__name__)
        return None


Jadwal = Union[Linimasa, tuple, None]


def _luar_jam_di(jadwal: Jadwal, mulai_baku: str, menit: int) -> bool:
    blok = None if jadwal is None else _blok_di(jadwal, mulai_baku)
    return blok is not None and aturan.luar_jam(blok, mulai_baku, menit)


def _sesi_luar_jam(sesi: dict, jadwal: Jadwal) -> bool:
    """Sesi dibatalkan tidak pernah ditandai; tanpa jadwal yang berlaku di tanggalnya berarti tidak ada peringatan."""
    if bool(sesi.get("dibatalkan")):
        return False
    return _luar_jam_di(jadwal, sesi["mulai"], sesi.get("menit", MENIT_PERTEMUAN_BAWAAN))


def tandai_dengan_blok(sesi: Iterable[dict], blok: Jadwal) -> List[dict]:
    """Salinan dict sesi dengan kunci `luar_jam`. Tidak membaca jadwal; dipakai bila jadwal sudah dibaca sekali.

    `blok`: Linimasa, tuple blok (berlaku semua tanggal), atau None (tanpa tanda)."""
    return [{**item, KUNCI_LUAR_JAM: _sesi_luar_jam(item, blok)} for item in sesi]


def tandai(sesi: Iterable[dict], guru_akun) -> List[dict]:
    """Tandai pertemuan milik guru. Membaca jadwal tetap tepat sekali untuk seluruh daftar."""
    return tandai_dengan_blok(sesi, linimasa_aktif(guru_akun))


def slot_luar_jam_dengan_blok(blok: Jadwal, mulai_baku: str) -> bool:
    """True bila satu saja dari delapan pertemuan slot (dimulai `mulai_baku`) berada di luar jadwal yang berlaku."""
    if blok is None:
        return False
    return any(_luar_jam_di(blok, waktu, MENIT_PERTEMUAN_BAWAAN) for waktu in jd.delapan_pertemuan(mulai_baku))


def slot_luar_jam(guru_akun, mulai_baku: str) -> bool:
    """True bila slot Private guru punya pertemuan di luar jam tetap yang berlaku pada tanggal pertemuan itu.

    False bila guru tanpa jadwal tetap atau gerbang mati.
    """
    return slot_luar_jam_dengan_blok(linimasa_aktif(guru_akun), mulai_baku)

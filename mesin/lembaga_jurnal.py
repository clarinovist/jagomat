"""Jurnal aksi lembaga (tabel `lembaga_jurnal`, append-only): jejak durable untuk admin.

Satu baris per aksi lembaga yang berhasil. Modul ini hanya menulis dan membaca tabelnya; transaksi
milik pemanggil (`admin_lembaga_http`), jadi baris jurnal dan aksi lembaga sama-sama terlihat atau
sama-sama tidak. Tanpa nama, data anak, atau kontak: id akun guru target dan admin pelaku, plus jumlah anak.
Waktu memakai DEFAULT tabel (WIB naif), sama dengan `pindah_siswa.dibuat`.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Optional, Tuple

import auth

AKSI_JURNAL = ("buat", "tambah", "lepas", "bubarkan", "koordinator_ganti")
BATAS_RIWAYAT = 20


@dataclass(frozen=True)
class Jejak:
    """Satu aksi lembaga yang sudah ditulis. `guru` = nama login guru target (diubah ke id saat dicatat)."""

    aksi: str
    lembaga_id: int
    guru: str
    jumlah_anak: int


@dataclass(frozen=True)
class EntriJurnal:
    id: int
    aksi: str
    lembaga_id: int
    guru_akun: Optional[str]
    oleh: str
    jumlah_anak: int
    dibuat: str


def _bilangan_id_sah(nilai) -> bool:
    return type(nilai) is int and nilai > 0


def _jumlah_sah(nilai) -> bool:
    return type(nilai) is int and nilai >= 0


def _validasi_catatan(aksi, lembaga_id, guru_akun, oleh, jumlah_anak) -> None:
    """Tolak isian tak sah sebelum menulis; penolakan tidak meninggalkan baris apa pun."""
    if aksi not in AKSI_JURNAL:
        raise ValueError("aksi jurnal tidak sah")
    if not _bilangan_id_sah(lembaga_id):
        raise ValueError("lembaga jurnal tidak sah")
    if guru_akun is not None and not auth.id_akun_sah(guru_akun):
        raise ValueError("guru jurnal tidak sah")
    if not auth.id_akun_sah(oleh):
        raise ValueError("pelaku jurnal tidak sah")
    if not _jumlah_sah(jumlah_anak):
        raise ValueError("jumlah anak jurnal tidak sah")


def catat(kon: sqlite3.Connection, *, aksi: str, lembaga_id: int, guru_akun: Optional[str],
          oleh: str, jumlah_anak: int) -> int:
    """Sisipkan satu baris jurnal di transaksi pemanggil (tanpa commit sendiri)."""
    _validasi_catatan(aksi, lembaga_id, guru_akun, oleh, jumlah_anak)
    return int(kon.execute(
        "INSERT INTO lembaga_jurnal (aksi, lembaga_id, guru_akun, oleh, jumlah_anak) VALUES (?,?,?,?,?)",
        (aksi, lembaga_id, guru_akun, oleh, jumlah_anak),
    ).lastrowid)


def terbaru(kon: sqlite3.Connection, lembaga_id: int,
            batas: int = BATAS_RIWAYAT) -> Tuple[EntriJurnal, ...]:
    """Aksi terakhir satu lembaga, terbaru dulu, paling banyak `batas`."""
    return tuple(
        EntriJurnal(int(r[0]), r[1], int(r[2]), r[3], r[4], int(r[5]), r[6])
        for r in kon.execute(
            "SELECT id, aksi, lembaga_id, guru_akun, oleh, jumlah_anak, dibuat "
            "FROM lembaga_jurnal WHERE lembaga_id = ? ORDER BY id DESC LIMIT ?",
            (lembaga_id, batas),
        )
    )

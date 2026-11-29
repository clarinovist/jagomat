"""Kode murid permanen `JM-XXX-XXX` (Fase 3 sisa mockup, keputusan Pemilik K-C 29 Nov 2026).

Satu anak satu kode, BUKAN rahasia (untuk mencari/menyebut murid di admin, tagihan, halaman orang tua, Panel Guru),
berbeda dari kode anak rahasia untuk penautan (`guru_tautan_kode`, hanya hash). Dibuat saat cek gratis pertama
(`cek_gratis.mulai`, di transaksi pemanggil) dan untuk anak lama lewat `kode_murid_backfill` (idempoten).
Tabel aditif `kode_murid` di latihan.db (schema.py tidak berubah; pola `pengaturan_les`/`wa_tanda`): kode UNIQUE,
tidak pernah diubah (trigger), ikut terhapus bersama anak (FK CASCADE + `hapus_siswa` eksplisit).
Alfabet tanpa 0/O/1/I/L; acak (`secrets`), bukan urut, jadi kode tidak membocorkan jumlah murid.
"""
from __future__ import annotations

import re
import secrets
import sqlite3
from typing import Dict, Iterable, Optional

TABEL = "kode_murid"
ALFABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
AWALAN = "JM"
PANJANG_ACAK = 6
MAKS_UPAYA = 8
_POLA_KODE = re.compile(r"JM-[%s]{3}-[%s]{3}" % (ALFABET, ALFABET))
DDL = (
    "CREATE TABLE IF NOT EXISTS kode_murid (\n"
    "    siswa_id INTEGER PRIMARY KEY REFERENCES siswa(id) ON DELETE CASCADE,\n"
    "    kode TEXT NOT NULL UNIQUE CHECK(length(kode) = 10 AND substr(kode, 1, 3) = 'JM-'),\n"
    "    dibuat TEXT NOT NULL\n"
    ")",
    "CREATE TRIGGER IF NOT EXISTS kode_murid_tetap BEFORE UPDATE ON kode_murid "
    "BEGIN SELECT RAISE(ABORT, 'kode murid tidak boleh diubah'); END",
)


def buat_kode() -> str:
    acak = "".join(secrets.choice(ALFABET) for _ in range(PANJANG_ACAK))
    return "%s-%s-%s" % (AWALAN, acak[:3], acak[3:])


def kode_sah(kode) -> bool:
    return type(kode) is str and _POLA_KODE.fullmatch(kode) is not None


def normal(teks) -> Optional[str]:
    """Isian cari -> kode kanonik, atau None. Huruf kecil, spasi, strip, dan tanpa awalan JM diterima."""
    if type(teks) is not str or len(teks) > 20:
        return None
    bersih = "".join(c for c in teks.upper() if c not in " -")
    if len(bersih) == PANJANG_ACAK + len(AWALAN) and bersih.startswith(AWALAN):
        bersih = bersih[len(AWALAN):]
    if len(bersih) != PANJANG_ACAK or any(c not in ALFABET for c in bersih):
        return None
    return "%s-%s-%s" % (AWALAN, bersih[:3], bersih[3:])


def ada_tabel(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def pasang(kon) -> None:
    for ddl in DDL:
        kon.execute(ddl)


def ambil(kon, siswa_id: int) -> Optional[str]:
    if not ada_tabel(kon):
        return None
    baris = kon.execute("SELECT kode FROM kode_murid WHERE siswa_id=?", (siswa_id,)).fetchone()
    return None if baris is None else baris[0]


def ambil_banyak(kon, siswa_ids: Iterable[int]) -> Dict[int, str]:
    ids = sorted({int(i) for i in siswa_ids})
    if not ids or not ada_tabel(kon):
        return {}
    hasil = {}
    for awal in range(0, len(ids), 500):
        potong = ids[awal:awal + 500]
        hasil.update({int(s): k for s, k in kon.execute(
            "SELECT siswa_id, kode FROM kode_murid WHERE siswa_id IN (%s)" % ",".join("?" * len(potong)), potong)})
    return hasil


def cari(kon, kode: str) -> Optional[int]:
    if not kode_sah(kode) or not ada_tabel(kon):
        return None
    baris = kon.execute("SELECT siswa_id FROM kode_murid WHERE kode=?", (kode,)).fetchone()
    return None if baris is None else int(baris[0])


def pastikan(kon, siswa_id: int, kini: str) -> str:
    """Kode anak ini; dibuat bila belum ada. Di transaksi tulis pemanggil (tanpa commit). Tabrakan UNIQUE diulang."""
    if type(siswa_id) is not int or siswa_id < 1:
        raise ValueError("siswa tidak sah")
    pasang(kon)
    ada = ambil(kon, siswa_id)
    if ada is not None:
        return ada
    for _ in range(MAKS_UPAYA):
        kode = buat_kode()
        try:
            kon.execute("INSERT INTO kode_murid (siswa_id, kode, dibuat) VALUES (?, ?, ?)", (siswa_id, kode, kini))
            return kode
        except sqlite3.IntegrityError:
            ada = ambil(kon, siswa_id)
            if ada is not None:
                return ada
    raise RuntimeError("kode murid tidak bisa dibuat")


def hapus_siswa(kon, siswa_ids) -> None:
    if not siswa_ids or not ada_tabel(kon):
        return
    kon.execute("DELETE FROM kode_murid WHERE siswa_id IN (%s)" % ",".join("?" for _ in siswa_ids), tuple(siswa_ids))

"""Catatan guru akhir paket (Fase 7 sisa mockup, keputusan Pemilik K-F 29 Nov 2026) untuk Laporan Perkembangan.

Tabel aditif append-only `catatan_akhir_paket` di guru-catatan.db (dibuat IF NOT EXISTS di transaksi tulisnya sendiri;
tidak menaikkan VERSI_SKEMA, validator backup cukup subset). Baris terbaru per order yang berlaku. Teks 1..600
karakter, tanpa karakter kontrol selain baris baru; escape saat tampil. Laporan terbit tanpa menunggu catatan (usulan
Claude, menunggu konfirmasi Pemilik): seksi catatan muncul setelah guru mengisi.
"""
from __future__ import annotations

import re
from typing import Dict, Iterable, Optional

import auth
import guru_catatan_dasar as catatan

TABEL = "catatan_akhir_paket"
MAKS = 600
_POLA_ORDER = re.compile(r"kor_[0-9a-f]{32}")
DDL = (
    "CREATE TABLE IF NOT EXISTS catatan_akhir_paket (\n"
    "  id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "  order_id TEXT NOT NULL CHECK(length(order_id)=36 AND substr(order_id,1,4)='kor_'),\n"
    "  siswa_id INTEGER NOT NULL CHECK(siswa_id>=1),\n"
    "  guru_akun TEXT NOT NULL CHECK(length(guru_akun)=37 AND substr(guru_akun,1,5)='akun_'),\n"
    "  teks TEXT NOT NULL CHECK(length(teks) BETWEEN 1 AND 600),\n"
    "  dibuat TEXT NOT NULL\n"
    ")",
    "CREATE INDEX IF NOT EXISTS idx_catatan_akhir_order ON catatan_akhir_paket(order_id, id)",
    "CREATE TRIGGER IF NOT EXISTS catatan_akhir_paket_tolak_ubah BEFORE UPDATE ON catatan_akhir_paket "
    "BEGIN SELECT RAISE(ABORT, 'catatan akhir paket hanya boleh ditambah'); END",
    "CREATE TRIGGER IF NOT EXISTS catatan_akhir_paket_tolak_hapus BEFORE DELETE ON catatan_akhir_paket "
    "BEGIN SELECT RAISE(ABORT, 'catatan akhir paket hanya boleh ditambah'); END",
)


def bersihkan(teks) -> str:
    if type(teks) is not str:
        raise ValueError("Catatan tidak sah.")
    bersih = teks.replace("\r\n", "\n").strip()
    if not 1 <= len(bersih) <= MAKS or any(ord(c) < 32 and c != "\n" for c in bersih):
        raise ValueError("Catatan wajib diisi, paling banyak %d karakter." % MAKS)
    return bersih


def simpan(order_id: str, siswa_id: int, guru_akun: str, teks, kini: str, *, path=None) -> None:
    if type(order_id) is not str or _POLA_ORDER.fullmatch(order_id) is None:
        raise ValueError("Order tidak sah.")
    if type(siswa_id) is not int or siswa_id < 1 or not auth.id_akun_sah(guru_akun):
        raise ValueError("Identitas tidak sah.")
    isi = bersihkan(teks)

    def _tulis(kon):
        for ddl in DDL:
            kon.execute(ddl)
        kon.execute("INSERT INTO catatan_akhir_paket (order_id, siswa_id, guru_akun, teks, dibuat) VALUES (?,?,?,?,?)",
                    (order_id, siswa_id, guru_akun, isi, kini))
    catatan.tulis(_tulis, path=path)


def terbaru(order_id: str, *, path=None) -> Optional[dict]:
    def _baca(kon):
        if not catatan.ada_tabel(kon, TABEL):
            return None
        b = kon.execute("SELECT teks, dibuat FROM catatan_akhir_paket WHERE order_id=? ORDER BY id DESC LIMIT 1",
                        (order_id,)).fetchone()
        return None if b is None else {"teks": b[0], "dibuat": b[1]}
    return catatan.baca(_baca, None, path=path)


def sudah_ada(order_ids: Iterable[str], *, path=None) -> Dict[str, bool]:
    ids = sorted(set(order_ids))

    def _baca(kon):
        if not ids or not catatan.ada_tabel(kon, TABEL):
            return set()
        return {b[0] for b in kon.execute("SELECT DISTINCT order_id FROM catatan_akhir_paket WHERE order_id IN (%s)"
                                          % ",".join("?" * len(ids)), ids)}
    ada = catatan.baca(_baca, set(), path=path)
    return {i: i in ada for i in ids}

"""Arsip penempatan yang dipensiunkan saat perpanjangan, supaya pertemuan lampau tetap punya guru dan anggota.

`jadwal_penempatan` hanya boleh satu baris per anak (trigger), jadi `jadwal_store` menghapus baris lama saat
perpanjangan; guru dan keanggotaan lama ikut hilang dari pertemuan yang belum sempat dicatat atau dihitung. Arsipnya
di guru-pertemuan.db (bukan jadwal-private.db: pemanggil perpanjangan bisa sudah memegang kunci tulisnya), tabel
aditif append-only di luar `TABEL_SKEMA` sehingga berkas lama tetap sah.

Pembaca pertemuan yang SUDAH mulai memakai CTE `riwayat` (`cte`): penempatan hidup (`sampai` NULL) ditambah arsip
terbaru tiap order yang tidak lagi punya penempatan hidup. Baris arsip hanya berlaku untuk pertemuan yang mulai
sebelum `sampai`. Daftar murid, tugas, profil anak, kuota, bentrok, dan pertemuan mendatang TIDAK memakai arsip.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from typing import Sequence, Tuple

import guru_pertemuan_dasar as berkas

_log = logging.getLogger(__name__)

# Syarat baris `riwayat p` berlaku untuk pertemuan `jadwal_pertemuan s`.
SESI_SEBELUM_SAMPAI = "(p.sampai IS NULL OR s.mulai < p.sampai)"

_PESAN_TOLAK = "arsip penempatan hanya boleh ditambah"
_DDL = (
    "CREATE TABLE IF NOT EXISTS penempatan_arsip (\n"
    "  id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "  order_id TEXT NOT NULL CHECK(length(order_id)=36 AND substr(order_id,1,4)='kor_'),\n"
    "  kelompok_id TEXT,\n"
    "  guru_id TEXT,\n"
    "  dibuat TEXT NOT NULL,\n"
    "  sampai TEXT NOT NULL\n"
    ")",
    "CREATE INDEX IF NOT EXISTS penempatan_arsip_order ON penempatan_arsip(order_id, id)",
    "CREATE TRIGGER IF NOT EXISTS penempatan_arsip_tolak_ubah BEFORE UPDATE ON penempatan_arsip "
    "BEGIN SELECT RAISE(ABORT, '%s'); END" % _PESAN_TOLAK,
    "CREATE TRIGGER IF NOT EXISTS penempatan_arsip_tolak_hapus BEFORE DELETE ON penempatan_arsip "
    "BEGIN SELECT RAISE(ABORT, '%s'); END" % _PESAN_TOLAK,
)
_SQL_HIDUP = "SELECT order_id, kelompok_id, guru_id, dibuat FROM jadwal_penempatan WHERE order_id IN (%s)"
_SQL_ARSIP = ("SELECT order_id, kelompok_id, guru_id, dibuat, sampai FROM penempatan_arsip "
              "WHERE id IN (SELECT MAX(id) FROM penempatan_arsip GROUP BY order_id)")
_CTE = (
    "WITH riwayat(order_id, kelompok_id, guru_id, dibuat, sampai) AS ("
    "SELECT order_id, kelompok_id, guru_id, dibuat, NULL FROM jadwal_penempatan "
    "UNION ALL SELECT json_extract(value,'$[0]'), json_extract(value,'$[1]'), json_extract(value,'$[2]'), "
    "json_extract(value,'$[3]'), json_extract(value,'$[4]') FROM json_each(?) "
    "WHERE json_extract(value,'$[0]') NOT IN (SELECT order_id FROM jadwal_penempatan)) "
)


def arsipkan(kon_admin, order_ids: Sequence[str], kini: str, *, path=None) -> None:
    """Salin penempatan `order_ids` yang akan dihapus, dengan `sampai` = `kini`. Tidak pernah melempar.

    Gagal = dicatat di log dan perpanjangan tetap jalan (pertemuan lampau order itu tidak lagi terbaca guru).
    """
    if not order_ids:
        return
    try:
        sql = _SQL_HIDUP % ",".join("?" * len(order_ids))
        baris = [(*b, kini) for b in kon_admin.execute(sql, tuple(order_ids))]
        with berkas.dengan_tulis(path) as kon:
            for ddl in _DDL:
                kon.execute(ddl)
            kon.executemany("INSERT INTO penempatan_arsip(order_id,kelompok_id,guru_id,dibuat,sampai) "
                            "VALUES(?,?,?,?,?)", baris)
    except (berkas.GalatCatatan, OSError, sqlite3.Error) as galat:
        _log.error("arsip penempatan tidak ditulis: %s", type(galat).__name__)


def _baris_arsip(kon) -> list:
    if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='penempatan_arsip'").fetchone() is None:
        return []
    return [list(b) for b in kon.execute(_SQL_ARSIP)]


def cte(path=None) -> Tuple[str, Tuple[str]]:
    """(awalan SQL `WITH riwayat(...)`, parameternya) untuk koneksi admin-control; parameter ini selalu PERTAMA.

    Berkas atau tabel arsip belum ada, atau tak terbaca = hanya penempatan hidup.
    """
    try:
        arsip = berkas.dengan_baca(path, [], _baris_arsip)
    except (berkas.GalatCatatan, OSError) as galat:
        _log.warning("arsip penempatan tidak terbaca: %s", type(galat).__name__)
        arsip = []
    return _CTE, (json.dumps(arsip),)

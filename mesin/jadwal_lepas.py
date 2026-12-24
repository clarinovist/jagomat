"""Lepas penempatan beserta pemadaman izin guru yang menempel pada id pertemuannya.

`jadwal_pertemuan.id` tanpa AUTOINCREMENT: delapan pertemuan Private yang dilepas membebaskan id yang lalu terpakai
anak berikutnya, sedangkan `sesi_pengganti` (jadwal-private.db, append-only) masih menunjuk id itu. Penandanya
(`pertemuan_dilepas`) ditulis di transaksi private yang dibuka SEBELUM admin-control (urutan kunci private ->
admin-control, sama dengan persetujuan jadwal private): lepas ditolak = penanda ikut rollback.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import List

import guru_pengganti_tawar as tawar
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_dasar as dasar
import pesanan_dasar as d

_log = logging.getLogger(__name__)


def _pertemuan_private(kon_admin, order_id: str) -> List[int]:
    """Id pertemuan milik order ini sendiri (Private). Order Mini = kosong: sesinya milik kelompok, tidak dihapus."""
    return [int(b[0]) for b in kon_admin.execute(
        "SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY id", (order_id,))]


def _tandai(kon_private, pertemuan_ids: List[int], oleh: str, kini: str) -> None:
    """Satu penanda per pertemuan yang punya baris override, dengan batas = id override terbesar saat ini."""
    batas = kon_private.execute("SELECT COALESCE(MAX(id), 0) FROM sesi_pengganti").fetchone()[0]
    for pertemuan_id in pertemuan_ids:
        kon_private.execute(
            "INSERT INTO pertemuan_dilepas (pertemuan_id, batas_pengganti, oleh, dibuat) SELECT ?, ?, ?, ? "
            "WHERE EXISTS(SELECT 1 FROM sesi_pengganti WHERE pertemuan_id=?)",
            (pertemuan_id, batas, oleh, kini, pertemuan_id))


def _batalkan_tawaran(pertemuan_ids: List[int], oleh: str, kini: str) -> None:
    """Sesudah lepas berhasil. Gagal dicatat di log; pelepasan yang sudah terjadi tidak digagalkan."""
    try:
        tawar.batalkan_untuk_pertemuan(pertemuan_ids, oleh, kini)
    except (tawar.GalatTawaran, sqlite3.Error, OSError) as galat:
        _log.error("tawaran pengganti untuk pertemuan yang dilepas tidak dibatalkan: %s", type(galat).__name__)


def lepas(kon_admin, admin_id, order_id, *, versi, sekarang, path=None) -> None:
    """Lepas penempatan (`js.lepas_penempatan`, galatnya merambat utuh) lalu padamkan izin guru dan tawarannya."""
    pelaku = d.periksa_pelaku(admin_id)
    order_id = dasar.periksa_order_id(order_id)
    kini = dasar.ke_baku(sekarang)
    if dsr.dengan_baca(path, lambda _kon: True, False):
        with dsr.dengan_tulis(path) as kon_private:
            ids = _pertemuan_private(kon_admin, order_id)
            _tandai(kon_private, ids, pelaku, kini)
            js.lepas_penempatan(kon_admin, pelaku, order_id, versi=versi, sekarang=sekarang)
    else:  # berkas private belum ada: belum pernah ada izin atau override
        ids = _pertemuan_private(kon_admin, order_id)
        js.lepas_penempatan(kon_admin, pelaku, order_id, versi=versi, sekarang=sekarang)
    _batalkan_tawaran(ids, pelaku, kini)

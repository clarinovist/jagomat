"""Label paket per anak untuk Panel Guru Lomba (mockup U6): "8× · sisa 5", "8×", atau "Akses gratis". Baca-saja.

Pemanggil sudah menyaring kepemilikan anak. Tanpa harga, kode tagihan, alasan akses gratis, atau nama admin.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Dict, Optional, Sequence

import lomba_paket_dasar as dasar
import lomba_paket_les as les
import schema_lomba_paket as sk

_log = logging.getLogger(__name__)
LABEL_GRATIS = "Akses gratis"
_SQL_PAKET = ("SELECT o.siswa_id,o.jenis,o.pertemuan,o.les_order FROM lombapaket_order o WHERE o.event_id=? AND "
              + sk.SQL_SUDAH_LUNAS + " AND NOT " + sk.SQL_DIREFUND + " ORDER BY o.dibuat,o.id")
_SQL_GRATIS = "SELECT siswa_id FROM lomba_akses_manual WHERE event_id=? AND dicabut IS NULL"


def _sisa(siswa_id: int, les_order: str, kini: str) -> Optional[int]:
    """Sisa pertemuan Private yang di-upgrade; None bila les itu sudah selesai atau jadwal tidak terbaca."""
    try:
        status = les.baca(siswa_id, kini)
    except les.GALAT_BACA as galat:
        _log.warning("sisa pertemuan lomba dilewati: %s", type(galat).__name__)
        return None
    return status.sisa if status.les_order == les_order else None


def label(kon, siswa_ids: Sequence[int], event_id: str, sekarang) -> Dict[int, str]:
    """Label per anak; anak tanpa paket lunas atau akses gratis tidak ada di hasil. DB tanpa tabel paket = kosong."""
    milik, kini = set(siswa_ids), dasar.h.ke_baku(sekarang)
    try:
        hasil = {b["siswa_id"]: LABEL_GRATIS for b in kon.execute(_SQL_GRATIS, (event_id,)) if b["siswa_id"] in milik}
        paket = [b for b in kon.execute(_SQL_PAKET, (event_id,)).fetchall() if b["siswa_id"] in milik]
    except sqlite3.OperationalError as galat:
        if "no such table" not in str(galat):
            raise
        return {}
    for b in paket:
        sisa = _sisa(b["siswa_id"], b["les_order"], kini) if b["jenis"] == sk.JENIS_UPGRADE else None
        hasil[b["siswa_id"]] = "%d×" % b["pertemuan"] + ("" if sisa is None else " · sisa %d" % sisa)
    return hasil

"""Nama anak untuk baris antrean Hari ini (baca-saja, hanya layar admin).

Nama ada di basis data belajar (tabel `siswa`). Galat baca menghasilkan kamus kosong dan pemanggil memakai nama
cadangan, supaya antrean Hari ini tidak jatuh karena pembacaan nama. Tidak menulis dan tidak memuat kontak.
"""
from __future__ import annotations

import logging
from typing import Dict, Iterable, Mapping

import database

_log = logging.getLogger(__name__)
NAMA_CADANGAN = "Anak #%d"


def nama_siswa(siswa_ids: Iterable[int]) -> Dict[int, str]:
    """{id siswa: nama} untuk id yang diminta; id tanpa baris tidak ada di kamus; galat baca = kamus kosong."""
    ids = sorted({int(i) for i in siswa_ids})
    if not ids:
        return {}
    try:
        with database.buka() as kon:
            tanda = ",".join("?" * len(ids))
            baris = kon.execute("SELECT id, nama FROM siswa WHERE id IN (%s)" % tanda, ids).fetchall()
    except Exception as galat:  # noqa: BLE001 - nama hanya tampilan; galat baca tidak boleh menjatuhkan antrean
        _log.warning("Nama anak untuk antrean tidak terbaca (%s); memakai nama cadangan", type(galat).__name__)
        return {}
    return {int(b["id"]): b["nama"] for b in baris}


def nama_anak(kamus: Mapping[int, str], siswa_id: int) -> str:
    """Nama dari kamus; bila tidak ada, nama cadangan dengan id siswa supaya baris tetap bisa dibedakan."""
    return kamus.get(siswa_id) or NAMA_CADANGAN % siswa_id

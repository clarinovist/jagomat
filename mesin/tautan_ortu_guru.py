"""Kirim ulang tautan orang tua oleh guru: hanya untuk anak yang diampu guru itu, dan TIDAK PERNAH memutar tautan.

Kepemilikan = `siswa.pemilik` berisi nama login guru (pola `lembaga_store._anak_guru`). Anak yang bukan miliknya dan
anak yang tidak ada sama-sama menghasilkan None, sehingga pemanggil tidak bisa membedakan keduanya. Bila anak belum
punya tautan sama sekali, tautan pertama dibuat (idempoten, bukan putar). Tidak ada rute guru di modul ini.
"""

from __future__ import annotations

from typing import Optional

import database
import tautan_ortu_dasar as dasar

ROLE_GURU = "guru"


def _diampu(kon, pengguna: str, siswa_id: int) -> bool:
    baris = kon.execute("SELECT 1 FROM siswa WHERE id = ? AND pemilik = ?", (siswa_id, pengguna)).fetchone()
    return baris is not None


def tautan_untuk_kirim_ulang(principal, siswa_id: int, *, path_db=None, path_tautan=None,
                             kini: Optional[str] = None) -> Optional[str]:
    """Token tautan anak yang diampu guru ini (tautan yang sama, tanpa putar), atau None bila tidak berhak."""
    if getattr(principal, "peran", None) != ROLE_GURU:
        return None
    with database.buka(path_db) as kon:
        if not _diampu(kon, principal.pengguna, siswa_id):
            return None
    return dasar.pastikan_tautan(siswa_id, principal.id_akun, path=path_tautan, kini=kini)

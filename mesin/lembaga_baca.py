"""Bacaan Lembaga untuk tampilan admin (SELECT saja).

Dipisah dari `lembaga_store` karena berkas `*store*` masuk sidik kontrak rilis (`deploy.PROBE_KONTRAK`); bacaan
tampilan yang tidak mengubah data tidak perlu menggeser kontrak.
"""
from __future__ import annotations

import sqlite3
from typing import Dict


def tanggal_anggota(kon: sqlite3.Connection) -> Dict[str, str]:
    """Waktu bergabung (`dibuat`, WIB naif) per guru anggota; baca saja. Satu guru hanya di satu lembaga."""
    return {guru: dibuat for guru, dibuat in kon.execute("SELECT guru, dibuat FROM anggota_lembaga")}

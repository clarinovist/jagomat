"""Schema/store privat Pendamping: ownership, versi, lifecycle, dan purge."""

from __future__ import annotations

from pathlib import Path
import sqlite3
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_schema  # noqa: E402
import assistant_store  # noqa: E402


AKUN_A = "akun_" + "a" * 32
AKUN_B = "akun_" + "b" * 32


@pytest.fixture()
def kon(tmp_path):
    path = tmp_path / "pendamping.db"
    assistant_schema.siapkan(path)
    with assistant_schema.buka(path) as koneksi:
        yield koneksi




def test_schema_lebih_baru_gagal_tertutup(tmp_path):
    path = tmp_path / "pendamping.db"
    with sqlite3.connect(path) as koneksi:
        koneksi.execute("PRAGMA user_version = 99")
    with pytest.raises(RuntimeError, match="lebih baru"):
        assistant_schema.siapkan(path)


def test_owner_wajib_dan_api_tidak_menerima_admin_bypass(kon):
    with pytest.raises(ValueError, match="account_id"):
        assistant_store.buat_chat(kon, "", "aktif", sekarang=100)
    with pytest.raises(TypeError):
        assistant_store.ambil_chat(kon, AKUN_A, "chat_x", peran="admin")





































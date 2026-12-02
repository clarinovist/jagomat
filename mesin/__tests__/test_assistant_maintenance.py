"""Pemeliharaan retensi Pendamping tidak membaca atau mencetak isi privat."""

import contextlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_maintenance  # noqa: E402
import assistant_schema  # noqa: E402
import assistant_store  # noqa: E402


AKUN = "akun_" + "a" * 32
MESIN = Path(__file__).resolve().parent.parent


def _buat_skema_v4(path):
    """Skema sebelum DROP tahap C: tabel Pendamping masih ada."""
    with contextlib.closing(sqlite3.connect(path)) as kon:
        assistant_schema._bangun_skema_sebelum_drop(kon)


def _versi(path):
    with contextlib.closing(sqlite3.connect(path)) as kon:
        return kon.execute("PRAGMA user_version").fetchone()[0]


def _tabel(path):
    with contextlib.closing(sqlite3.connect(path)) as kon:
        return {
            baris[0] for baris in kon.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }


def test_maintenance_idempoten_dan_memori_terkonfirmasi_tetap_ada(
    tmp_path, monkeypatch
):
    path = tmp_path / "pendamping.db"
    monkeypatch.setattr(assistant_schema, "BAWAAN", path)
    _buat_skema_v4(path)
    with assistant_schema.buka(path) as kon:
        chat = assistant_store.buat_chat(kon, AKUN, "aktif", sekarang=100)
        memori = assistant_store.tambah_memori(
            kon, AKUN, "Jawab singkat.", sumber_chat_id=chat.id,
            dikonfirmasi=True, sekarang=100,
        )
        operasi = assistant_store.mulai_operasi(
            kon, AKUN, chat.id, "req_gagal", consent_version=0,
            memory_version=1, context_version=0, sekarang=100,
        )
        assert assistant_store.gagalkan_operasi(
            kon, AKUN, operasi.request_id, sekarang=101
        )

    kini = 100 + assistant_store.RETENSI_CHAT_DETIK
    assert assistant_maintenance.jalankan(sekarang=kini) == (1, 1, 0)
    assert assistant_maintenance.jalankan(sekarang=kini) == (0, 0, 0)
    assert _versi(path) == 4  # pemeliharaan tidak menjalankan DROP
    with assistant_schema.buka(path) as kon:
        tersisa = assistant_store.daftar_memori(kon, AKUN)
        assert [item.id for item in tersisa] == [memori.id]
        assert tersisa[0].sumber_chat_id is None
        assert kon.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert kon.execute("PRAGMA foreign_key_check").fetchall() == []


def test_maintenance_setelah_drop_no_op_dan_tabel_tetap_tidak_ada(
    tmp_path, monkeypatch, capsys
):
    path = tmp_path / "pendamping.db"
    monkeypatch.setattr(assistant_schema, "BAWAAN", path)
    _buat_skema_v4(path)
    assistant_schema.siapkan(path)  # DROP tahap C yang sebenarnya
    tabel_sebelum = _tabel(path)

    monkeypatch.setattr(sys, "argv", ["assistant_maintenance"])
    assert assistant_maintenance.jalankan(sekarang=10**9) is None
    assistant_maintenance.main()

    assert capsys.readouterr().out.strip() == assistant_maintenance.PESAN_TABEL_DIHAPUS
    assert _versi(path) == assistant_schema.VERSI_SKEMA
    assert _tabel(path) == tabel_sebelum


def test_maintenance_tidak_membuat_berkas_bila_belum_ada(tmp_path, monkeypatch):
    path = tmp_path / "pendamping.db"
    monkeypatch.setattr(assistant_schema, "BAWAAN", path)

    assert assistant_maintenance.jalankan(sekarang=10**9) is None

    assert not path.exists()


def test_maintenance_proses_baru_keluar_nol_setelah_drop(tmp_path):
    path = tmp_path / "pendamping.db"
    assistant_schema.siapkan(path)
    env = {**os.environ, "PENDAMPING_BERKAS_DB": str(path)}

    hasil = subprocess.run(
        [sys.executable, "-m", "assistant_maintenance"],
        cwd=str(MESIN), env=env, capture_output=True, text=True,
        timeout=60, check=False,
    )

    assert hasil.returncode == 0, hasil.stderr
    assert assistant_maintenance.PESAN_TABEL_DIHAPUS in hasil.stdout
    assert hasil.stderr == ""

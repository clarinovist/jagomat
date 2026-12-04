"""Pembanding state belajar rehearsal (admin_backup): kolom tambahan migrasi aditif bukan perubahan data.

Regresi rilis 4 Des 2026: `lomba_event.keterangan` (ADD COLUMN) membuat rehearsal menolak bundle sah
("state belajar berubah selama rehearsal foto"). Perubahan isi kolom lama tetap harus terdeteksi. Data sintetis di tmp_path.
"""
import sqlite3

import admin_backup
import database
from test_lomba_skema_tidak_ikut import _buat_db_lama


def _db(tmp_path, ddl, baris):
    path = tmp_path / "belajar.db"
    with sqlite3.connect(path) as kon:
        kon.execute(ddl)
        kon.executemany("INSERT INTO t(a, b) VALUES (?, ?)", baris)
    return path


def test_kolom_tambahan_add_column_tidak_dianggap_perubahan(tmp_path):
    path = _db(tmp_path, "CREATE TABLE t(a INTEGER, b TEXT)", [(1, "x"), (2, "y")])
    awal = admin_backup._baris_belajar(path)
    with sqlite3.connect(path) as kon:
        kon.execute("ALTER TABLE t ADD COLUMN c TEXT")

    assert admin_backup._belajar_berubah(awal, admin_backup._baris_belajar(path)) is False


def test_nilai_kolom_lama_berubah_terdeteksi(tmp_path):
    path = _db(tmp_path, "CREATE TABLE t(a INTEGER, b TEXT)", [(1, "x"), (2, "y")])
    awal = admin_backup._baris_belajar(path)
    with sqlite3.connect(path) as kon:
        kon.execute("ALTER TABLE t ADD COLUMN c TEXT")
        kon.execute("UPDATE t SET b = 'z' WHERE a = 2")

    assert admin_backup._belajar_berubah(awal, admin_backup._baris_belajar(path)) is True


def test_baris_hilang_kolom_hilang_dan_tabel_hilang_terdeteksi(tmp_path):
    path = _db(tmp_path, "CREATE TABLE t(a INTEGER, b TEXT)", [(1, "x"), (2, "y")])
    awal = admin_backup._baris_belajar(path)
    with sqlite3.connect(path) as kon:
        kon.execute("DELETE FROM t WHERE a = 1")
    assert admin_backup._belajar_berubah(awal, admin_backup._baris_belajar(path)) is True

    kolom_hilang = {"t": (("a",), ((2,),))}
    assert admin_backup._belajar_berubah(awal, kolom_hilang) is True
    assert admin_backup._belajar_berubah(awal, {}) is True


def test_baris_tabel_pilih_hanya_tabel_yang_ada_dan_baca_saja(tmp_path):
    path = _db(tmp_path, "CREATE TABLE t(a INTEGER, b TEXT)", [(1, "x")])

    hasil = admin_backup._baris_tabel(path, ["t", "tidak_ada"])

    assert hasil == {"t": (("a", "b"), ((1, "x"),))}


def test_migrasi_lomba_4des_pada_db_lama_tidak_mengubah_state_belajar(tmp_path):
    path = tmp_path / "latihan.db"
    _buat_db_lama(path)
    awal = admin_backup._baris_belajar(path)

    database.siapkan(path)
    akhir = admin_backup._baris_belajar(path)

    assert "keterangan" in akhir["lomba_event"][0] and "keterangan" not in awal["lomba_event"][0]
    assert admin_backup._belajar_berubah(awal, akhir) is False

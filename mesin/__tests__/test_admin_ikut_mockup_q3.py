"""Q3 admin ikut mockup (8 Des 2026): daftar tunggu Mini ber-kelas dan calon Private belum masuk lembaga.

Data sintetis. Profil kelas dibaca dari koneksi sementara di memori (database.buka dipalsukan), tanpa DB nyata.
"""
import sqlite3
from contextlib import contextmanager
from types import SimpleNamespace

import database
import jadwal_admin_http as jah
import jadwal_admin_pages as ui

ORDER = "ord_tunggu_1"
SISWA = {ORDER: 7}


def _entri():
    return [SimpleNamespace(id=1, order_id=ORDER, urutan=1, dibuat="2026-11-28T03:00:00", sudah_ditempatkan=False)]


def _kon_profil(baris):
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE profil_belajar (siswa_id INTEGER PRIMARY KEY, kelas_sekolah INTEGER, revisi INTEGER)")
    kon.executemany("INSERT INTO profil_belajar (siswa_id, kelas_sekolah, revisi) VALUES (?, ?, 0)", baris)
    return kon


def _palsukan_db(monkeypatch, kon=None, galat=None):
    @contextmanager
    def buka(path=None):
        if galat is not None:
            raise galat
        yield kon

    monkeypatch.setattr(database, "buka", buka)


def test_daftar_tunggu_menulis_kelas_sebelum_tanggal_masuk():
    # Arrange
    kelas = {7: 4}

    # Act
    isi = ui.blok_tunggu(_entri(), {}, siswa=SISWA, nama_anak={7: "Anak Contoh 61"}, kelas_anak=kelas)

    # Assert
    assert "kelas 4 · masuk " in isi


def test_daftar_tunggu_tanpa_kelas_hanya_tanggal_masuk():
    # Arrange / Act
    isi = ui.blok_tunggu(_entri(), {}, siswa=SISWA, nama_anak={7: "Anak Contoh 61"}, kelas_anak={})

    # Assert
    assert "kelas 4" not in isi and "masuk " in isi


def test_kelas_anak_tunggu_hanya_mengambil_kelas_yang_sudah_diisi(monkeypatch):
    # Arrange
    _palsukan_db(monkeypatch, _kon_profil([(7, 4), (8, None)]))

    # Act
    hasil = jah._kelas_anak_tunggu([7, 8])

    # Assert
    assert hasil == {7: 4}


def test_galat_baca_profil_membuat_daftar_tunggu_tanpa_kelas(monkeypatch):
    # Arrange
    _palsukan_db(monkeypatch, galat=sqlite3.OperationalError("no such table: profil_belajar"))

    # Act
    hasil = jah._kelas_anak_tunggu([7])

    # Assert
    assert hasil == {}


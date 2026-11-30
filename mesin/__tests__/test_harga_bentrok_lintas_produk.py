"""Penjaga nominal kembar lintas produk saat MENYIMPAN harga kelas (MEDIUM #1 security-review 30 Nov 2026).

Harga harian ada di latihan.db, harga kelas/Peta di admin-control.db. Jalur ubah harga kelas wajib membaca harga
harian secara KETAT: gagal baca tidak boleh jatuh ke bawaan, karena harga live yang berbeda bisa membuat pita
nominal beririsan lolos. Data sintetis, DB temp.
"""
from __future__ import annotations

import sqlite3

import pytest

import database
import harga
import pengaturan_les as pl
from harga_kit import ADMIN, SEKARANG, siapkan_db_harga

KINI = SEKARANG
HARIAN = 39_000
TAHUNAN = 299_000


@pytest.fixture
def db_admin(tmp_path):
    return siapkan_db_harga(tmp_path)


@pytest.fixture
def db_latihan(tmp_path, monkeypatch):
    jalur = tmp_path / "latihan.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _atur_harian(jalur, tahunan=TAHUNAN):
    """Tulis lewat domain (tabel pengaturan_les dibuat saat perubahan pertama), bukan INSERT mentah."""
    with database.buka(jalur) as kon:
        pl.simpan(kon, {pl.KUNCI_HARGA_HARIAN["tahunan"]: str(tahunan)}, "uji", KINI)


def _riwayat(path):
    with sqlite3.connect(path) as kon:
        return kon.execute("SELECT COUNT(*) FROM harga_riwayat").fetchone()[0]


# --- pembacaan ketat ---------------------------------------------------------------------------

def test_harga_harian_ketat_membaca_nilai_tersimpan(db_latihan):
    _atur_harian(db_latihan, 305_000)
    assert pl.harga_harian_ketat() == {"bulanan": HARIAN, "tahunan": 305_000}


def test_harga_harian_ketat_berkas_tidak_ada_memakai_bawaan(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "BAWAAN", tmp_path / "belum-ada.db")
    assert pl.harga_harian_ketat() == {"bulanan": HARIAN, "tahunan": TAHUNAN}


def test_harga_harian_ketat_berkas_rusak_melempar_oserror(tmp_path, monkeypatch):
    rusak = tmp_path / "latihan.db"
    rusak.write_bytes(b"bukan basis data sqlite")
    monkeypatch.setattr(database, "BAWAAN", rusak)
    with pytest.raises(OSError, match="harga harian tidak terbaca"):
        pl.harga_harian_ketat()


# --- ubah harga kelas --------------------------------------------------------------------------

def test_ubah_harga_kelas_menolak_nominal_yang_sama_dengan_tahunan(db_admin, db_latihan):
    with pytest.raises(ValueError, match="beririsan"):
        harga.ubah_harga(db_admin, "mini", TAHUNAN, 300_000, ADMIN, KINI)
    assert _riwayat(db_admin) == 0


def test_ubah_harga_kelas_memakai_harga_harian_live_bukan_bawaan(db_admin, db_latihan):
    # Harga live tahunan 300.000; kandidat Mini 300.000 bertabrakan walau bawaan (299.000) tidak.
    _atur_harian(db_latihan, 300_000)
    with pytest.raises(ValueError, match="beririsan"):
        harga.ubah_harga(db_admin, "mini", 300_000, 300_000, ADMIN, KINI)
    assert _riwayat(db_admin) == 0


def test_ubah_harga_kelas_gagal_baca_harian_ditolak_tanpa_tulis(db_admin, tmp_path, monkeypatch):
    rusak = tmp_path / "latihan.db"
    rusak.write_bytes(b"bukan basis data sqlite")
    monkeypatch.setattr(database, "BAWAAN", rusak)
    with pytest.raises(OSError, match="harga harian tidak terbaca"):
        harga.ubah_harga(db_admin, "mini", 310_000, 300_000, ADMIN, KINI)
    assert _riwayat(db_admin) == 0


def test_ubah_harga_kelas_harga_aman_tetap_tersimpan(db_admin, db_latihan):
    hasil = harga.ubah_harga(db_admin, "mini", 310_000, 300_000, ADMIN, KINI)
    assert (hasil.lama, hasil.baru) == (300_000, 310_000)
    assert _riwayat(db_admin) == 1

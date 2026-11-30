"""Streak hari Latihan Harian (E2, keputusan Pemilik 30 Nov 2026: streak hari saja, tanpa target/bonus XP). Data sintetis."""
from __future__ import annotations

import sqlite3

import harian_beruntun
import harian_waktu

SEKARANG = 1_790_000_000


def _kon():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE harian_sesi (id INTEGER PRIMARY KEY, siswa_id INTEGER)")
    kon.execute("CREATE TABLE harian_jawaban (sesi_id INTEGER, dijawab_epoch INTEGER)")
    kon.execute("INSERT INTO harian_sesi VALUES (1, 1)")
    kon.execute("INSERT INTO harian_sesi VALUES (2, 2)")
    return kon


def _pada(hari_lalu: int) -> int:
    """Epoch 01.00 WIB pada hari WIB `hari_lalu` hari sebelum hari ini."""
    return harian_waktu.awal_hari_wib(SEKARANG) - hari_lalu * 86_400 + 3_600


def _jawab(kon, siswa_sesi=1, hari=()):
    for n in hari:
        kon.execute("INSERT INTO harian_jawaban VALUES (?, ?)", (siswa_sesi, _pada(n)))


def test_tiga_hari_beruntun_termasuk_hari_ini():
    kon = _kon()
    _jawab(kon, hari=(0, 1, 2))
    assert harian_beruntun.hari(kon, 1, SEKARANG) == 3


def test_belum_latihan_hari_ini_tetapi_kemarin_tetap_dihitung():
    kon = _kon()
    _jawab(kon, hari=(1, 2, 3))
    assert harian_beruntun.hari(kon, 1, SEKARANG) == 3


def test_bolong_memutus_streak_dan_hanya_kemarin_satu():
    kon = _kon()
    _jawab(kon, hari=(0, 2, 3))
    assert harian_beruntun.hari(kon, 1, SEKARANG) == 1
    kon2 = _kon()
    _jawab(kon2, hari=(1, 3))
    assert harian_beruntun.hari(kon2, 1, SEKARANG) == 1
    kon3 = _kon()
    _jawab(kon3, hari=(2, 3))
    assert harian_beruntun.hari(kon3, 1, SEKARANG) == 0


def test_anak_lain_tidak_ikut_dan_tabel_absen_aman():
    kon = _kon()
    _jawab(kon, siswa_sesi=2, hari=(0, 1))
    assert harian_beruntun.hari(kon, 1, SEKARANG) == 0
    kosong = sqlite3.connect(":memory:")
    assert harian_beruntun.hari(kosong, 1, SEKARANG) == 0

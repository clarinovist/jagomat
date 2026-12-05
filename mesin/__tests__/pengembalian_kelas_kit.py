"""Bantuan uji refund kelas (`pengembalian_kelas`): DB sintetis dengan ledger, jadwal, order lunas, dan penempatan.

Data sintetis saja (akun, guru, dan anak fiktif). Dipakai tes skema, domain, efek, dan mutasi.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pytest

import jadwal_store as js
import pesanan
import schema_jadwal
import schema_pengembalian_kelas as spk
from kelas_kit import ADMIN, lunas, siapkan_db_kelas

GURU = "akun_%032x" % 0xC1
OPERASI = "op-sintetis-0001"
TANGGAL = "2026-11-22"  # 09.00 WIB (02.00 UTC): sesi ke-1 sudah dimulai saat refund
JAM = "09:00"
SEBELUM_REFUND = "2026-11-22T12:00:00"
REFUND = "2026-11-23T00:00:00"
SESUDAH_REFUND = "2026-11-23T01:00:00"
SESUDAH_UPLOAD = "2026-11-20T09:30:00"
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"


def siapkan_db_refund(tmp_path):
    """DB sintetis: pesanan, transfer, kelas, jadwal, lalu ledger pengembalian (migrasi eksplisit)."""
    path = siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    spk.migrasikan(path)
    return path


@pytest.fixture
def db_refund(tmp_path):
    return siapkan_db_refund(tmp_path)


@pytest.fixture
def kon_refund(db_refund):
    with pesanan.buka(db_refund, tulis_data=True) as koneksi:
        yield koneksi


def privat_berjalan(kon, n=1):
    """Order Private lunas (anak `n`) yang sudah ditempatkan ke GURU: 8 pertemuan, sesi ke-1 pada TANGGAL."""
    oid = lunas(kon, siswa=n, paket="private", n=n).order_id
    js.tempatkan(kon, ADMIN, oid, guru_id=GURU, tanggal=TANGGAL, jam=JAM, sekarang=SESUDAH_UPLOAD)
    return oid


def nominal_tagihan(kon, oid):
    return int(kon.execute("SELECT nominal FROM kelas_tagihan WHERE order_id=?", (oid,)).fetchone()[0])


def pertemuan(kon, oid):
    """(id, mulai, dibatalkan) pertemuan order, urut mulai."""
    return [tuple(r) for r in kon.execute(
        "SELECT id,mulai,dibatalkan FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai", (oid,))]


def baris_tabel(kon, tabel):
    return [tuple(r) for r in kon.execute("SELECT * FROM %s ORDER BY rowid" % tabel)]


def geser_hari(waktu, hari):
    return (datetime.strptime(waktu, FORMAT_BAKU) + timedelta(days=hari)).strftime(FORMAT_BAKU)

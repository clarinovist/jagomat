"""Daftar dan detail anak di admin: paket kelas yang direfund tidak lagi tampil aktif (temuan security review 5 Des 2026).

Data sintetis lewat pengembalian_kelas_kit.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_baca as aab  # noqa: E402
import pengembalian_kelas as pk  # noqa: E402
from kelas_kit import ADMIN  # noqa: E402
from pengembalian_kelas_kit import (  # noqa: E402,F401
    OPERASI, REFUND, SEBELUM_REFUND, SESUDAH_REFUND, db_refund, kon_refund, privat_berjalan)

SISWA = 1


def _paket(kon, kini):
    orders, gagal = aab._order_semua(kon, [SISWA], kini)
    assert gagal is False
    return orders[SISWA], aab._ringkas_paket(orders[SISWA], kini)


def test_paket_aktif_sebelum_refund_sebagai_kontrol(kon_refund):
    privat_berjalan(kon_refund, n=SISWA)
    _, paket = _paket(kon_refund, SEBELUM_REFUND)
    assert paket["status"] in (aab.PAKET_AKTIF, aab.PAKET_SEGERA)


def test_paket_direfund_tidak_tampil_aktif_atau_segera(kon_refund):
    oid = privat_berjalan(kon_refund, n=SISWA)
    pk.catat_refund_kelas(kon_refund, oid, OPERASI, ADMIN, "kebijakan", REFUND)
    orders, paket = _paket(kon_refund, SESUDAH_REFUND)
    assert [o["direfund"] for o in orders] == [True]
    assert paket["status"] not in (aab.PAKET_AKTIF, aab.PAKET_SEGERA)


def test_refund_yang_belum_berlaku_belum_menghentikan_tampilan(kon_refund):
    oid = privat_berjalan(kon_refund, n=SISWA)
    pk.catat_refund_kelas(kon_refund, oid, OPERASI, ADMIN, "kebijakan", REFUND)
    orders, _ = _paket(kon_refund, SEBELUM_REFUND)
    assert [o["direfund"] for o in orders] == [False]

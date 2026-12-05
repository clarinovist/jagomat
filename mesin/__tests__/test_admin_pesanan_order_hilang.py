"""Follow-up F1: order yang hilang saat dibaca (PesananTidakDitemukan) dijawab 404 identik, bukan 503.

Yang dibuktikan: Detail order dan Detail tagihan memakai 404 yang sama dengan rute tak dikenal (tanpa membocorkan
keberadaan order). Galat baca lain (sqlite3.Error) tetap 503 "tidak siap". Data sintetis dan provider palsu.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pesanan  # noqa: E402
import pesanan_refund_nominal as refund_nominal  # noqa: E402
from admin_pesanan_kit import TAK_ADA, alamat_detail, login_admin, minta_admin, order_bayar  # noqa: E402
from admin_tagihan_pages import RUTE_TAGIHAN  # noqa: E402
from pesanan_http_kit import bayar, jam, keluarga, server, tertutup  # noqa: E402,F401


@pytest.fixture()
def admin(bayar):
    return login_admin(bayar)


def _tidak_ditemukan(kon, order_id):
    raise pesanan.PesananTidakDitemukan()


def _galat_sqlite(kon, order_id):
    raise sqlite3.OperationalError("database terkunci (sintetis)")


def _alamat_tagihan(order_id: str) -> str:
    return "%s?kode=%s" % (RUTE_TAGIHAN, order_id)


def test_detail_order_yang_hilang_saat_dibaca_dijawab_404_identik_dengan_rute_tak_dikenal(bayar, admin, monkeypatch):
    # Arrange
    order, _trx = order_bayar(bayar)
    monkeypatch.setattr(refund_nominal, "rupiah_order", _tidak_ditemukan)

    # Act
    kode, isi, _t = minta_admin(bayar, alamat_detail(order["order_id"]), admin)
    kode_asing, isi_asing, _t2 = minta_admin(bayar, TAK_ADA, admin)

    # Assert
    assert kode == 404 and kode_asing == 404
    assert isi == isi_asing


def test_detail_tagihan_yang_hilang_saat_dibaca_dijawab_404_identik_dengan_rute_tak_dikenal(bayar, admin, monkeypatch):
    # Arrange
    order, _trx = order_bayar(bayar)
    monkeypatch.setattr(refund_nominal, "rupiah_order", _tidak_ditemukan)

    # Act
    kode, isi, _t = minta_admin(bayar, _alamat_tagihan(order["order_id"]), admin)
    kode_asing, isi_asing, _t2 = minta_admin(bayar, TAK_ADA, admin)

    # Assert
    assert kode == 404 and kode_asing == 404
    assert isi == isi_asing


@pytest.mark.parametrize("alamat_fn", [alamat_detail, _alamat_tagihan], ids=["detail-order", "detail-tagihan"])
def test_galat_sqlite_saat_membaca_tetap_503_halaman_tidak_siap(bayar, admin, monkeypatch, alamat_fn):
    # Arrange
    order, _trx = order_bayar(bayar)
    monkeypatch.setattr(refund_nominal, "rupiah_order", _galat_sqlite)

    # Act
    kode, _isi, _t = minta_admin(bayar, alamat_fn(order["order_id"]), admin)

    # Assert
    assert kode == 503

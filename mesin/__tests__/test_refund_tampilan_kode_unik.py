"""Follow-up F2 dan F3 refund Peta: petunjuk nominal menyebut jumlah yang ditransfer bila ada kode unik (F2), dan
Detail tagihan menampilkan baris "Uang kembali" seperti Detail order (F3).

Batas refund tetap tagihan (keputusan pengguna). Data sintetis; provider palsu dari pesanan_http_kit dan
admin_transfer_kit. Nominal pembanding diambil dari pembacaan ledger yang sama dengan halaman.
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pesanan_detail_pages as dui  # noqa: E402
import admin_store  # noqa: E402
import pesanan_admin_order  # noqa: E402
import pesanan_alur as alur  # noqa: E402
import pesanan_refund_nominal as refund_nominal  # noqa: E402
import schema_refund  # noqa: E402
import schema_refund_nominal as srn  # noqa: E402
import schema_transfer  # noqa: E402
from admin_pesanan_kit import REFUND, alamat_detail, kirim_dari_detail, login_admin, minta_admin, order_lunas  # noqa: E402
from admin_tagihan_pages import RUTE_TAGIHAN  # noqa: E402
from admin_transfer_kit import SETUJUI, kirim_putusan, order_menunggu  # noqa: E402
from pesanan_http_kit import bayar, jam, keluarga, ledger, server, tertutup  # noqa: E402,F401
from pesanan_transfer_http_kit import transfer  # noqa: E402,F401
from pesanan_transfer_pages import rupiah  # noqa: E402


@pytest.fixture()
def admin(bayar):
    return login_admin(bayar)


@pytest.fixture()
def lunas_qris(bayar, admin):
    schema_transfer.migrasikan(admin_store.BAWAAN)
    schema_refund.migrasikan(admin_store.BAWAAN)
    order, _trx = order_lunas(bayar, admin)
    return order["order_id"]


@pytest.fixture()
def lunas_transfer(transfer, admin):
    """Order Peta lunas lewat transfer: nominal transfer memuat kode unik sehingga berbeda dari tagihan."""
    schema_transfer.migrasikan(admin_store.BAWAAN)
    schema_refund.migrasikan(admin_store.BAWAAN)
    order_id = order_menunggu(transfer)
    assert kirim_putusan(transfer, admin, SETUJUI, order_id)[0] == 303
    return order_id


def _tagihan(order_id):
    with ledger() as kon:
        return refund_nominal.rupiah_order(kon, order_id)


def _nominal_transfer(order_id):
    with ledger() as kon:
        return pesanan_admin_order.detail_order(kon, order_id, alur.waktu_sekarang())["nominal"]


def _alamat_tagihan(order_id):
    return "%s?kode=%s" % (RUTE_TAGIHAN, order_id)


def _isi(bayar, admin, alamat):
    kode, isi, _t = minta_admin(bayar, alamat, admin)
    assert kode == 200
    return isi


def _kirim_refund(bayar, admin, order_id, *, ganti=None):
    return kirim_dari_detail(bayar, admin, REFUND, order_id, ganti=ganti)


def _escape(teks):
    return html.escape(teks, quote=True)


def test_petunjuk_refund_transfer_kode_unik_menyebut_jumlah_yang_ditransfer(bayar, admin, lunas_transfer):
    # Arrange
    tagihan = _tagihan(lunas_transfer)
    nominal = _nominal_transfer(lunas_transfer)
    assert nominal is not None and nominal != tagihan

    # Act
    isi = _isi(bayar, admin, alamat_detail(lunas_transfer))

    # Assert
    teks = ("Boleh sebagian, paling banyak %s (tagihan). Orang tua mentransfer %s termasuk kode unik; "
            "selisihnya dikembalikan di luar aplikasi bila perlu.") % (rupiah(tagihan), rupiah(nominal))
    assert _escape(teks) in isi


def test_petunjuk_refund_transfer_kode_unik_juga_tampil_di_detail_tagihan(bayar, admin, lunas_transfer):
    # Arrange
    tagihan = _tagihan(lunas_transfer)
    nominal = _nominal_transfer(lunas_transfer)

    # Act
    isi = _isi(bayar, admin, _alamat_tagihan(lunas_transfer))

    # Assert
    teks = ("Boleh sebagian, paling banyak %s (tagihan). Orang tua mentransfer %s termasuk kode unik; "
            "selisihnya dikembalikan di luar aplikasi bila perlu.") % (rupiah(tagihan), rupiah(nominal))
    assert _escape(teks) in isi


def test_petunjuk_refund_qris_tanpa_kode_unik_tetap_seperti_semula(bayar, admin, lunas_qris):
    # Arrange
    tagihan = _tagihan(lunas_qris)

    # Act
    isi = _isi(bayar, admin, alamat_detail(lunas_qris))

    # Assert
    assert _escape("Boleh sebagian, paling banyak %s." % rupiah(tagihan)) in isi
    assert "kode unik" not in isi


def test_detail_tagihan_refund_sebagian_menampilkan_uang_kembali_seperti_detail_order(bayar, admin, lunas_qris):
    # Arrange
    srn.migrasikan(admin_store.BAWAAN)
    nominal = _tagihan(lunas_qris) - 1000
    kode, _hal, _t = _kirim_refund(bayar, admin, lunas_qris, ganti={"nominal": str(nominal)})
    assert kode == 303

    # Act
    isi = _isi(bayar, admin, _alamat_tagihan(lunas_qris))

    # Assert
    assert "Uang kembali" in isi
    assert _escape("Dikembalikan %s (sebagian)" % rupiah(nominal)) in isi


def test_detail_tagihan_refund_penuh_menampilkan_dikembalikan_penuh(bayar, admin, lunas_qris):
    # Arrange
    kode, _hal, _t = _kirim_refund(bayar, admin, lunas_qris)
    assert kode == 303

    # Act
    isi = _isi(bayar, admin, _alamat_tagihan(lunas_qris))

    # Assert
    assert "Uang kembali" in isi and "Dikembalikan penuh" in isi

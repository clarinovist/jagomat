"""HTTP refund Peta dengan nominal sebagian dan centang transfer balik (K1b).

Yang dibuktikan: centang dan nominal diperiksa server sebelum tulisan; nominal sebagian tersimpan di `nominal_refund`
hanya bila tabel terpasang (fail-closed 503 bila belum); nominal sama tagihan = penuh tanpa baris nominal; replay
identik = no-op, beda = 409; Detail order menampilkan "Uang kembali". Data sintetis (provider palsu dari pesanan_http_kit).
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pesanan_detail_pages as dui  # noqa: E402
import admin_store  # noqa: E402
import pesanan_refund_nominal as refund_nominal  # noqa: E402
import schema_refund  # noqa: E402
import schema_refund_nominal as srn  # noqa: E402
import schema_transfer  # noqa: E402
from admin_pesanan_kit import (  # noqa: E402
    REFUND, alamat_detail, baris_refund, hasil_dari, kirim_aksi, kirim_dari_detail, login_admin, minta_admin,
    order_lunas,
)
from pesanan_http_kit import bayar, jam, keluarga, ledger, server, tertutup  # noqa: E402,F401
from pesanan_transfer_pages import rupiah  # noqa: E402


@pytest.fixture()
def admin(bayar):
    return login_admin(bayar)


@pytest.fixture()
def lunas(bayar, admin):
    """Order Peta lunas (QRIS, provider palsu). Ledger transfer + refund terpasang; tabel nominal BELUM dipasang."""
    schema_transfer.migrasikan(admin_store.BAWAAN)
    schema_refund.migrasikan(admin_store.BAWAAN)
    order, _trx = order_lunas(bayar, admin)
    return order["order_id"]


def _pasang_nominal():
    srn.migrasikan(admin_store.BAWAAN)


def _tagihan(order_id):
    with ledger() as kon:
        return refund_nominal.rupiah_order(kon, order_id)


def _nominal_baris():
    with ledger() as kon:
        if not srn.terpasang(kon):
            return []
        return [tuple(r) for r in kon.execute("SELECT order_id,nominal FROM nominal_refund")]


def _kirim(bayar, admin, order_id, *, ganti=None, hapus=()):
    return kirim_dari_detail(bayar, admin, REFUND, order_id, ganti=ganti, hapus=hapus)


def _detail(bayar, admin, order_id):
    kode, isi, _t = minta_admin(bayar, alamat_detail(order_id), admin)
    assert kode == 200
    return isi


def _sudah_escape(teks):
    return html.escape(teks, quote=True)


def test_form_refund_memuat_nominal_bawaan_tagihan_dan_centang_wajib(bayar, admin, lunas):
    isi = _detail(bayar, admin, lunas)
    tagihan = _tagihan(lunas)
    assert 'name="nominal"' in isi and 'value="%d"' % tagihan in isi
    assert _sudah_escape(dui.COPY_PETUNJUK_NOMINAL % rupiah(tagihan)) in isi
    assert '<input type="checkbox" name="transfer_balik" value="1" required>' in isi


def test_centang_transfer_balik_tidak_ada_ditolak_400_tanpa_tulis(bayar, admin, lunas):
    kode, isi, _t = _kirim(bayar, admin, lunas, hapus=("transfer_balik",))
    assert kode == 400 and _sudah_escape(dui.COPY_GALAT_TRANSFER_BALIK) in isi
    assert baris_refund() == []


@pytest.mark.parametrize("centang", ["0", "on", ""])
def test_centang_selain_satu_ditolak_400_tanpa_tulis(bayar, admin, lunas, centang):
    _pasang_nominal()
    kode, _isi, _t = _kirim(bayar, admin, lunas, ganti={"transfer_balik": centang})
    assert kode == 400
    assert baris_refund() == [] and _nominal_baris() == []


@pytest.mark.parametrize("nominal", ["0", "-5", "abc", "1.000", "1,5", "1 000"])
def test_nominal_bukan_bilangan_bulat_ditolak_400_tanpa_tulis(bayar, admin, lunas, nominal):
    _pasang_nominal()
    kode, isi, _t = _kirim(bayar, admin, lunas, ganti={"nominal": nominal})
    assert kode == 400 and _sudah_escape(dui.COPY_GALAT_NOMINAL) in isi
    assert baris_refund() == [] and _nominal_baris() == []


def test_nominal_melebihi_tagihan_ditolak_400_tanpa_tulis(bayar, admin, lunas):
    _pasang_nominal()
    kode, isi, _t = _kirim(bayar, admin, lunas, ganti={"nominal": str(_tagihan(lunas) + 1)})
    assert kode == 400 and _sudah_escape(dui.COPY_GALAT_NOMINAL) in isi
    assert baris_refund() == [] and _nominal_baris() == []


def test_nominal_sebagian_tersimpan_dan_detail_menampilkan_sebagian(bayar, admin, lunas):
    _pasang_nominal()
    sebagian = _tagihan(lunas) - 1000
    kode, _i, tajuk = _kirim(bayar, admin, lunas, ganti={"nominal": str(sebagian)})
    assert (kode, hasil_dari(tajuk, lunas)) == (303, "refund_dicatat")
    assert _nominal_baris() == [(lunas, sebagian)]
    (baris,) = baris_refund()
    assert baris["catatan_kode"] == "permintaan_pembeli"
    isi = _detail(bayar, admin, lunas)
    assert _sudah_escape(dui.COPY_DIKEMBALIKAN_SEBAGIAN % rupiah(sebagian)) in isi


def test_nominal_sama_tagihan_dicatat_penuh_tanpa_baris_nominal(bayar, admin, lunas):
    _pasang_nominal()
    kode, _i, tajuk = _kirim(bayar, admin, lunas, ganti={"nominal": str(_tagihan(lunas))})
    assert (kode, hasil_dari(tajuk, lunas)) == (303, "refund_dicatat")
    assert _nominal_baris() == []
    assert dui.COPY_DIKEMBALIKAN_PENUH in _detail(bayar, admin, lunas)


def test_sebagian_sebelum_tabel_nominal_dipasang_503_tanpa_tulis(bayar, admin, lunas):
    kode, isi, _t = _kirim(bayar, admin, lunas, ganti={"nominal": str(_tagihan(lunas) - 1000)})
    assert kode == 503 and _sudah_escape(dui.COPY_NOMINAL_BELUM_AKTIF) in isi
    assert baris_refund() == []


def test_penuh_tetap_jalan_tanpa_tabel_nominal(bayar, admin, lunas):
    kode, _i, tajuk = _kirim(bayar, admin, lunas, hapus=("nominal",))
    assert (kode, hasil_dari(tajuk, lunas)) == (303, "refund_dicatat")
    assert len(baris_refund()) == 1


def test_tanpa_sandi_ditolak_403_tanpa_tulis(bayar, admin, lunas):
    _pasang_nominal()
    kode, _i, _t = _kirim(bayar, admin, lunas, ganti={"nominal": str(_tagihan(lunas) - 1000)}, hapus=("reauth",))
    assert kode == 403
    assert baris_refund() == [] and _nominal_baris() == []


def test_replay_nominal_sama_idempoten_dan_beda_409(bayar, admin, lunas):
    _pasang_nominal()
    sebagian = str(_tagihan(lunas) - 1000)
    assert _kirim(bayar, admin, lunas, ganti={"nominal": sebagian})[0] == 303
    # Form sudah hilang setelah refund (status direfund): replay lewat token langsung, seperti klien yang mengulang.
    kode, _i, tajuk = kirim_aksi(bayar, admin, REFUND, lunas, ganti={"nominal": sebagian})
    assert (kode, hasil_dari(tajuk, lunas)) == (303, "refund_sudah_ada")
    kode, isi, _t = kirim_aksi(bayar, admin, REFUND, lunas, ganti={"nominal": ""})  # penuh beda dari sebagian = konflik
    assert kode == 409 and "Traceback" not in isi
    assert _nominal_baris() == [(lunas, int(sebagian))] and len(baris_refund()) == 1

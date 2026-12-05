"""HTTP alasan refund tulis sendiri (K5b): form Detail order, whitelist `keterangan`, galat, tampil di detail.

Server uji + provider palsu dari `pesanan_http_kit`; DB admin sintetis. Sasaran mutation di test_refund_alasan_mutation.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pesanan_detail_pages as dui  # noqa: E402
import admin_store  # noqa: E402
import schema_refund  # noqa: E402
import schema_transfer  # noqa: E402
from admin_pesanan_kit import (  # noqa: E402
    REFUND, alamat_detail, baris_refund, hasil_dari, kirim_dari_detail, login_admin, minta_admin, order_lunas,
)
from form_serial_kit import serialisasi_form  # noqa: E402
from pesanan_http_kit import bayar, jam, keluarga, ledger, server, tertutup  # noqa: E402,F401

TEKS = "Kelas dibatalkan karena jadwal guru bentrok"


@pytest.fixture()
def admin(bayar):
    return login_admin(bayar)


@pytest.fixture()
def siap(bayar, admin):
    """Ledger transfer + tabel alasan refund terpasang, satu order QRIS lunas."""
    schema_transfer.migrasikan(admin_store.BAWAAN)
    schema_refund.migrasikan(admin_store.BAWAAN)
    order, _trx = order_lunas(bayar, admin)
    return order["order_id"]


def _kirim(bayar, admin, oid, **ganti):
    return kirim_dari_detail(bayar, admin, REFUND, oid, ganti=ganti)


def _alasan():
    with ledger() as kon:
        return [tuple(r) for r in kon.execute("SELECT order_id,teks FROM refund_alasan")]


def _detail(bayar, admin, oid):
    kode, isi, _t = minta_admin(bayar, alamat_detail(oid), admin)
    assert kode == 200
    return isi


def test_form_refund_memuat_textarea_alasan_dengan_batas_dan_petunjuk():
    form = dui._form_refund(("c", "t"), 49000)
    assert '<textarea id="refund-keterangan" name="keterangan" rows="2" maxlength="200"' in form
    assert dui.COPY_PETUNJUK_ALASAN_TEKS in form and "nomor HP" in dui.COPY_PETUNJUK_ALASAN_TEKS
    assert "nama anak atau orang tua" in dui.COPY_PETUNJUK_ALASAN_TEKS and "permanen" in dui.COPY_PETUNJUK_ALASAN_TEKS
    # Tanpa JS textarea ikut terkirim kosong; bersama kode lain itu sah di server.
    dipilih = form.replace('value="kebijakan" required', 'value="kebijakan" checked required')
    assert serialisasi_form(dipilih).count(("keterangan", "")) == 1


def test_lainnya_dengan_alasan_dicatat_lalu_tampil_di_detail(bayar, admin, siap):
    kode, isi, tajuk = _kirim(bayar, admin, siap, catatan_kode="lainnya", keterangan="  " + TEKS + " ")
    assert (kode, isi) == (303, "") and hasil_dari(tajuk, siap) == "refund_dicatat"
    assert [b["catatan_kode"] for b in baris_refund()] == ["lainnya"]
    assert _alasan() == [(siap, TEKS)]
    halaman = _detail(bayar, admin, siap)
    assert dui.COPY_ALASAN_TERCATAT % ("Lainnya — " + TEKS) in halaman


def test_kode_lain_dengan_keterangan_kosong_sah_dan_tanpa_alasan(bayar, admin, siap):
    assert _kirim(bayar, admin, siap, catatan_kode="kebijakan", keterangan="")[0] == 303
    assert [b["catatan_kode"] for b in baris_refund()] == ["kebijakan"] and _alasan() == []
    assert dui.COPY_ALASAN_TERCATAT % dui.COPY_ALASAN_REFUND["kebijakan"] in _detail(bayar, admin, siap)


@pytest.mark.parametrize("ganti", [
    {"catatan_kode": "lainnya"},
    {"catatan_kode": "lainnya", "keterangan": ""},
    {"catatan_kode": "lainnya", "keterangan": "ab"},
    {"catatan_kode": "lainnya", "keterangan": "x" * 201},
    {"catatan_kode": "lainnya", "keterangan": "hubungi ortu@contoh.id"},
    {"catatan_kode": "lainnya", "keterangan": "WA 0812 3456 7890"},
    {"catatan_kode": "kebijakan", "keterangan": TEKS},
], ids=["lainnya-tanpa-field", "lainnya-kosong", "pendek", "panjang", "email", "hp", "isi-dengan-kode-lain"])
def test_alasan_tidak_sah_400_dengan_copy_khusus_tanpa_efek(bayar, admin, siap, ganti):
    kode, isi, _t = _kirim(bayar, admin, siap, **ganti)
    assert kode == 400 and dui.COPY_GALAT_ALASAN_REFUND.split(":")[0] in isi
    assert baris_refund() == [] and _alasan() == []


def test_field_asing_tetap_400(bayar, admin, siap):
    kode = kirim_dari_detail(bayar, admin, REFUND, siap, ganti={"catatan_kode": "lainnya", "keterangan": TEKS},
                             ekstra={"akun_id": "x"})[0]
    assert kode == 400 and baris_refund() == []


def test_lainnya_saat_tabel_alasan_belum_terpasang_503_tanpa_refund(bayar, admin):
    order, _trx = order_lunas(bayar, admin)
    kode = _kirim(bayar, admin, order["order_id"], catatan_kode="lainnya", keterangan=TEKS)[0]
    assert kode == 503 and baris_refund() == []

"""Tolak terlambat bukti Peta Kemampuan lewat HTTP nyata. Data dan jam sintetis."""
from __future__ import annotations

import html

import pytest

import pembayaran_lanjutan as pl
import pembayaran_lanjutan_buka
from admin_pesanan_kit import login_admin, minta_admin
from admin_transfer_kit import TOLAK, VERIFIKASI, kirim_putusan, order_menunggu, tabel
from bukti_kit import PNG
from pesanan_transfer_http_kit import (AKUN_A, STATUS, jam, keluarga, kirim_bukti, minta_mentah,  # noqa: F401
                                       server, tertutup, transfer)

LEWAT_JAM = 80
TAGIHAN_ADMIN = "/admin/pesanan/tagihan?kode=%s"


@pytest.fixture()
def admin(transfer):
    return login_admin(transfer)


def _halaman_admin(server, cookie, jalur):
    kode, isi, _ = minta_admin(server, jalur, cookie)
    assert kode == 200, (jalur, kode)
    return html.unescape(isi)


def _tolak_terlambat(server, jam):
    order_id = order_menunggu(server)
    jam.maju_jam(LEWAT_JAM)
    cookie = login_admin(server)
    kode, _isi, tajuk = kirim_putusan(server, cookie, TOLAK, order_id)
    assert kode == 303
    return order_id, cookie, tajuk["Location"]


def test_peta_tolak_terlambat_orang_tua_bisa_unggah_ulang(transfer, jam):
    order_id, cookie, tujuan = _tolak_terlambat(transfer, jam)
    assert tujuan.endswith("hasil=verifikasi_tolak")
    assert len(tabel("pesanan_jendela")) == 2
    assert pl.COPY_HASIL_HABIS not in _halaman_admin(transfer, cookie, tujuan)
    ortu = minta_mentah(transfer, STATUS, AKUN_A)[1]
    assert "Bukti belum sesuai" in ortu and 'name="berkas"' in ortu
    detail = _halaman_admin(transfer, cookie, TAGIHAN_ADMIN % order_id + "&tab=perjalanan")
    assert "batas bayar 72 jam" in detail                  # tagihan pertama tetap 72 jam
    assert kirim_bukti(transfer, PNG)[0] == 303


def test_peta_lanjutan_kedaluwarsa_menyebut_24_jam(transfer, jam):
    order_id, cookie, _tujuan = _tolak_terlambat(transfer, jam)
    jam.maju_jam(pl.JAM_LANJUTAN)
    detail = _halaman_admin(transfer, cookie, TAGIHAN_ADMIN % order_id)
    assert "Lewat batas bayar 24 jam dan buktinya ditolak" in detail


def test_peta_tolak_terlambat_tanpa_lanjutan_pesan_jujur(transfer, jam, monkeypatch):
    monkeypatch.setattr(pembayaran_lanjutan_buka, "buka_peta", lambda *a, **k: False)
    _order, cookie, tujuan = _tolak_terlambat(transfer, jam)
    assert tujuan.endswith("hasil=verifikasi_tolak_habis")
    assert pl.COPY_HASIL_HABIS in _halaman_admin(transfer, cookie, tujuan)


def test_peta_dialog_konfirmasi_tolak_menyebut_24_jam(transfer, admin):
    order_id = order_menunggu(transfer)
    assert pl.COPY_KONFIRMASI_TOLAK in _halaman_admin(transfer, admin, "%s?order=%s" % (VERIFIKASI, order_id))

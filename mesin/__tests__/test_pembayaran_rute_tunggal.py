"""Satu alamat `/pembayaran?produk=` untuk semua produk dari akun anak (keputusan Pemilik 30 Nov 2026).

Produk yang dikenali: peta, private, mini, lanjut (perpanjangan paket kelas), langganan. Isi menyesuaikan produk dan
didelegasikan ke render/alamat lama, jadi hasilnya identik; alamat lama tetap hidup. Produk tak dikenal/tanpa produk =
404 identik, akun lain tidak melihat tagihan anak lain, anak selalu dari sesi. Data sintetis, tanpa jaringan.
"""
from __future__ import annotations

import re

import pytest

import admin_store
import kelas_putusan
import kelas_store
from cek_http_kit import keluarga  # noqa: F401
from kelas_http_kit import (ADMIN, AWAL, baca_admin, buat, buat_dan_unggah, buat_murid as buat_murid_kelas,  # noqa: F401
                            kidup, kmati, unggah)
from harian_kit import buat_murid as buat_murid_harian, hidup, mati  # noqa: F401
from pesanan_http_kit import jam, kirim, minta_mentah, server, tertutup  # noqa: F401
from pesanan_murid_kit import NAMA_ANAK_A, buat_murid as buat_murid_peta, sakelar_hidup  # noqa: F401
from pesanan_transfer_http_kit import transfer  # noqa: F401

RUTE = "/pembayaran"
# Token form berformat "<detik epoch>.<hmac>": dua GET yang jatuh di detik berbeda memuat token berbeda (flaky ~1 dari 20),
# padahal isi halamannya identik. Hanya nilai token itu yang dinormalkan; selebihnya dibandingkan byte per byte.
POLA_TOKEN_WAKTU = re.compile(r'\d{9,11}\.[0-9a-f]{64}')


def _sama(a, b) -> bool:
    return POLA_TOKEN_WAKTU.sub("TOKEN", a) == POLA_TOKEN_WAKTU.sub("TOKEN", b)


def _get(server_uji, produk, murid, jalur_penuh=None):
    jalur = RUTE if produk is None else RUTE + "?produk=" + produk
    return minta_mentah(server_uji, jalur if jalur_penuh is None else jalur_penuh, murid.akun)


def _404_acuan(server_uji, murid):
    kode, isi, _ = minta_mentah(server_uji, "/murid/tidak-ada-rute", murid.akun)
    return kode, isi


def _order_id_terbaru() -> str:
    return baca_admin("SELECT id FROM kelas_order ORDER BY rowid DESC LIMIT 1")[0]["id"]


def _putus(order_id: str) -> None:
    with kelas_store.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        bukti = baca_admin("SELECT MAX(id) AS n FROM kelas_bukti WHERE order_id=?", (order_id,))[0]["n"]
        kelas_putusan.setujui(kon, order_id, ADMIN, AWAL, bukti_dilihat=bukti)


# --- produk kelas -----------------------------------------------------------------------------

def test_private_dan_mini_sama_dengan_alamat_lama(kidup, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    murid = buat_murid_kelas(kidup, "murid-pembayaran", "Anak Pembayaran")
    assert buat(kidup, murid, "mini")[0] == 303
    baru = minta_mentah(kidup, RUTE + "?produk=mini", murid.akun)
    lama = minta_mentah(kidup, "/murid/paket/tagihan?kode=mini", murid.akun)
    assert baru[0] == lama[0] == 200 and _sama(baru[1], lama[1])
    assert buat(kidup, murid, "private")[0] == 303
    baru = minta_mentah(kidup, RUTE + "?produk=private", murid.akun)
    lama = minta_mentah(kidup, "/murid/paket/tagihan?kode=private", murid.akun)
    assert baru[0] == lama[0] == 200 and _sama(baru[1], lama[1])


def test_lanjut_menemukan_tagihan_paket_yang_pernah_berakses(kidup, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    murid = buat_murid_kelas(kidup, "murid-lanjut", "Anak Lanjut")
    buat_dan_unggah(kidup, murid, "mini")
    _putus(_order_id_terbaru())
    assert buat(kidup, murid, "mini")[0] == 303            # perpanjangan
    baru = minta_mentah(kidup, RUTE + "?produk=lanjut", murid.akun)
    lama = minta_mentah(kidup, "/murid/paket/tagihan?kode=mini", murid.akun)
    assert baru[0] == lama[0] == 200 and _sama(baru[1], lama[1])


def test_lanjut_tanpa_akses_sebelumnya_404_identik(kidup, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    murid = buat_murid_kelas(kidup, "murid-baru", "Anak Baru")
    assert buat(kidup, murid, "mini")[0] == 303
    kode, isi, _ = minta_mentah(kidup, RUTE + "?produk=lanjut", murid.akun)
    assert (kode, isi) == _404_acuan(kidup, murid)


def test_akun_lain_tidak_melihat_tagihan_anak_lain(kidup, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    a = buat_murid_kelas(kidup, "murid-aa", "Anak A")
    b = buat_murid_kelas(kidup, "murid-bb", "Anak B")
    assert buat(kidup, a, "mini")[0] == 303
    kode, isi, _ = minta_mentah(kidup, RUTE + "?produk=mini", b.akun)
    assert (kode, isi) == _404_acuan(kidup, b)


# --- langganan dan peta -----------------------------------------------------------------------

def test_langganan_sama_dengan_alamat_lama(hidup, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    murid = buat_murid_harian(hidup, "murid-langganan", "Anak Langganan")
    baru = minta_mentah(hidup, RUTE + "?produk=langganan", murid.akun)
    lama = minta_mentah(hidup, "/murid/langganan", murid.akun)
    assert baru[0] == lama[0] == 200 and _sama(baru[1], lama[1])


def test_peta_sama_dengan_alamat_lama(transfer, sakelar_hidup, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    murid = buat_murid_peta(transfer, "murid-peta-bayar", NAMA_ANAK_A)
    assert kirim(transfer, "/murid/pesanan/pesan", murid.akun, aksi="pesan")[0] == 303
    assert kirim(transfer, "/murid/pesanan/tagihan", murid.akun, aksi="tagihan")[0] == 303
    baru = minta_mentah(transfer, RUTE + "?produk=peta", murid.akun)
    lama = minta_mentah(transfer, "/murid/pesanan", murid.akun)
    assert baru[0] == lama[0] == 200 and _sama(baru[1], lama[1])


# --- validasi rute ----------------------------------------------------------------------------

def test_produk_tak_dikenal_tanpa_produk_atau_berulang_404_identik(kidup, monkeypatch):  # noqa: F811
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    murid = buat_murid_kelas(kidup, "murid-404", "Anak 404")
    acuan = _404_acuan(kidup, murid)
    for jalur in (RUTE, RUTE + "?produk=", RUTE + "?produk=lain", RUTE + "?produk=mini&produk=private",
                  RUTE + "?produk=MINI"):
        kode, isi, _ = minta_mentah(kidup, jalur, murid.akun)
        assert (kode, isi) == acuan, jalur


def test_anonim_dialihkan_ke_masuk(kidup):  # noqa: F811
    kode, _isi, tajuk = minta_mentah(kidup, RUTE + "?produk=mini")
    assert kode == 303 and tajuk.get("Location") == "/masuk"

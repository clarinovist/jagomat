"""Subjudul dan baris Akun detail tagihan ikut mockup (Tagihan, P2bK): subjudul "<jenis> <paket> · Rp…" dan
baris Akun untuk semua jenis, tanpa nomor WA. Data sintetis; pembaca akun di-stub, tanpa DB asli."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pembayaran_semua as bayar_semua  # noqa: E402
import admin_pesanan_http as ph  # noqa: E402
import admin_tagihan_pages as tagihan_ui  # noqa: E402
from admin_pesanan_kit import login_admin, minta_admin, order_bayar  # noqa: E402
from pesanan_http_kit import bayar, jam, keluarga, server, tertutup  # noqa: E402,F401
from pesanan_transfer_pages import rupiah  # noqa: E402

DETAIL_HARIAN = {
    "jenis": "harian", "order_id": "har_sintetis", "nominal": 39000, "status": "menunggu",
    "dibuat": "2026-12-01T10:00:00", "siswa_id": 7, "produk": "Latihan Harian", "paket": "Bulanan",
}


@pytest.fixture()
def admin(bayar):
    return login_admin(bayar)


def test_subjudul_memuat_produk_paket_dan_nominal_persis():
    # Arrange
    produk, paket, nominal = "Latihan Harian", "Bulanan", 39000

    # Act
    subjudul = tagihan_ui.subjudul(produk, paket, nominal)

    # Assert
    assert subjudul == "Latihan Harian Bulanan · " + rupiah(39000)


def test_subjudul_tanpa_paket_dan_nominal_tampil_strip():
    assert tagihan_ui.subjudul("Peta Kemampuan", "", None) == "Peta Kemampuan · —"


def test_akun_harian_memuat_login_murid_dari_pembaca_akun_bersama(monkeypatch):
    # Arrange
    dipanggil = {}

    def lengkap(baris, path_auth):
        dipanggil["path_auth"] = path_auth
        return tuple(replace(b, akun="murid-contoh") for b in baris)

    monkeypatch.setattr(bayar_semua, "lengkapi_anak_akun", lengkap)

    # Act
    hasil = ph._dengan_akun_nama(dict(DETAIL_HARIAN))

    # Assert
    assert hasil["akun_nama"] == "murid-contoh"
    assert ph._akun_tagihan(hasil) == "murid-contoh"
    assert dipanggil["path_auth"] == ph.auth.BERKAS_SANDI


def test_akun_tanpa_login_tampil_strip(monkeypatch):
    monkeypatch.setattr(bayar_semua, "lengkapi_anak_akun", lambda baris, path_auth: tuple(baris))

    hasil = ph._dengan_akun_nama(dict(DETAIL_HARIAN))

    assert "akun_nama" not in hasil
    assert ph._akun_tagihan(hasil) == "—"


def test_detail_tagihan_memuat_subjudul_produk_dan_nominal_di_kepala(bayar, admin):
    order, _trx = order_bayar(bayar)

    kode, isi, _tajuk = minta_admin(bayar, "/admin/pesanan/tagihan?kode=" + order["order_id"], admin)

    assert kode == 200
    assert '<p class="admin-sub">Peta Kemampuan · —</p>' in isi


def test_pasangan_ringkasan_memuat_baris_akun_untuk_harian(monkeypatch):
    monkeypatch.setattr(bayar_semua, "lengkapi_anak_akun", lambda baris, path_auth: tuple(baris))

    pasangan = ph._pasangan_tagihan(dict(DETAIL_HARIAN), "Anak Contoh")

    assert "Akun" in [label for label, _nilai in pasangan]


def test_detail_tagihan_satu_h1_judul_anak_tanpa_kerangka_lama(bayar, admin):
    order, _trx = order_bayar(bayar)

    kode, isi, _tajuk = minta_admin(bayar, "/admin/pesanan/tagihan?kode=" + order["order_id"], admin)

    assert kode == 200
    assert isi.count("<h1") == 1 and '<h1 id="judul-admin">Tagihan · ' in isi
    assert "Ringkasan, bukti, dan perjalanan" not in isi and "<h2>Bukti</h2>" not in isi

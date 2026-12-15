"""Spanduk nominal kembar di halaman verifikasi admin (MEDIUM #1 security-review 30 Nov 2026).

Tiga alokator (harian, kelas, Peta) tidak saling melihat; spanduk memperingatkan admin sebelum ACC. Data sintetis.
"""
from __future__ import annotations

import sqlite3

import pytest

import admin_verifikasi_pages as vp
import database
import harian_langganan_admin_pages as harian_ui
import harian_langganan_store as hs
import kelas_admin_pages as kelas_ui
import kelas_kit as kk
from kelas_kit import db_kelas, kon_kelas  # noqa: F401  (fixture bersama)
import nominal_kembar as nk
import pengaturan_les as pl
import paket_belajar_katalog as katalog

T0 = "2026-11-20T09:00:00"
KINI_CEK = "2026-11-20T09:30:00"
HARGA_KEMBAR = 300_000
NOMINAL_KEMBAR = HARGA_KEMBAR + 1          # kode unik 1, sama untuk harian tahunan dan Mini


def _kode_pertama(bebas):
    return bebas[0]


@pytest.fixture
def belajar(tmp_path, monkeypatch):
    jalur = tmp_path / "latihan.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _siapkan_harian_kembar(jalur):
    """Anak sintetis + tagihan tahunan dengan nominal yang sama dengan Mini (harga disetel langsung di DB)."""
    with database.buka(jalur) as kon:
        pl.simpan(kon, {pl.KUNCI_HARGA_HARIAN["tahunan"]: str(HARGA_KEMBAR)}, "uji", T0)
        siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES ('Anak Uji', 'P3', 'guru')").lastrowid
        kon.commit()
        return hs.buat_tagihan(kon, siswa, "tahunan", T0, acak=_kode_pertama)


# --- logika pemilihan sumber -------------------------------------------------------------------

def test_lain_hanya_memeriksa_sumber_produk_lain(monkeypatch):
    dipanggil = []

    def palsu(jenis, *_a, **_k):
        dipanggil.append(jenis)
        return set()

    monkeypatch.setattr(nk, "_dipegang", palsu)
    assert nk.lain("harian", 39_001, KINI_CEK) is False
    assert dipanggil == ["kelas", "peta", "lomba"]


def test_lain_true_bila_sumber_lain_memegang_nominal(monkeypatch):
    monkeypatch.setattr(nk, "_dipegang",
                        lambda jenis, *_a, **_k: {39_001} if jenis == "peta" else set())
    assert nk.lain("harian", 39_001, KINI_CEK) is True


def test_lain_nominal_tidak_sah_ditolak(monkeypatch):
    monkeypatch.setattr(nk, "_dipegang", lambda *_a, **_k: pytest.fail("tidak boleh dibaca"))
    for nilai in (None, 0, -1, "39001", 39_001.0):
        assert nk.lain("harian", nilai, KINI_CEK) is False


def test_lain_gagal_baca_diam_tanpa_melempar(monkeypatch):
    def rusak(*_a, **_k):
        raise sqlite3.OperationalError("no such table")

    monkeypatch.setattr(nk, "_dipegang", rusak)
    assert nk.lain("kelas", 300_001, KINI_CEK) is False


# --- integrasi dua DB --------------------------------------------------------------------------

def test_nominal_sama_di_harian_dan_kelas_terdeteksi(belajar, db_kelas, kon_kelas):
    harian = _siapkan_harian_kembar(belajar)
    assert harian["nominal_transfer"] == NOMINAL_KEMBAR
    tagihan = kk.tagih(kon_kelas)
    assert tagihan.total == NOMINAL_KEMBAR
    assert nk.lain("kelas", NOMINAL_KEMBAR, KINI_CEK, path_latihan=belajar, path_admin=db_kelas) is True
    assert nk.lain("harian", NOMINAL_KEMBAR, KINI_CEK, path_latihan=belajar, path_admin=db_kelas) is True
    assert nk.lain("kelas", NOMINAL_KEMBAR + 1, KINI_CEK, path_latihan=belajar, path_admin=db_kelas) is False


# --- render spanduk ----------------------------------------------------------------------------

def test_spanduk_kosong_bila_tidak_kembar():
    assert vp.spanduk_nominal_kembar() == ""
    assert vp.spanduk_nominal_kembar(False) == ""


def test_spanduk_memuat_peringatan():
    isi = vp.spanduk_nominal_kembar(True)
    assert "Periksa nominal kembar" in isi and "nama pengirim" in isi


def test_halaman_detail_harian_menampilkan_spanduk():
    detail = {"order_id": "hor_" + "0" * 32, "paket": "Bulanan", "nominal": 39_001,
              "status": "menunggu_verifikasi", "bukti": [], "keputusan": []}
    dengan = harian_ui.halaman_detail(detail, None, kembar=True)
    tanpa = harian_ui.halaman_detail(detail, None, kembar=False)
    assert "Periksa nominal kembar" in dengan and "Periksa nominal kembar" not in tanpa


def test_halaman_detail_kelas_menampilkan_spanduk(kon_kelas):
    tagihan = kk.tagih(kon_kelas)
    item = katalog.ItemAntrean(tagihan.order_id, 1, tagihan.kode_paket, tagihan.total, "")
    dengan = kelas_ui.halaman_detail(item, tagihan, [], kembar=True)
    tanpa = kelas_ui.halaman_detail(item, tagihan, [], kembar=False)
    assert "Periksa nominal kembar" in dengan and "Periksa nominal kembar" not in tanpa


def test_halaman_detail_peta_menampilkan_spanduk():
    detail = {"order_id": "ord_" + "0" * 32, "akun": "akun_sintetis", "status": "menunggu_verifikasi",
              "dibuat": "2026-11-20T09:00:00", "nominal": 49_001, "bukti": [], "keputusan": []}
    dengan = vp.halaman(detail, None, kembar=True)
    tanpa = vp.halaman(detail, None, kembar=False)
    assert "Periksa nominal kembar" in dengan and "Periksa nominal kembar" not in tanpa

"""Riwayat pembayaran halaman orang tua: hanya lunas milik (akun, anak) ini, terbaru dulu, tanpa id. Data sintetis."""
from __future__ import annotations

import sqlite3

import riwayat_pembayaran as rp
from pesanan_transfer_pages import rupiah


def _belajar():
    kon = sqlite3.connect(":memory:")
    kon.executescript(
        "CREATE TABLE harian_order (id TEXT, siswa_id INTEGER, paket TEXT);"
        "CREATE TABLE harian_tagihan (order_id TEXT, nominal_transfer INTEGER);"
        "CREATE TABLE harian_verifikasi (order_id TEXT, keputusan TEXT, dibuat TEXT);"
        "INSERT INTO harian_order VALUES ('hor_a', 1, 'bulanan'), ('hor_b', 2, 'bulanan'), ('hor_c', 1, 'tahunan');"
        "INSERT INTO harian_tagihan VALUES ('hor_a', 39017), ('hor_b', 39005), ('hor_c', 299123);"
        "INSERT INTO harian_verifikasi VALUES ('hor_a', 'setuju', '2026-12-09T03:31:00'),"
        " ('hor_b', 'setuju', '2026-12-09T03:31:00'), ('hor_c', 'tolak', '2026-12-10T03:31:00');")
    return kon


def test_latihan_harian_hanya_lunas_anak_ini(monkeypatch):
    monkeypatch.setattr(rp, "_admin", lambda *a: [{"nama": "Peta Kemampuan", "waktu": "2026-11-14T02:00:00",
                                                   "rupiah": 49000}])
    baris = rp.kumpulkan(_belajar(), "akun_x", 1, True)
    assert [(b["nama"], b["rupiah"]) for b in baris] == [("Latihan Harian Bulanan", 39017), ("Peta Kemampuan", 49000)]
    html = rp.kartu_html(baris, rupiah)
    assert "9 Des 2026" in html and rupiah(39017) in html and "hor_" not in html and "Lunas" in html


def test_tanpa_tabel_atau_tanpa_akun_tidak_galat():
    kosong = sqlite3.connect(":memory:")
    assert rp.kumpulkan(kosong, None, 1, False) == [] and rp.kartu_html([], rupiah) == ""

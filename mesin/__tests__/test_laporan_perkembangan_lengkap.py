"""Laporan Perkembangan lengkap (Fase 7, K-F/K-F2): riwayat skor, catatan guru akhir paket, render halaman 2."""
from __future__ import annotations

import sqlite3

import pytest

import catatan_akhir_paket as cap
import cek_ulang
import database
import guru_catatan_dasar as catatan
import laporan_perkembangan as lp
import laporan_perkembangan_data as lpd
from test_cek_ulang import AKUN, KINI, ORDER, PAKET, _anak, _jawab_semua_lalu_kumpul  # noqa: F401

GURU = "akun_" + "c" * 32


@pytest.fixture(autouse=True)
def berkas(tmp_path, monkeypatch):
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def test_catatan_akhir_append_only_terbaru_menang(tmp_path):
    cap.simpan(ORDER, 1, GURU, "Rajin dan teliti.", KINI)
    cap.simpan(ORDER, 1, GURU, "Rajin, teliti, perlu latihan pecahan.", KINI)
    assert cap.terbaru(ORDER)["teks"].endswith("pecahan.")
    assert cap.sudah_ada([ORDER, "kor_" + "9" * 32]) == {ORDER: True, "kor_" + "9" * 32: False}
    kon = sqlite3.connect(tmp_path / "guru-catatan.db")
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("UPDATE catatan_akhir_paket SET teks='x'")
    kon.close()


@pytest.mark.parametrize("teks", ["", "  ", "x" * 601, None, "a\x00b"])
def test_catatan_tidak_sah_tanpa_tulis(tmp_path, teks):
    with pytest.raises(ValueError):
        cap.simpan(ORDER, 1, GURU, teks, KINI)
    assert not (tmp_path / "guru-catatan.db").exists()


def test_riwayat_skor_dan_render_halaman_dua(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_ulang.selesaikan_jika_siap(kon, s)
        cap.simpan(ORDER, s, GURU, "Sudah percaya diri <b>pecahan</b>.", KINI)
        data = {**cek_ulang.laporan(kon, s), "lengkap": lpd.lengkap(kon, s)}
    assert [r["skor"] for r in data["lengkap"]["riwayat"]] == [50, 100]
    isi = lp.kartu_html(data, "Alfa")
    assert "Riwayat skor semua cek" in isi and "Cek ulang 1" in isi
    assert "Catatan guru" in isi and "&lt;b&gt;pecahan&lt;/b&gt;" in isi
    assert 'class="lp-hal2"' in isi and "break-before: page" in isi
    assert "kunci" not in isi.lower()


def test_tanpa_lengkap_tampilan_lama_tetap(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_ulang.selesaikan_jika_siap(kon, s)
        data = cek_ulang.laporan(kon, s)
    assert "lp-hal2" not in lp.kartu_html(data, "Alfa").split("</style>", 1)[1]


def test_perilaku_dibandingkan_bila_kedua_sesi_ada(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_ulang.selesaikan_jika_siap(kon, s)
        kon.execute("UPDATE cek_gratis SET sesi_id=? WHERE siswa_id=?", (sesi, s))
        lengkap = lpd.lengkap(kon, s)
    awal, akhir = lengkap["perilaku"]
    assert awal["dilewati"] == 0 and akhir["jumlah"] >= 1
    isi = lp.kartu_html({**{"awal": {"skor": 1, "kategori": "x", "ringkasan": {"kuat": [], "perlu": []}},
                            "akhir": {"skor": 2, "kategori": "y", "ringkasan": {"kuat": [], "perlu": []}},
                            "paket": PAKET}, "lengkap": lengkap}, "Alfa")
    assert "Perilaku belajar saat cek" in isi


def test_kode_murid_tampil_di_laporan_bila_ada():
    data = {"awal": {"skor": 1, "kategori": "x", "ringkasan": {"kuat": [], "perlu": []}},
            "akhir": {"skor": 2, "kategori": "y", "ringkasan": {"kuat": [], "perlu": []}}, "paket": PAKET}
    assert "Kode murid: JM-K7P-4QX" in lp.kartu_html(data, "Alfa", "JM-K7P-4QX")
    assert "Kode murid" not in lp.kartu_html(data, "Alfa")

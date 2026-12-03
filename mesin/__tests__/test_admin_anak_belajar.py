"""Tab "Belajar" Detail anak admin (P9-4, KP-44): kartu Peta, Kehadiran les, Tugas guru, Latihan Harian 7 hari.

Pembaca diuji dengan sumber yang diganti (data sintetis); jalur HTTP memakai fixture `data` dari `test_admin_anak_ortu`.
Semua baca-saja: tidak ada penulisan, dan tab lain tidak memicu pembacaan.
"""
from __future__ import annotations

import dataclasses
import sqlite3

import pytest

import admin_anak_belajar as AB
import admin_anak_belajar_pages as hal
import guru_pertemuan_ortu
import harian_latihan_store
import peta_laporan_store
import tugas_anak_baca
from admin_pesanan_kit import minta_admin
from cek_http_kit import SANDI_ADMIN, AKUN_ADMIN, minta_mentah  # noqa: F401
from harian_kit import AWAL, jam  # noqa: F401
from kelas_http_kit import baca_admin, kidup, kmati, server  # noqa: F401
from test_admin_anak_ortu import RUTE_DAFTAR, _halaman, data  # noqa: F401

KINI = "2026-12-02T10:00:00"
HARI = tuple(("2026-11-%02d" % d, d in (26, 27, 29, 30, 1)) for d in range(26, 31)) + (("2026-12-01", True), ("2026-12-02", False))


def _penuh(**ubah):
    isi = dict(peta=AB.PetaRingkas(AB.PETA_TERBIT, "2026-11-20 10:00:00"), hadir=AB.HadirRingkas(5, 5),
               tugas=AB.TugasRingkas(4, 5, "2026-12-03"), harian=AB.HarianRingkas(HARI, 14, 11))
    isi.update(ubah)
    return AB.RingkasanBelajar(**isi)


# --- renderer murni -----------------------------------------------------------------------------

def test_kartu_penuh_memuat_empat_kartu_dengan_angka_mockup():
    html = hal.kartu_belajar(_penuh(), 7)
    assert "Terbit 20 Nov" in html and 'href="/anak/7/peta">Buka laporan</a>' in html
    assert "<strong>5/5</strong><span>tidak pernah absen</span>" in html
    assert "<strong>4/5</strong><span>1 belum dikirim, tenggat 3 Des</span>" in html
    assert "Latihan Harian · 7 hari terakhir" in html and html.count('<li class="admin-hari') == 7
    assert html.count("admin-hari-aktif") == 5 and "5 dari 7 hari · 79% benar (14 soal)" in html


def test_peta_belum_dibuat_draf_dan_terbit_punya_tautan_hanya_bila_ada_laporan():
    belum = hal.kartu_belajar(_penuh(peta=AB.PetaRingkas(AB.PETA_BELUM, None)), 7)
    assert "Belum dibuat" in belum and "/anak/7/peta" not in belum
    draf = hal.kartu_belajar(_penuh(peta=AB.PetaRingkas(AB.PETA_DRAF, "2026-11-20 10:00:00")), 7)
    assert "Draf, belum terbit" in draf and 'href="/anak/7/peta">Buka</a>' in draf and "belum terlihat orang tua" in draf


def test_kehadiran_dan_tugas_menyebut_yang_kurang_bukan_nol_per_nol():
    html = hal.kartu_belajar(_penuh(hadir=AB.HadirRingkas(3, 5), tugas=AB.TugasRingkas(5, 5, None)), 7)
    assert "<strong>3/5</strong><span>2 pertemuan tidak hadir atau izin</span>" in html
    assert "<strong>5/5</strong><span>semua sudah dikirim</span>" in html
    kosong = hal.kartu_belajar(_penuh(hadir=AB.HadirRingkas(0, 0), tugas=AB.TugasRingkas(0, 0, None),
                                      harian=AB.HarianRingkas(HARI, 0, 0)), 7)
    assert "0/0" not in kosong and "belum ada pertemuan tercatat" in kosong and "belum ada tugas" in kosong
    assert "belum ada latihan · 0 dari 7 hari" in kosong and "NaN" not in kosong


def test_sumber_gagal_baca_tertulis_tidak_terbaca_bukan_kosong():
    html = hal.kartu_belajar(AB.RingkasanBelajar(None, None, None, None), 7)
    assert html.count("Tidak terbaca sekarang") == 4 and "0/0" not in html and "Terbit" not in html
    assert hal.kartu_belajar(None, 7) == ""


def test_tanggal_tidak_sah_jadi_strip_dan_teks_di_escape():
    html = hal.kartu_belajar(_penuh(tugas=AB.TugasRingkas(0, 1, "<script>x</script>"),
                                    peta=AB.PetaRingkas(AB.PETA_TERBIT, "bukan tanggal")), 7)
    assert "<script>" not in html and "tenggat —" in html and "Terbit —" in html


def test_ringkasan_hanya_berisi_agregat_tanpa_jawaban_kunci_atau_isi_laporan():
    kolom = {f.name for k in (AB.PetaRingkas, AB.HadirRingkas, AB.TugasRingkas, AB.HarianRingkas) for f in dataclasses.fields(k)}
    assert kolom == {"status", "waktu", "hadir", "total", "terkirim", "tenggat_terdekat", "hari", "soal_dikerjakan", "soal_benar"}


# --- pembaca -----------------------------------------------------------------------------------

def test_hadir_menghitung_hanya_pertemuan_mulai_yang_tercatat(monkeypatch):
    titik = [{"sudah_mulai": True, "hadir": "hadir"}, {"sudah_mulai": True, "hadir": "izin"},
             {"sudah_mulai": True, "hadir": None}, {"sudah_mulai": False, "hadir": "hadir"}]
    monkeypatch.setattr(guru_pertemuan_ortu, "perjalanan_untuk_anak", lambda *a, **k: titik)
    assert AB._hadir(object(), "akun_x", 7, KINI) == AB.HadirRingkas(1, 2)
    assert AB._hadir(object(), None, 7, KINI) == AB.HadirRingkas(0, 0)       # tanpa akun pembeli = belum ada paket
    assert AB._hadir(None, "akun_x", 7, KINI) is None                         # ledger tak terbaca


def test_hadir_galat_baca_jadi_none_dan_dicatat(monkeypatch, caplog):
    def rusak(*a, **k):
        raise sqlite3.OperationalError("tabel hilang")
    monkeypatch.setattr(guru_pertemuan_ortu, "perjalanan_untuk_anak", rusak)
    assert AB._hadir(object(), "akun_x", 7, KINI) is None
    assert "kehadiran les tidak terbaca: OperationalError" in caplog.text


def test_tugas_menghitung_terkirim_dan_tenggat_terdekat_yang_belum(monkeypatch):
    daftar = [{"selesai": True, "tenggat_tanggal": "2026-11-01"}, {"selesai": False, "tenggat_tanggal": "2026-12-09"},
              {"selesai": False, "tenggat_tanggal": "2026-12-03"}, {"selesai": False, "tenggat_tanggal": None}]
    monkeypatch.setattr(tugas_anak_baca, "tugas_anak", lambda kon, sid, **k: daftar)
    assert AB._tugas(object(), 7) == AB.TugasRingkas(1, 4, "2026-12-03")
    monkeypatch.setattr(tugas_anak_baca, "tugas_anak", lambda kon, sid, **k: [])
    assert AB._tugas(object(), 7) == AB.TugasRingkas(0, 0, None)


def test_tugas_galat_dasar_jadi_none(monkeypatch):
    def rusak(*a, **k):
        raise tugas_anak_baca.dasar.GalatTugas("rusak")
    monkeypatch.setattr(tugas_anak_baca, "tugas_anak", rusak)
    assert AB._tugas(object(), 7) is None


def test_peta_tiga_keadaan_dan_galat(monkeypatch):
    ambil = {"v": None}
    monkeypatch.setattr(peta_laporan_store, "ambil", lambda kon, sid: ambil["v"])
    assert AB._peta(object(), 7) == AB.PetaRingkas(AB.PETA_BELUM, None)
    ambil["v"] = {"diterbitkan": None, "dibuat": "2026-11-19 09:00:00"}
    assert AB._peta(object(), 7) == AB.PetaRingkas(AB.PETA_DRAF, "2026-11-19 09:00:00")
    ambil["v"] = {"diterbitkan": "2026-11-20 10:00:00", "dibuat": "2026-11-19 09:00:00"}
    assert AB._peta(object(), 7) == AB.PetaRingkas(AB.PETA_TERBIT, "2026-11-20 10:00:00")

    def rusak(kon, sid):
        raise ValueError("isi laporan peta rusak")
    monkeypatch.setattr(peta_laporan_store, "ambil", rusak)
    assert AB._peta(object(), 7) is None


def test_harian_memakai_epoch_dari_waktu_baku(monkeypatch):
    lihat = {}

    def palsu(kon, sid, sekarang):
        lihat["epoch"] = sekarang
        return harian_latihan_store.RingkasanHarian("T2", HARI, 14, 11)
    monkeypatch.setattr(harian_latihan_store, "ringkasan_harian", palsu)
    assert AB._harian(object(), 7, KINI) == AB.HarianRingkas(HARI, 14, 11)
    assert lihat["epoch"] == 1796205600  # 2026-12-02T10:00:00Z


# --- HTTP --------------------------------------------------------------------------------------

def test_tab_belajar_menampilkan_empat_kartu_dan_tetap_memuat_aktivitas_sesi(data):
    isi = _halaman(data, "%s&id=%d&tab=belajar" % (RUTE_DAFTAR, data.anak["aktif"]))
    for teks in ("Peta Kemampuan", "Kehadiran les", "Tugas guru", "Latihan Harian · 7 hari terakhir",
                 "Aktivitas sesi terbaru"):
        assert teks in isi
    assert isi.count('<li class="admin-hari') == 7


def test_tab_lain_tidak_membaca_ringkasan_belajar(data, monkeypatch):
    def terlarang(*a, **k):
        raise AssertionError("ringkasan belajar dibaca di tab lain")
    monkeypatch.setattr(AB, "baca", terlarang)
    for tab in ("paket", "login", "riwayat"):
        isi = _halaman(data, "%s&id=%d&tab=%s" % (RUTE_DAFTAR, data.anak["aktif"], tab))
        assert "Kehadiran les" not in isi


def test_tab_ringkasan_memuat_kartu_terakhir_dari_sumber_belajar(data, monkeypatch):
    """T4c-6 (mockup): Ringkasan = identitas + Terakhir (kehadiran, tugas, Latihan Harian) dari pembaca yang sama."""
    monkeypatch.setattr(AB, "baca", lambda *a, **k: _penuh())
    for tab in ("ringkasan", "tak-dikenal"):
        isi = _halaman(data, "%s&id=%d&tab=%s" % (RUTE_DAFTAR, data.anak["aktif"], tab))
        assert "Ringkasan anak" in isi and "admin-dua-kolom" in isi
        assert "Hadir 5 dari 5 pertemuan tercatat" in isi
        assert "4 dari 5 tugas dikirim, tenggat terdekat 3 Des" in isi
        assert "5 dari 7 hari terakhir · 79% benar" in isi
        assert "tab=belajar\">Lihat semua di tab Belajar" in isi


def test_daftar_terakhir_sumber_gagal_dan_kosong():
    gagal = hal.daftar_terakhir(AB.RingkasanBelajar(None, None, None, None), 7)
    assert gagal.count(hal.COPY_TAK_TERBACA) == 3
    kosong = hal.daftar_terakhir(_penuh(hadir=AB.HadirRingkas(0, 0), tugas=AB.TugasRingkas(0, 0, None),
                                         harian=AB.HarianRingkas(HARI, 0, 0)), 7)
    assert hal.COPY_HADIR_KOSONG in kosong and hal.COPY_TUGAS_KOSONG in kosong and "belum ada latihan" in kosong
    assert hal.daftar_terakhir(None, 7) == ""
    semua = hal.daftar_terakhir(_penuh(tugas=AB.TugasRingkas(5, 5, None)), 7)
    assert "5 dari 5 tugas dikirim" in semua and "tenggat" not in semua


def test_tab_belajar_anak_tidak_ada_tetap_404_identik(data):
    kode, isi, _t = minta_admin(data, RUTE_DAFTAR + "&id=999999&tab=belajar", data.cookie)
    asing, isi_asing, _t = minta_admin(data, RUTE_DAFTAR + "&id=999999&tab=ringkasan", data.cookie)
    assert kode == asing == 404 and isi == isi_asing

"""Butir antrean Hari ini untuk Pesan WhatsApp dan Guru (P9-0/9-1): data sintetis, tanpa DB nyata.

Tiap sumber dipalsukan di tingkat fungsi baca yang sudah ada, supaya kontrak yang diuji adalah
pemetaan, gerbang sakelar, dan fail-closed per sumber (galat satu sumber tidak menjatuhkan antrean).
"""
import contextlib
import logging
import sqlite3

import pytest

import admin_antrean as A
import admin_antrean_izin as AI
import admin_antrean_pages as AP
import admin_antrean_wa as AW
import admin_operations
import admin_queries as Q
import database
import guru_izin
import guru_izin_aturan
import guru_pengganti_tawar as gpt
import jadwal_store
import kapasitas_baca as kb
import wa_antrean
import wa_antrean_aturan

SEKARANG = 1_760_000_000.0  # 2025-10-09; sintetis
JALUR_WA = "/admin/kelas/pesan-wa"


def _konteks():
    return Q.KonteksAdmin((), (), ())


def _izin(id_, guru, tanggal="2026-12-10"):
    return guru_izin.Izin(id_, guru, tanggal, "Sakit", "2026-12-01T00:00:00", "menunggu")


@pytest.fixture
def tanpa_operasi(monkeypatch):
    monkeypatch.setattr(admin_operations, "antrean", lambda path, **k: ((), 0))
    monkeypatch.setattr(admin_operations, "bukti_backup", lambda sekarang: ("Bundle valid", 1.0))


@pytest.fixture
def gerbang_guru_hidup(monkeypatch):
    """Sakelar izin dan tawaran hidup; guru aktif satu; tanpa izin disetujui kecuali diatur tes."""
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(gpt, "aktif", lambda: True)
    monkeypatch.setattr(kb, "guru_aktif", lambda: {"g-aktif": "Guru A"})
    monkeypatch.setattr(guru_izin, "izin_disetujui_sejak", lambda awal, **k: [])


def _sambungkan_kosong(monkeypatch):
    monkeypatch.setattr(database, "buka", lambda: contextlib.nullcontext(None))
    monkeypatch.setattr(jadwal_store, "buka", lambda *a, **k: contextlib.nullcontext(None))


# --- Pesan WhatsApp: hitungan siap kirim dan satu baris di antrean -------------------------------


def test_jumlah_siap_hanya_baris_bernama_dan_bertautan(monkeypatch):
    """Angka = antrean yang benar-benar bisa dikirim (nomor + tautan orang tua ada)."""
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: True)
    monkeypatch.setattr(wa_antrean, "antrean", lambda *a, **k: [
        {"wa": "628111", "tautan_wa": "https://wa.me/628111"},
        {"wa": None, "tautan_wa": None},
        {"wa": "628222", "tautan_wa": None},
    ])
    _sambungkan_kosong(monkeypatch)
    assert AW.jumlah_siap(SEKARANG) == 1


def test_jumlah_siap_nol_saat_aturan_wa_mati(monkeypatch):
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: False)

    def tidak_boleh(*_a, **_k):
        raise AssertionError("antrean WA tidak boleh dibaca saat aturan mati")

    monkeypatch.setattr(wa_antrean, "antrean", tidak_boleh)
    assert AW.jumlah_siap(SEKARANG) == 0


def test_galat_baca_antrean_wa_menjadi_nol_dan_mencatat_jenis_galat(monkeypatch, caplog):
    monkeypatch.setattr(wa_antrean_aturan, "aktif", lambda: True)

    def gagal(*_a, **_k):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(wa_antrean, "antrean", gagal)
    _sambungkan_kosong(monkeypatch)
    with caplog.at_level(logging.WARNING):
        assert AW.jumlah_siap(SEKARANG) == 0
    assert "OperationalError" in caplog.text


def _siap(*nama):
    return [{"momen": "daftar", "nama": n, "wa": "628111", "tautan_wa": "https://wa.me/628111"} for n in nama]


def test_pesan_wa_siap_menjadi_satu_baris_per_pesan_dan_menambah_total(monkeypatch, tanpa_operasi):
    monkeypatch.setattr(AW, "daftar_siap", lambda sekarang: _siap("Anak Satu", "Anak Dua", "Anak Tiga"))
    hasil = A.kumpulkan(_konteks(), "/tmp/x", sekarang=SEKARANG)
    wa = [i for i in hasil.semua if i.jalur == JALUR_WA]
    assert [i.judul for i in wa] == [
        "Anak terdaftar · Anak Satu", "Anak terdaftar · Anak Dua", "Anak terdaftar · Anak Tiga"]
    assert all(i.tingkat == "tinjau" and i.cta == "Kirim" for i in wa)
    assert hasil.total == 3 and hasil.wa_siap == 3


def test_lencana_hari_ini_dan_menu_wa_ikut_menghitung_pesan_wa(monkeypatch, tanpa_operasi):
    monkeypatch.setattr(AW, "daftar_siap", lambda sekarang: _siap("Anak Satu", "Anak Dua"))
    sinyal = AP.sinyal_dari(A.kumpulkan(_konteks(), "/tmp/x", sekarang=SEKARANG))
    assert sinyal.total == 2  # satu baris per pesan WA ikut lencana Hari ini
    assert sinyal.wa_siap == 2  # lencana menu Pesan WhatsApp tetap jumlah pesan siap


def test_tanpa_pesan_siap_tidak_ada_baris_wa(monkeypatch, tanpa_operasi):
    monkeypatch.setattr(AW, "daftar_siap", lambda sekarang: ())
    hasil = A.kumpulkan(_konteks(), "/tmp/x", sekarang=SEKARANG)
    assert not [i for i in hasil.semua if i.jalur == JALUR_WA]
    assert hasil.total == 0 and hasil.wa_siap == 0


# --- Guru: izin menunggu, izin tanpa pengganti, tawaran belum dijawab --------------------------


def test_izin_menunggu_hanya_milik_guru_aktif(monkeypatch, gerbang_guru_hidup):
    monkeypatch.setattr(guru_izin, "izin_menunggu", lambda **k: [_izin(1, "g-aktif"), _izin(2, "g-hilang")])
    assert AI.jumlah_izin_menunggu() == 1


def test_tawaran_belum_dijawab_hanya_status_ditawarkan(monkeypatch, gerbang_guru_hidup):
    monkeypatch.setattr(gpt, "semua_tawaran", lambda **k: [
        {"status": "ditawarkan"}, {"status": "diterima"}, {"status": "ditawarkan"}])
    assert AI.jumlah_tawaran_belum_dijawab() == 2


def test_izin_tanpa_pengganti_menghitung_sesi_tanpa_penanganan(monkeypatch, gerbang_guru_hidup):
    monkeypatch.setattr(guru_izin, "izin_disetujui_sejak", lambda awal, **k: [_izin(1, "g-aktif", "2026-12-03")])
    sesi = [
        {"id": 10, "pemegang": "g-aktif", "mulai": "2026-12-03T02:00:00"},
        {"id": 11, "pemegang": "g-aktif", "mulai": "2026-12-03T04:00:00"},
        {"id": 12, "pemegang": "lain", "mulai": "2026-12-03T02:00:00"},
    ]
    monkeypatch.setattr(kb, "baca", lambda awal, akhir, **k: ({}, {}, sesi))
    monkeypatch.setattr(guru_izin, "penanganan", lambda **k: {10: {"cara": "pengganti", "guru_id": "g-lain"}})
    assert AI.jumlah_izin_tanpa_pengganti(SEKARANG) == 1


def test_gerbang_izin_dan_tawaran_mati_tidak_membaca_sumber(monkeypatch, tanpa_operasi):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: False)
    monkeypatch.setattr(gpt, "aktif", lambda: False)

    def tidak_boleh(*_a, **_k):
        raise AssertionError("sumber guru tidak boleh dibaca saat sakelar mati")

    monkeypatch.setattr(guru_izin, "izin_menunggu", tidak_boleh)
    monkeypatch.setattr(guru_izin, "izin_disetujui_sejak", tidak_boleh)
    monkeypatch.setattr(gpt, "semua_tawaran", tidak_boleh)
    hasil = A.kumpulkan(_konteks(), "/tmp/x", sekarang=SEKARANG)
    assert not [i for i in hasil.semua if i.jalur.startswith("/admin/jadwal")]


def test_galat_satu_sumber_guru_hanya_mengosongkan_butirnya(monkeypatch, caplog, gerbang_guru_hidup, tanpa_operasi):
    def gagal(**_k):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(guru_izin, "izin_menunggu", gagal)
    monkeypatch.setattr(gpt, "semua_tawaran", lambda **k: [{"status": "ditawarkan"}])
    with caplog.at_level(logging.WARNING):
        hasil = A.kumpulkan(_konteks(), "/tmp/x", sekarang=SEKARANG)
    judul = [i.judul for i in hasil.semua]
    assert "1 tawaran guru pengganti belum dijawab" in judul
    assert not any("izin guru menunggu" in j for j in judul)
    assert "OperationalError" in caplog.text

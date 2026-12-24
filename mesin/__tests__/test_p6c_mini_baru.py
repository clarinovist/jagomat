"""Layar Buat kelompok Mini (mockup L.miniBaru): pratinjau "Guru X kosong di semua jam ini" lewat jam sibuk guru.

Data sintetis; jam sibuk dibaca dari DB in-memory. Logika JavaScript skrip diperiksa terpisah (lihat laporan).
"""
import html
import sqlite3

import pytest

import jadwal_admin_pages as jap
import jadwal_admin_sibuk as sibuk

GURU_A = "akun_" + "9" * 32
GURU_B = "akun_" + "8" * 32
GURU = {GURU_A: "Guru Satu", GURU_B: "Guru Dua"}
TOKEN = {"csrf": "c", "tinjauan": "t"}
KINI = "2026-12-08T10:00:00"


@pytest.fixture()
def kon_jadwal():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE jadwal_kelompok (id TEXT PRIMARY KEY, guru_id TEXT, nama TEXT)")
    kon.execute("CREATE TABLE jadwal_penempatan (order_id TEXT PRIMARY KEY, guru_id TEXT)")
    kon.execute("CREATE TABLE jadwal_pertemuan (id INTEGER PRIMARY KEY, kelompok_id TEXT, order_id TEXT, "
                "mulai TEXT, menit INTEGER, dibatalkan INTEGER, ke INTEGER)")
    kon.execute("INSERT INTO jadwal_kelompok (id, guru_id) VALUES ('klp_1', ?)", (GURU_A,))
    kon.execute("INSERT INTO jadwal_penempatan VALUES ('kor_1', ?)", (GURU_B,))
    kon.execute("INSERT INTO jadwal_penempatan VALUES ('kor_2', NULL)")
    kon.executemany("INSERT INTO jadwal_pertemuan (kelompok_id, order_id, mulai, menit, dibatalkan) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [("klp_1", None, "2026-12-10T09:00:00", 60, 0),   # guru A, aktif
                     ("klp_1", None, "2026-12-11T09:00:00", 60, 1),   # dibatalkan: tidak dihitung
                     ("klp_1", None, "2028-06-01T09:00:00", 60, 0),   # di luar jendela
                     (None, "kor_1", "2026-12-11T13:00:00", 90, 0),   # guru B (Private), aktif
                     (None, "kor_2", "2026-12-12T13:00:00", 60, 0)])  # penempatan tanpa guru: tidak dihitung
    yield kon
    kon.close()


def test_sesi_guru_memuat_kelompok_dan_private_aktif_dalam_jendela(kon_jadwal):
    hasil = sibuk.sesi_guru(kon_jadwal, [GURU_A, GURU_B], KINI)
    assert hasil == {GURU_A: [["2026-12-10T09:00:00", "2026-12-10T10:00:00"]],
                     GURU_B: [["2026-12-11T13:00:00", "2026-12-11T14:30:00"]]}


def test_sesi_guru_hanya_mengembalikan_guru_yang_diminta(kon_jadwal):
    hasil = sibuk.sesi_guru(kon_jadwal, [GURU_B], KINI)
    assert set(hasil) == {GURU_B}


def test_json_sibuk_memakai_kunci_terurut_tanpa_spasi():
    teks = sibuk.json_sibuk({GURU_B: [], GURU_A: [["2026-12-10T09:00:00", "2026-12-10T10:00:00"]]})
    assert teks == '{"%s":[],"%s":[["2026-12-10T09:00:00","2026-12-10T10:00:00"]]}' % (GURU_B, GURU_A)


def test_halaman_buat_memuat_jam_sibuk_dan_lama_pertemuan_untuk_pratinjau():
    teks = sibuk.json_sibuk({GURU_A: [["2026-12-10T09:00:00", "2026-12-10T10:00:00"]]})
    isi = jap.halaman_buat(TOKEN, GURU, kini=KINI, sibuk_json=teks, menit=60)
    assert 'data-menit="60"' in isi and "data-status-guru" in isi
    assert 'data-sibuk="%s"' % html.escape(teks, quote=True) in isi


def test_halaman_buat_tanpa_data_sibuk_tidak_memberi_atribut_sibuk():
    isi = jap.halaman_buat(TOKEN, GURU, kini=KINI, sibuk_json=None, menit=60)
    assert "data-sibuk" not in isi and 'data-menit="60"' in isi


def test_skrip_pratinjau_memuat_kalimat_status_guru_tanpa_tag_skrip_baru():
    skrip = jap.SKRIP_CEK_JADWAL
    assert "kosong di semua jam ini" in skrip and "bentrok di" in skrip
    assert "<script" not in skrip and "statusGuru(form)" in skrip

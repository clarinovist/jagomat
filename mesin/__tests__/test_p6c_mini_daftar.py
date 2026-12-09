"""Layar Kelompok Mini (daftar): kolom Pertemuan berikut menampilkan "pertemuan ke-N" (mockup L.mini).

Nomor diambil dari pertemuan aktif pertama yang belum mulai (baca saja); tanpa nomor, sel hanya memuat tanggal.
"""
import re
import sqlite3

import jadwal_admin_baca as baca
import jadwal_admin_pages as ui

GURU = {"akun_" + "9" * 32: "guru-satu"}
TOKEN = {"csrf": "c", "tinjauan": "t"}
KELOMPOK_ID = "klp_" + "a" * 32


def _kelompok():
    return {"id": KELOMPOK_ID, "nama": "Mini A", "lokasi": "Ruang 1", "guru_id": "akun_" + "9" * 32,
            "kuota": 5, "terisi": 1, "berikut": "2026-12-10T09:00:00"}


def _basis_pertemuan():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE jadwal_pertemuan (id INTEGER PRIMARY KEY, kelompok_id TEXT, order_id TEXT, "
                "ke INTEGER, mulai TEXT, menit INTEGER, dibatalkan INTEGER)")
    return kon


def test_pertemuan_ke_berikut_tampil_di_sel_pertemuan_berikut():
    isi = ui.blok_daftar([_kelompok()], GURU, TOKEN, berikut_ke={KELOMPOK_ID: 3})
    assert "pertemuan ke-3" in isi


def test_pertemuan_ke_berikut_tanpa_nomor_tidak_menampilkan_label():
    isi = ui.blok_daftar([_kelompok()], GURU, TOKEN)
    assert "pertemuan ke-" not in isi


def test_pertemuan_berikut_memilih_sesi_aktif_pertama_yang_belum_mulai():
    kon = _basis_pertemuan()
    kon.executemany("INSERT INTO jadwal_pertemuan VALUES (?,?,?,?,?,?,?)", [
        (1, KELOMPOK_ID, None, 1, "2026-12-01T09:00:00", 60, 0),
        (2, KELOMPOK_ID, None, 2, "2026-12-03T09:00:00", 60, 1),
        (3, KELOMPOK_ID, None, 3, "2026-12-10T09:00:00", 60, 0),
        (4, KELOMPOK_ID, None, 4, "2026-12-12T09:00:00", 60, 0),
    ])
    hasil = baca.pertemuan_berikut(kon, "2026-12-08T10:00:00")
    assert hasil == {KELOMPOK_ID: 3}


def test_pertemuan_berikut_kosong_bila_kelompok_sudah_selesai():
    kon = _basis_pertemuan()
    kon.execute("INSERT INTO jadwal_pertemuan VALUES (1, ?, NULL, 1, '2026-12-01T09:00:00', 60, 0)", (KELOMPOK_ID,))
    assert baca.pertemuan_berikut(kon, "2026-12-08T10:00:00") == {}


def test_pertemuan_ke_berikut_memakai_kelas_kecil_di_bawah_jam():
    """Label "pertemuan ke-N" memakai kelas kecil (mockup: td small) dan tetap di sel Pertemuan berikut."""
    isi = ui.blok_daftar([_kelompok()], GURU, TOKEN, berikut_ke={KELOMPOK_ID: 3})
    assert re.search(r'<td data-l="[^"]*">[^<]*<small class="admin-kelompok-kecil">pertemuan ke-3</small></td>', isi)

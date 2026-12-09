"""Layar Kelompok Mini (daftar): kolom Pertemuan berikut menampilkan "pertemuan ke-N" (mockup L.mini).

Nomor diambil dari pertemuan aktif pertama yang belum mulai (baca saja); tanpa nomor, sel hanya memuat tanggal.
"""
import re
import sqlite3

import pytest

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



def _kelompok_bentrok():
    return dict(_kelompok(), bentrok=1)


def test_kelas_anggota_tampil_kecil_di_bawah_nama_kelompok():
    # Arrange
    kelas = {KELOMPOK_ID: "kelas 3"}

    # Act
    isi = ui.blok_daftar([_kelompok()], GURU, TOKEN, kelas_kelompok=kelas)

    # Assert
    assert re.search(r'<a class="admin-tautan admin-kelompok-nama" href="[^"]*">Mini A</a>'
                     r'<small class="admin-kelompok-kecil">kelas 3</small>', isi)


def test_kelas_anggota_rentang_memakai_en_dash_bukan_tanda_hubung():
    # Arrange
    kelas = {KELOMPOK_ID: "kelas 4–5"}

    # Act
    isi = ui.blok_daftar([_kelompok()], GURU, TOKEN, kelas_kelompok=kelas)

    # Assert
    assert '<small class="admin-kelompok-kecil">kelas 4–5</small>' in isi
    assert "kelas 4-5" not in isi


def test_kelas_anggota_tanpa_data_tidak_mencetak_baris_kelas():
    # Arrange / Act
    isi = ui.blok_daftar([_kelompok()], GURU, TOKEN, kelas_kelompok={})

    # Assert
    assert 'admin-kelompok-kecil">kelas' not in isi
    assert "kelas ?" not in isi


def test_kelas_anggota_di_atas_chip_bentrok_di_sel_nama():
    # Arrange
    kelompok = _kelompok_bentrok()
    chip = ui._peringatan_chip(kelompok)

    # Act
    isi = ui.blok_daftar([kelompok], GURU, TOKEN, kelas_kelompok={KELOMPOK_ID: "kelas 3"})

    # Assert
    assert chip
    assert '<small class="admin-kelompok-kecil">kelas 3</small>' + chip in isi


@pytest.mark.parametrize("tingkat, hasil", [
    ([3], "kelas 3"),
    ([4, 5], "kelas 4–5"),
    ([5, 3, 4], "kelas 3–5"),
    ([4, 4], "kelas 4"),
    ([None, 4], "kelas 4"),
    ([None], ""),
    ([], ""),
])
def test_label_kelas_tunggal_atau_rentang_min_maks_dari_anggota(tingkat, hasil):
    # Arrange / Act / Assert
    assert ui.label_kelas(tingkat) == hasil


def _basis_penempatan():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE kelas_order (id TEXT PRIMARY KEY, siswa_id INTEGER)")
    kon.execute("CREATE TABLE jadwal_penempatan (order_id TEXT PRIMARY KEY, kelompok_id TEXT)")
    kon.executemany("INSERT INTO kelas_order VALUES (?, ?)",
                    [("kor_1", 7), ("kor_2", 8), ("kor_3", None), ("kor_4", 9)])
    kon.executemany("INSERT INTO jadwal_penempatan VALUES (?, ?)",
                    [("kor_1", "klp_a"), ("kor_2", "klp_a"), ("kor_3", "klp_a"), ("kor_4", "klp_b")])
    return kon


def test_siswa_per_kelompok_satu_kueri_untuk_semua_kelompok_tanpa_siswa_kosong():
    # Arrange
    kon = _basis_penempatan()
    kueri = []
    kon.set_trace_callback(kueri.append)

    # Act
    hasil = baca.siswa_per_kelompok(kon, ["klp_a", "klp_b", "klp_kosong"])

    # Assert
    assert {k: sorted(v) for k, v in hasil.items()} == {"klp_a": [7, 8], "klp_b": [9]}
    assert len([q for q in kueri if q.lstrip().upper().startswith("SELECT")]) == 1


def test_siswa_per_kelompok_tanpa_id_tidak_menyentuh_database():
    # Arrange: koneksi tanpa tabel; kueri apa pun akan gagal
    kon = sqlite3.connect(":memory:")

    # Act / Assert
    assert baca.siswa_per_kelompok(kon, []) == {}

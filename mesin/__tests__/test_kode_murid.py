"""Kode murid JM-XXX-XXX (K-C): format, normalisasi cari, permanen, idempoten, backfill pratinjau vs terapkan."""
import sqlite3

import pytest

import kode_murid as km
import kode_murid_backfill as bf


def _db(tmp_path, n=3):
    path = tmp_path / "latihan.db"
    kon = sqlite3.connect(path)
    kon.execute("CREATE TABLE siswa (id INTEGER PRIMARY KEY, nama TEXT)")
    kon.executemany("INSERT INTO siswa (id, nama) VALUES (?, ?)", [(i, "Anak %d" % i) for i in range(1, n + 1)])
    kon.commit()
    kon.close()
    return path


def test_format_dan_alfabet_tanpa_karakter_mirip():
    for _ in range(200):
        kode = km.buat_kode()
        assert km.kode_sah(kode)
        assert not set(kode[3:].replace("-", "")) & set("0O1IL")


@pytest.mark.parametrize("isian,harap", [
    ("JM-K7P-4QX", "JM-K7P-4QX"), ("jmk7p4qx", "JM-K7P-4QX"), (" k7p 4qx ", "JM-K7P-4QX"), ("K7P-4QX", "JM-K7P-4QX"),
    ("JM-K7P-4Q0", None), ("JM-K7P", None), ("", None), (None, None), ("x" * 30, None)])
def test_normal_isian_cari(isian, harap):
    assert km.normal(isian) == harap


def test_pastikan_idempoten_dan_kode_tidak_bisa_diubah(tmp_path):
    kon = sqlite3.connect(_db(tmp_path))
    kode = km.pastikan(kon, 1, "2026-11-29T00:00:00")
    assert km.pastikan(kon, 1, "2026-11-30T00:00:00") == kode
    assert km.cari(kon, kode) == 1
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("UPDATE kode_murid SET kode='JM-AAA-AAA' WHERE siswa_id=1")
    assert km.ambil(kon, 1) == kode


def test_backfill_pratinjau_tanpa_tulis_lalu_terapkan_idempoten(tmp_path):
    path = _db(tmp_path, n=4)
    sebelum = path.read_bytes()
    assert bf.jalankan(str(path), False) == {"anak": 4, "tanpa_kode": 4, "ditulis": 0}
    assert path.read_bytes() == sebelum
    assert bf.jalankan(str(path), True)["ditulis"] == 4
    assert bf.jalankan(str(path), True) == {"anak": 4, "tanpa_kode": 0, "ditulis": 0}
    kon = sqlite3.connect(path)
    kode = [b[0] for b in kon.execute("SELECT kode FROM kode_murid")]
    assert len(set(kode)) == 4


def test_backfill_melewati_anak_keluarga_terhapus(tmp_path):
    path = _db(tmp_path, n=2)
    kon = sqlite3.connect(path)
    kon.execute("INSERT INTO siswa (id, nama) VALUES (9, 'Dihapus-1')")
    kon.commit()
    kon.close()
    assert bf.jalankan(str(path), True) == {"anak": 2, "tanpa_kode": 2, "ditulis": 2}
    kon = sqlite3.connect(path)
    assert kon.execute("SELECT COUNT(*) FROM kode_murid WHERE siswa_id=9").fetchone()[0] == 0

"""Kolom Tagihan/Hak akses daftar Langganan lama: agregat baca-saja per akun."""
import sqlite3

import admin_subscription as AS


def _kon(dengan_tabel=True):
    kon = sqlite3.connect(":memory:")
    if dengan_tabel:
        kon.execute("CREATE TABLE langganan_invoice (invoice_id TEXT PRIMARY KEY, akun_id TEXT)")
        kon.execute("CREATE TABLE langganan_grant (invoice_id TEXT PRIMARY KEY, akun_id TEXT)")
    return kon


def test_hitung_tagihan_memisahkan_tagihan_tanpa_hak_akses():
    kon = _kon()
    kon.executemany("INSERT INTO langganan_invoice VALUES(?,?)",
                    [("i1", "a"), ("i2", "a"), ("i3", "a"), ("i4", "b")])
    kon.executemany("INSERT INTO langganan_grant VALUES(?,?)", [("i1", "a"), ("i2", "a")])

    hasil = AS._hitung_tagihan(kon, ["a", "b", "c"])

    assert hasil["a"] == {"tagihan": 3, "tagihan_terbuka": 1, "hak_akses": 2}
    assert hasil["b"] == {"tagihan": 1, "tagihan_terbuka": 1, "hak_akses": 0}
    assert hasil["c"] == {"tagihan": 0, "tagihan_terbuka": 0, "hak_akses": 0}


def test_hitung_tagihan_tanpa_tabel_atau_akun_kosong_aman():
    assert AS._hitung_tagihan(_kon(False), ["a"]) == {"a": {"tagihan": 0, "tagihan_terbuka": 0, "hak_akses": 0}}
    assert AS._hitung_tagihan(_kon(), []) == {}

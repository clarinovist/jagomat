"""Ganti paket berstatus dihapus (2 Des 2026, keputusan Pemilik K-C = i): tagihan TIDAK pernah ditahan lagi,
rute lama jadi 404 identik rute tak dikenal tanpa efek, baris sakelar lama tidak merusak pembacaan pengaturan."""
from __future__ import annotations

import sqlite3

import pytest

import jadwal_private_dasar
from kelas_http_kit import (KOSONG, buat, buat_murid, hitung, jam, kidup, kmati, semua_berkas, server,  # noqa: F401
                            unggah)
from cek_http_kit import minta_mentah
from harian_kit import token

KINI = "2026-11-20T09:00:00"
RUTE_LAMA = "/murid/paket/ganti"


@pytest.fixture()
def dua(kidup, tmp_path, monkeypatch):
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    kidup.berkas_jadwal = tmp_path / "jadwal-private.db"
    return kidup


def _permintaan_terbuka_sintetis(server, murid) -> None:
    """Baris lama persis seperti sebelum penghapusan (tabel dan DDL dipertahankan), tanpa putusan = 'terbuka'."""
    with sqlite3.connect(server.berkas_jadwal) as kon:
        for ddl in jadwal_private_dasar._DDL_GANTI_PAKET:
            kon.execute(ddl)
        kon.execute("INSERT INTO ganti_paket_permintaan (akun_id, siswa_id, tujuan, alasan, dibuat) VALUES (?,?,?,?,?)",
                    (murid.id_akun, murid.siswa_id, "mini", None, KINI))


def _jumlah_permintaan(server) -> int:
    with sqlite3.connect(server.berkas_jadwal) as kon:
        return kon.execute("SELECT COUNT(*) FROM ganti_paket_permintaan").fetchone()[0]


def test_permintaan_lama_terbuka_tidak_menahan_buat_tagihan(dua):
    _permintaan_terbuka_sintetis(dua, dua.a)
    kode, isi, _ = buat(dua, dua.a, "mini")
    assert kode == 303 and "ditahan" not in isi
    assert hitung()["kelas_order"] == 1


def test_permintaan_lama_terbuka_tidak_menahan_unggah_bukti(dua):
    assert buat(dua, dua.a, "mini")[0] == 303
    _permintaan_terbuka_sintetis(dua, dua.a)
    assert unggah(dua, dua.a)[0] != 409
    assert hitung()["kelas_bukti"] == 1


def test_get_rute_lama_404_identik_rute_tak_dikenal(dua):
    acuan = minta_mentah(dua, "/murid/paket/tidak-ada-sama-sekali", dua.a.akun)[:2]
    assert acuan[0] == 404
    assert minta_mentah(dua, RUTE_LAMA + "?tujuan=mini", dua.a.akun)[:2] == acuan
    assert minta_mentah(dua, RUTE_LAMA, dua.a.akun)[:2] == acuan


def test_post_rute_lama_404_identik_tanpa_efek(dua):
    _permintaan_terbuka_sintetis(dua, dua.a)
    sebelum = (_jumlah_permintaan(dua), hitung(), semua_berkas(dua))
    acuan = minta_mentah(dua, "/murid/paket/tidak-ada-sama-sekali", dua.a.akun,
                         {"token": token(dua.a.akun, "ganti_paket"), "tujuan": "mini"})[:2]
    hasil = minta_mentah(dua, RUTE_LAMA, dua.a.akun, {"token": token(dua.a.akun, "ganti_paket"), "tujuan": "mini"})[:2]
    assert hasil == acuan  # sama persis dengan rute tak dikenal (POST asing: ditolak sebelum rute, tanpa efek)
    assert (_jumlah_permintaan(dua), hitung(), semua_berkas(dua)) == sebelum

"""Rute laporan orang tua lama sudah dihapus (G3): guru pemilik, akun lain, dan tautan publik.

Jalur `/anak/<id>/laporan-ortu...` dan `/laporan-ortu/<token>` tidak lagi punya penangan. Jawabannya harus sama
dengan jalur tak dikenal pada bentuk yang sama, termasuk saat token masih sah, dan tidak ada efek basis data.
Tabel `laporan_ortu` dan `tautan_laporan` tetap ada (DDL tidak diubah).
"""
from __future__ import annotations

import base64
import http.client
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import database  # noqa: E402
import parent_report_store as toko  # noqa: E402
from http_test_kit import SANDI_GURU, ServerUji  # noqa: E402

GURU = ("guru", SANDI_GURU)
GURU_LAIN = ("guru-lain", "sandi-guru-lain-123")
ADMIN = ("admin-uji", "sandi-admin-uji-123")
ISI = {"versi": 1, "topik": ["Pola Bilangan"], "tahap": {"nomor": 3, "label": "Latihan"},
       "langkah": "Coba sendiri beberapa soal pendek."}
TABEL_LAPORAN = ("laporan_ortu", "tautan_laporan")


@pytest.fixture()
def s(tmp_path, monkeypatch):
    server = ServerUji(tmp_path, monkeypatch)
    auth.tambah_akun("guru-lain", "sandi-guru-lain-123", "guru", path=auth.BERKAS_SANDI)
    auth.tambah_akun("admin-uji", "sandi-admin-uji-123", "admin", path=auth.BERKAS_SANDI)
    with server.buka() as kon:
        server.anak = database.tambah_siswa(kon, "Anak Milik Guru", pemilik="guru")
        server.lid = toko.buat_draf(kon, server.anak, "2026-11-01", "2026-11-30", ISI)
        toko.simpan_catatan(kon, server.anak, server.lid, "Catatan uji.")
        server.token = toko.terbitkan(kon, server.anak, server.lid, "Guru Uji")
    yield server
    server.berhenti()


def _minta(s, jalur, metode="GET", data=None, akun=GURU):
    """Satu permintaan: (status, header tanpa Date, isi mentah). Tanpa mengikuti redirect."""
    kepala = {}
    if akun is not None:
        kepala["Authorization"] = "Basic " + base64.b64encode(":".join(akun).encode()).decode()
    tubuh = None
    if data is not None:
        tubuh = urllib.parse.urlencode(data)
        kepala["Content-Type"] = "application/x-www-form-urlencoded"
    k = http.client.HTTPConnection(s.alamat.split("//")[1], timeout=10)
    try:
        k.request(metode, jalur, body=tubuh, headers=kepala)
        r = k.getresponse()
        return r.status, sorted((a, b) for a, b in r.getheaders() if a.lower() != "date"), r.read()
    finally:
        k.close()


def _dump(s):
    with s.buka() as kon:
        return tuple(kon.iterdump())


def _jalur_lama(anak, lid):
    """Bentuk rute guru lama: daftar, detail, dan setiap subrute aksi."""
    dasar = f"/anak/{anak}/laporan-ortu"
    return [dasar, f"{dasar}/{lid}", f"{dasar}/{lid}/catatan", f"{dasar}/{lid}/terbitkan",
            f"{dasar}/{lid}/tautan", f"{dasar}/{lid}/tautan/cabut", f"{dasar}/{lid}/hapus"]


def _jalur_tak_dikenal(jalur):
    """Pembanding pada kedalaman yang sama: hanya segmen `laporan-ortu` yang diganti."""
    return jalur.replace("laporan-ortu", "tidak-dikenal", 1)


@pytest.mark.parametrize("akun", [GURU, GURU_LAIN, ADMIN, None], ids=["pemilik", "guru_lain", "admin", "anonim"])
def test_rute_guru_laporan_ortu_dijawab_sama_dengan_jalur_tak_dikenal(s, akun):
    sebelum = _dump(s)
    for jalur in _jalur_lama(s.anak, s.lid):
        for metode, data in (("GET", None), ("POST", {"periode": "30hari"})):
            lama = _minta(s, jalur, metode, data, akun)
            tak_dikenal = _minta(s, _jalur_tak_dikenal(jalur), metode, data, akun)
            assert lama == tak_dikenal, (metode, jalur)
    assert _dump(s) == sebelum


@pytest.mark.parametrize("akun", [None, GURU], ids=["anonim", "guru"])
def test_tautan_laporan_publik_tidak_dibuka_walau_token_masih_sah(s, akun):
    sebelum = _dump(s)
    with s.buka() as kon:
        assert toko.ambil_dengan_token(kon, s.token) is not None
    for metode, data in (("GET", None), ("POST", {"catatan": "ubah"})):
        acuan = _minta(s, "/tidak-dikenal-xyz", metode, data, akun)
        for jalur in (f"/laporan-ortu/{s.token}", f"/laporan-ortu/{s.token}?x=1", "/laporan-ortu", "/laporan-ortu/"):
            assert _minta(s, jalur, metode, data, akun) == acuan, (metode, jalur)
    assert _dump(s) == sebelum


def test_penghapusan_rute_tidak_mengubah_tabel_laporan(s):
    with s.buka() as kon:
        sebelum = {t: kon.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in TABEL_LAPORAN}
    _minta(s, f"/anak/{s.anak}/laporan-ortu", "POST", {"periode": "30hari"})
    _minta(s, f"/anak/{s.anak}/laporan-ortu/{s.lid}/tautan/cabut", "POST", {})
    with s.buka() as kon:
        sesudah = {t: kon.execute("SELECT COUNT(*) FROM " + t).fetchone()[0] for t in TABEL_LAPORAN}
    assert sesudah == sebelum == {"laporan_ortu": 1, "tautan_laporan": 1}

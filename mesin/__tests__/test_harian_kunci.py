"""Fase 7-1: kunci tingkat Latihan Harian — penyimpanan aditif dan palang sisi anak."""
from __future__ import annotations

import re

import pytest

import database
import harian_http
import harian_kunci_store as store
import harian_tingkat as ht
from test_harian_http import DASAR, MURID_SATU, _db, _get, _post, server, jam  # noqa: F401


def _anak_satu(uji):
    return uji.anak_satu


def test_tabel_aditif_dibuat_saat_tulis_dan_log_append_only(server):  # noqa: F811
    sid = _anak_satu(server)
    with server.buka() as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE name='harian_kunci_tingkat'").fetchone()
        assert ada is None  # sebelum tulis pertama
    with server.buka() as kon:
        assert store.kunci_untuk(kon, sid) is None
    store.pasang(sid, "t1", "akun_guru_uji", "2026-12-02T01:00:00")
    with server.buka() as kon:
        assert kon.execute("SELECT 1 FROM sqlite_master WHERE name='harian_kunci_tingkat'").fetchone() is not None
        assert kon.execute("SELECT 1 FROM sqlite_master WHERE name='harian_kunci_log'").fetchone() is not None
        assert kon.execute("SELECT tingkat FROM harian_kunci_tingkat WHERE siswa_id=?", (sid,)).fetchone()[0] == "t1"
        assert len([b for b in kon.execute("SELECT * FROM harian_kunci_log WHERE siswa_id=?", (sid,))]) == 1
    store.pasang(sid, "t5", "akun_guru_uji", "2026-12-02T02:00:00")
    assert store.lepas(sid, "akun_guru_uji", "2026-12-02T03:00:00") is True
    assert store.lepas(sid, "akun_guru_uji", "2026-12-02T04:00:00") is False
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM harian_kunci_log WHERE siswa_id=?", (sid,)).fetchone()[0] == 3


def test_kode_asing_ditolak_tanpa_tulis(server):  # noqa: F811
    sid = _anak_satu(server)
    with pytest.raises(store.KunciTidakSah):
        store.pasang(sid, "t9", "akun_guru_uji", "2026-12-02T01:00:00")
    with server.buka() as kon:
        assert kon.execute("SELECT 1 FROM sqlite_master WHERE name='harian_kunci_tingkat'").fetchone() is None


def test_anak_hanya_mendapat_tingkat_terkunci(server, monkeypatch):  # noqa: F811
    sid = _anak_satu(server)
    store.pasang(sid, "t1", "akun_guru_uji", "2026-12-02T01:00:00")
    halaman = _get(server, DASAR, MURID_SATU)
    assert halaman.kode == 200
    assert "Tingkat Latihan Harian kamu diatur guru" in halaman.isi
    assert "Kelas 1" in halaman.isi
    badan = re.sub(r"<style>.*?</style>", "", halaman.isi, flags=re.S)
    assert "Pilih kelas" not in badan and 'class="hr-daftar"' not in badan
    hasil = _post(server, DASAR + "/mulai", {"tingkat": "t6"}, MURID_SATU)
    assert hasil.kode == 303
    tingkat = _db(server, "SELECT tingkat FROM harian_sesi WHERE siswa_id=? ORDER BY id DESC LIMIT 1", (sid,))[0][0]
    assert tingkat == "t1"

    # Mutation: bila palang kunci dimatikan, tingkat asing dari form dipakai.
    monkeypatch.setattr(harian_http.harian_kunci_store, "kunci_untuk", lambda kon, sid: None)
    with server.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute("DELETE FROM harian_sesi WHERE siswa_id=?", (sid,))
    _post(server, DASAR + "/mulai", {"tingkat": "t6"}, MURID_SATU)
    mutan = _db(server, "SELECT tingkat FROM harian_sesi WHERE siswa_id=? ORDER BY id DESC LIMIT 1", (sid,))[0][0]
    assert mutan == "t6"


def test_hapus_kunci_ikut_penghapusan_keluarga(server):  # noqa: F811
    sid = _anak_satu(server)
    store.pasang(sid, "t2", "akun_guru_uji", "2026-12-02T01:00:00")
    import harian_kunci_store
    with server.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        harian_kunci_store.hapus_untuk_siswa(kon, [sid])
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM harian_kunci_tingkat WHERE siswa_id=?", (sid,)).fetchone()[0] == 0
        assert kon.execute("SELECT COUNT(*) FROM harian_kunci_log WHERE siswa_id=?", (sid,)).fetchone()[0] == 0

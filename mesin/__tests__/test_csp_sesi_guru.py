"""CSP halaman sesi guru dan cetak; sufiks /sesi/<id>/... yang tidak dikenal = 404 tanpa menulis direview."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
import guru_murid_http  # noqa: E402
import guru_panel_http  # noqa: E402
from csp_test_kit import assert_skrip_inline_berhash, assert_tanpa_handler_inline  # noqa: E402
from http_test_kit import SANDI_GURU, ServerUji  # noqa: E402

RUTE_TIDAK_DIKENAL = "/rute-tidak-ada-uji"


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    with s.buka() as kon:
        siswa_id = database.tambah_siswa(kon, "Anak Sesi", pemilik="guru")
        sesi_id = database.buat_sesi(kon, siswa_id, seed=7, jumlah_soal=3)
    yield s, sesi_id
    s.berhenti()


def _minta_guru(s, jalur):
    return s.minta(jalur, auth=("guru", SANDI_GURU))


def _tandai_selesai(s, sesi_id):
    with s.buka() as kon:
        kon.execute("UPDATE sesi SET selesai = datetime('now') WHERE id = ?", (sesi_id,))
        kon.commit()


def _direview(s, sesi_id):
    with s.buka() as kon:
        baris = kon.execute("SELECT direview FROM sesi WHERE id = ?", (sesi_id,)).fetchone()
    return baris["direview"]


def _nyalakan_panel_v2(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


def test_halaman_sesi_guru_tampilan_lama_memuat_csp_berhash(server):
    s, sesi_id = server

    kode, isi, header = _minta_guru(s, f"/sesi/{sesi_id}")

    assert kode == 200
    assert_skrip_inline_berhash(header, isi)
    assert_tanpa_handler_inline(isi)


def test_halaman_sesi_guru_dalam_bungkus_v2_memuat_csp_berhash(server, monkeypatch):
    s, sesi_id = server
    _nyalakan_panel_v2(monkeypatch)

    kode, isi, header = _minta_guru(s, f"/sesi/{sesi_id}")

    assert kode == 200
    assert "panel-guru-v2-st" in isi, "halaman tidak memakai shell Panel Guru v2"
    assert_skrip_inline_berhash(header, isi)
    assert_tanpa_handler_inline(isi)


def test_halaman_cetak_sesi_memuat_csp_berhash(server):
    s, sesi_id = server

    kode, isi, header = _minta_guru(s, f"/sesi/{sesi_id}/cetak")

    assert kode == 200
    assert_skrip_inline_berhash(header, isi)
    assert_tanpa_handler_inline(isi)


def test_sesi_selesai_dibuka_guru_mengisi_direview(server):
    s, sesi_id = server
    _tandai_selesai(s, sesi_id)
    assert _direview(s, sesi_id) is None

    kode, _, _ = _minta_guru(s, f"/sesi/{sesi_id}")

    assert kode == 200
    assert _direview(s, sesi_id) is not None


@pytest.mark.parametrize("sufiks", ["zzz", "tinjauan"])  # tinjauan hanya POST (Simpan tinjauan)
def test_sufiks_tak_dikenal_404_identik_dengan_rute_tak_dikenal(server, sufiks):
    s, sesi_id = server
    _tandai_selesai(s, sesi_id)

    acuan_kode, acuan_isi, acuan_header = _minta_guru(s, RUTE_TIDAK_DIKENAL)
    kode, isi, header = _minta_guru(s, f"/sesi/{sesi_id}/{sufiks}")

    assert acuan_kode == 404
    assert kode == acuan_kode
    assert isi == acuan_isi
    assert header["Content-Type"] == acuan_header["Content-Type"]


@pytest.mark.parametrize("sufiks", ["zzz", "tinjauan"])
def test_sufiks_tak_dikenal_tidak_mengisi_direview(server, sufiks):
    s, sesi_id = server
    _tandai_selesai(s, sesi_id)
    assert _direview(s, sesi_id) is None

    _minta_guru(s, f"/sesi/{sesi_id}/{sufiks}")

    assert _direview(s, sesi_id) is None, "sufiks tak dikenal tidak boleh menulis direview"

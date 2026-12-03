"""Langkah 1-2 audit Panel Guru (1 Des 2026): Setelah sesi, Periksa tugas, Ketersediaan, dan daftar Murid memakai panel +
menu samping yang sama dengan beranda, dengan lencana hitungan. Sakelar mati = halaman lama tanpa pg-tata."""
from __future__ import annotations

import re

import pytest

import admin_store
import guru_panel_http
import guru_jadwal_tetap_dasar as tetap
import guru_pertemuan_dasar as dasar
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_jadwal_http import _isi_contoh


@pytest.fixture(autouse=True)
def berkas_catatan(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(tetap.ENV_DB, str(tmp_path / "guru-jadwal-tetap-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    import guru_murid_http
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


def _aktif(isi: str) -> str:
    cocok = re.search(r'<a href="([^"]+)"(?: class="[^"]*")? aria-current="page">', isi)
    return cocok.group(1) if cocok else ""


HALAMAN = (("/guru/periksa", "/guru/tugas-penilaian"), ("/guru/jadwal-tetap", "/guru/jadwal-tetap"),
           ("/guru/murid", "/guru/murid"))


@pytest.mark.parametrize("jalur,menu_aktif", HALAMAN)
def test_sakelar_mati_halaman_lama_tanpa_panel(server, jadwal, jalur, menu_aktif):
    kode, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert kode in (200, 404) and "pg-tata" not in isi and "Menu Panel Guru" not in isi


@pytest.mark.parametrize("jalur,menu_aktif", HALAMAN)
def test_sakelar_hidup_halaman_memakai_panel_dan_menu(server, jadwal, hidup, jalur, menu_aktif):
    kode, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert kode == 200
    assert _aktif(isi) == menu_aktif


def test_lencana_tak_muncul_bila_tidak_ada_antrean(server, jadwal, jam, hidup):
    jam.nilai = "2026-11-20T01:55:00"  # sebelum pertemuan pertama: belum ada catatan yang tertunggak
    _, isi, _ = server.minta("/guru/periksa", auth=AKUN_A)
    assert 'class="pg-lencana"' not in isi


def _halaman_pertemuan(server, jam, jadwal, auth=AKUN_A) -> str:
    jam.nilai = "2026-11-24T01:55:00"
    _, kelas, _ = server.minta("/guru/kelas/" + jadwal["kid_a"], auth=auth)
    pid = re.findall(r"/guru/pertemuan/(\d+)", kelas)[0]
    return server.minta("/guru/pertemuan/" + pid, auth=auth)[1]


def test_setelah_sesi_sakelar_mati_tanpa_dua_kolom(server, jadwal, jam):
    isi = _halaman_pertemuan(server, jam, jadwal)
    assert 'class="pertemuan-dua-st"' not in isi and "pertemuan-samping-st\"" not in isi.split("</style>", 1)[-1]
    assert '<details class="pertemuan-pratinjau-st"><summary>' in isi



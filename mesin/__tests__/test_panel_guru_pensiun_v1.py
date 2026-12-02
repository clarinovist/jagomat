"""Pensiun cabang v1 Panel Guru (P8c): sakelar panel hidup hanya memakai Panel Guru v2.
Rute lama yang masih dibuka guru dialihkan 303 ke padanan v2; sakelar mati tetap halaman lama tanpa alihan."""
from __future__ import annotations

import pytest

import guru_panel_http
import teacher_shell
from cek_http_kit import AKUN_A, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_panel_guru_http import berkas_catatan, jadwal  # noqa: F401


@pytest.fixture()
def panel_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def test_jadwal_lama_dialihkan_ke_jadwal_mengajar_saat_panel_hidup(server, jadwal, panel_hidup):
    kode, _, hdr = minta_mentah(server, "/guru/jadwal", akun=AKUN_A)
    assert kode == 303 and hdr.get("Location") == "/guru/jadwal-mengajar"


def test_jadwal_lama_tetap_halaman_lama_tanpa_alihan_saat_panel_mati(server, jadwal):
    kode, isi, hdr = minta_mentah(server, "/guru/jadwal", akun=AKUN_A)
    assert kode == 200 and "pg-tata" not in isi and hdr.get("Location") is None


def test_periksa_daftar_tetap_halaman_lama_tanpa_alihan_saat_panel_mati(server, jadwal):
    kode, _, hdr = minta_mentah(server, "/guru/periksa", akun=AKUN_A)
    assert kode == 200 and hdr.get("Location") is None


def test_tampilan_latihan_tetap_beranda_lama_tanpa_alihan_saat_panel_mati(server, jadwal):
    kode, isi, hdr = minta_mentah(server, "/guru?tampilan=latihan", akun=AKUN_A)
    assert kode == 200 and "pg-tata" not in isi and hdr.get("Location") is None


def test_topbar_jadwal_saya_mengarah_ke_jadwal_mengajar_saat_panel_hidup(server, jadwal, panel_hidup):
    _, isi, _ = server.minta("/guru/cari", auth=AKUN_A)
    assert 'href="/guru/jadwal-mengajar"' in isi and 'href="/guru/jadwal"' not in isi


def test_beranda_v2_main_tanpa_inline_style_saat_panel_hidup(server, jadwal, panel_hidup):
    _, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert "style=" not in isi[isi.index("<main"):isi.index("</main>")]


def test_tujuan_jadwal_guru_mengikuti_sakelar_panel(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    assert teacher_shell._tujuan_jadwal_guru() == "/guru/jadwal-mengajar"
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    assert teacher_shell._tujuan_jadwal_guru() == "/guru/jadwal"

"""Pensiun halaman lama guru (P8c): rute lama yang masih dibuka guru dialihkan 303 ke padanannya di Panel Guru."""
from __future__ import annotations

import teacher_shell
from cek_http_kit import AKUN_A, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_panel_guru_http import berkas_catatan, jadwal  # noqa: F401


def test_jadwal_lama_dialihkan_ke_jadwal_mengajar(server, jadwal):
    kode, _, hdr = minta_mentah(server, "/guru/jadwal", akun=AKUN_A)
    assert kode == 303 and hdr.get("Location") == "/guru/jadwal-mengajar"


def test_topbar_jadwal_saya_mengarah_ke_jadwal_mengajar(server, jadwal):
    _, isi, _ = server.minta("/guru/cari", auth=AKUN_A)
    assert 'href="/guru/jadwal-mengajar"' in isi and 'href="/guru/jadwal"' not in isi


def test_beranda_main_tanpa_inline_style(server, jadwal):
    _, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert "style=" not in isi[isi.index("<main"):isi.index("</main>")]


def test_tujuan_jadwal_guru_ke_panel():
    assert teacher_shell._tujuan_jadwal_guru() == "/guru/jadwal-mengajar"

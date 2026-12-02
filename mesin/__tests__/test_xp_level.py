"""XP dan Level (Fase F, P3 30 Nov 2026): +10 per benar Latihan Harian + Ulangi, naik tiap 500, hanya anak sendiri."""
import pytest

import akses_harian
import harian_http
import harian_pages
import ulangi_http
import xp_level
from test_harian_http import (MURID_DUA, MURID_SATU, _get, _hapus_html, _mulai, _post, _selesaikan,  # noqa: F401
                              jam, server)
from test_ulangi_salah_http import _jawab_u, _kunci_huruf, _mulai_ulangi, _sumber


@pytest.mark.parametrize("total, teks", [(0, "Level 1 · 0 / 500 XP"), (490, "Level 1 · 490 / 500 XP"),
                                         (500, "Level 2 · 0 / 500 XP"), (3340, "Level 7 · 340 / 500 XP")])
def test_ambang_level_tiap_500_tanpa_julukan(total, teks):
    assert xp_level.Xp(total).teks == teks


@pytest.fixture
def xp_hidup(server, monkeypatch):
    monkeypatch.setattr(xp_level, "aktif", lambda: True)
    return server


def test_sakelar_mati_tanpa_xp_di_beranda(server):
    sesi = _mulai(server)
    _selesaikan(server, sesi)
    assert "XP" not in _hapus_html(_get(server, "/murid").isi)


def test_xp_dari_jawaban_benar_bonus_harian_dan_hanya_anak_sendiri(xp_hidup):
    """Sejak 2 Des 2026: jawaban benar +10 dan bonus +50 sekali saat target gratis (1 sesi) tercapai."""
    sesi = _mulai(xp_hidup)
    _selesaikan(xp_hidup, sesi, benar=True)
    kedua = _mulai(xp_hidup, "t2", MURID_DUA)
    _selesaikan(xp_hidup, kedua, MURID_DUA, benar=False)
    assert "Level 1 · 150 / 500 XP" in _hapus_html(_get(xp_hidup, "/murid").isi)
    dua = _hapus_html(_get(xp_hidup, "/murid", MURID_DUA).isi)
    assert "Level 1 · 50 / 500 XP" in dua and "150 / 500" not in dua


def test_jawaban_benar_di_ulangi_ikut_dihitung_dan_halaman_orang_tua(xp_hidup, monkeypatch):
    monkeypatch.setattr(ulangi_http, "aktif", lambda: True)
    monkeypatch.setattr(akses_harian, "akses", lambda k, s, kini: akses_harian.Akses(True, "langganan", "2027-12-31"))
    sesi = _mulai(xp_hidup)
    _selesaikan(xp_hidup, sesi, benar=False)
    sesi_u = _mulai_ulangi(xp_hidup)
    _jawab_u(xp_hidup, sesi_u, 1, _kunci_huruf(xp_hidup, *_sumber(xp_hidup, sesi_u, 1)))
    with xp_hidup.buka() as kon:
        assert xp_level.hitung(kon, xp_hidup.anak_satu).total == 10
        ringkas = harian_http.ringkasan_untuk_orang_tua(kon, xp_hidup.anak_satu)
        xp = harian_http.xp_untuk_orang_tua(kon, xp_hidup.anak_satu)
    assert "Level 1 · 10 / 500 XP" in harian_pages.blok_orang_tua(ringkas, xp)

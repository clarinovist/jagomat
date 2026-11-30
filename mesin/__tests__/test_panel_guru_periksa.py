"""Periksa tugas di Panel Guru (langkah 4 audit, 1 Des 2026): tata letak mockup tanpa mengubah form, token, atau privasi.
Fixture dan data sintetis dari test_guru_periksa_http. Sakelar panel mati = markup lama."""
from __future__ import annotations

import re

import pytest

import guru_panel_http
from cek_http_kit import AKUN_A, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_periksa_http import (  # noqa: F401
    POLA_ID_MENTAH,
    RUTE,
    _halaman_periksa,
    db_catatan_periksa,
    periksa,
)
from test_guru_tugas_http import berkas_tugas, tugas  # noqa: F401


@pytest.fixture()
def hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def test_detail_panel_dua_kolom_dengan_antrean_dan_akibat(server, periksa, hidup):
    kode, isi, _ = _halaman_periksa(server, periksa["sesi"])
    assert kode == 200 and 'class="pg-tata"' in isi and 'class="periksa-dua-st"' in isi
    assert "Antrean periksa 1" in isi and 'href="%s/%d" aria-current="page"' % (RUTE, periksa["sesi"]) in isi
    assert "Setelah selesai diperiksa" in isi and "Soal yang ditandai" in isi
    assert "Anda" in isi and "komentarmu" not in isi and "Kamu cukup" not in isi
    assert "Catatan sesi berikutnya" in isi  # tugas Private: materi diisikan ke catatan sesi berikutnya
    assert "/%d" % periksa["total"] in isi and "periksa-skor-st" in isi
    assert re.search(r'<fieldset class="periksa-soal-st periksa-soal-kartu-st[^"]*"><legend>Soal 1</legend>', isi)
    assert 'name="bahas_1"' in isi and 'name="komentar_1"' in isi and 'name="aksi" value="selesai"' in isi
    assert not POLA_ID_MENTAH.search(isi.split("<main", 1)[1].split("</main>", 1)[0])


def test_detail_panel_mati_markup_lama(server, periksa):
    kode, isi, _ = _halaman_periksa(server, periksa["sesi"])
    assert kode == 200 and 'class="pg-tata"' not in isi.split("</style>", 1)[-1]
    assert 'class="periksa-dua-st"' not in isi.split("</style>", 1)[-1] and "Setelah selesai diperiksa" not in isi


def test_antrean_panel_memakai_kartu_berbaris(server, periksa, hidup):
    kode, isi, _ = server.minta(RUTE, auth=AKUN_A)
    assert kode == 200 and 'class="pg-tata"' in isi and 'class="periksa-antre-st"' in isi
    assert "Antrean periksa 1" in isi and "periksa-avatar-st" in isi


def test_kartu_akibat_mini_tanpa_klaim_isi_otomatis_materi():
    import guru_periksa_pages as pages
    assert "Catatan sesi berikutnya" in pages._kartu_akibat("Private")
    mini = pages._kartu_akibat("Mini Class")
    assert "Catatan sesi berikutnya" not in mini and "Akun anak" in mini and "Halaman orang tua" in mini

"""Lomba guru v2 ikut tata letak mockup `lomba.html` (guru): judul + pemilih, laci Tugaskan, panel anak, sering salah.

Data sintetis di `ServerUji` (fixture `s` dari test_guru_lomba_v2). Hanya tampilan; palang dan 404 identik tetap diuji
di modul Lomba lain.
"""
from __future__ import annotations

import re

from test_guru_lomba_v2 import (  # noqa: F401 - `s` adalah fixture 7d, dipakai ulang
    EVENT_ID, SENIN_UJI, _aktifkan, _token, raw, s,
)
from test_guru_lomba_panel import _sesi, _teks  # noqa: E402
import contest_paket as PK  # noqa: E402


def test_tanpa_anak_di_alamat_panel_anak_pertama_terbuka_dan_baris_ditandai(s):
    _aktifkan(s, s.a1)
    _aktifkan(s, s.a2)

    kode, _, isi = raw(s, "/guru/lomba")

    teks = _teks(isi)
    assert kode == 200
    assert 'v2-panel-anak"' in teks and "Atur untuk Anak Sintetis A1" in teks
    assert re.search(r'<a class="v2-anak-b" href="[^"]*anak=%d" aria-current="true">' % s.a1, teks)
    assert not re.search(r'anak=%d" aria-current' % s.a2, teks)
    assert "Anak Guru Lain" not in teks


def test_judul_lomba_dengan_nama_event_dan_pemilih_di_kepala(s):
    _aktifkan(s, s.a1)

    teks = _teks(raw(s, "/guru/lomba")[2])

    kepala = re.search(r'<header class="v2-judul-l v2-judul-baris">(.*?)</header>', teks, re.S).group(1)
    assert "<h1>Lomba</h1>" in kepala and "Grand Final Corexis 2026 · " in kepala
    assert 'class="v2-pilih-ev" method="get"' in kepala and 'name="token"' not in kepala


def test_laci_tugaskan_di_kartu_anak_dan_tokennya_tetap_token_pertama(s):
    _aktifkan(s, s.a1)

    isi = raw(s, "/guru/lomba")[2]

    teks = _teks(isi)
    laci, panel = teks.index('class="v2-laci-t"'), teks.index('v2-panel-anak"')
    pertama = teks.index('name="token"')
    assert teks.index("Anak di lomba ini") < laci < pertama < panel
    assert 'action="/guru/lomba/tugaskan"' in teks[laci:panel] and _token(isi) in teks[laci:panel]
    assert "Hanya anak yang kamu pegang." in teks


def test_panel_paling_sering_salah_dari_sesi_event_ini(s):
    _aktifkan(s, s.a1)
    _sesi(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=6)

    teks = _teks(raw(s, "/guru/lomba?event=%s&anak=%d" % (EVENT_ID, s.a1))[2])

    blok = teks[teks.index("Paling sering salah"):teks.index("Atur untuk")]
    assert re.search(r"salah [1-9][0-9]* dari [1-9][0-9]*", blok)


def test_panel_tanpa_salah_tidak_menampilkan_bagian_sering_salah(s):
    _aktifkan(s, s.a1)
    _sesi(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=10)

    teks = _teks(raw(s, "/guru/lomba?event=%s&anak=%d" % (EVENT_ID, s.a1))[2])

    assert "Paling sering salah" not in teks


def test_catat_hasil_sebelum_hari_lomba_berupa_chip_di_judul(s):
    _aktifkan(s, s.a1)

    teks = _teks(raw(s, "/guru/lomba")[2])

    assert re.search(r'<h2>Catat hasil lomba <span class="v2-chip v2-c-netral">Muncul setelah [^<]+</span></h2>', teks)

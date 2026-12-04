"""Grid ketuk jadwal tetap guru v2 (Fase 4, K1): kontrak form tetap, skrip berhash terdaftar.

Grid hanya mengisi 28 select yang sudah ada; payload bawaan form v2 harus sama persis dengan form v1.
Perilaku JS diuji manual di browser terisolasi (lihat laporan); di sini kontrak markup + CSP.
"""
from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_browser  # noqa: E402
import guru_jadwal_grid as grid  # noqa: E402
import guru_jadwal_grid_browser as gb  # noqa: E402
import guru_jadwal_tetap_aturan as aturan  # noqa: E402
import guru_jadwal_tetap_pages as kt  # noqa: E402
from form_serial_kit import nama_kontrol, serialisasi_form  # noqa: E402

AKTIF = ((1, 900, 1140), (2, 900, 1140), (3, 930, 1140), (6, 540, 720), (6, 780, 840))


def _tampilan(**ubah):
    dasar = {"pilihan": AKTIF, "opsi_mulai": (date(2026, 12, 21), date(2026, 12, 28)), "mulai_terpilih": None,
             "token": "tok-ubah"}
    return {**dasar, **ubah}


def test_payload_bawaan_form_grid_sama_dengan_form_v1():
    baru, lama = grid.form_ubah(_tampilan()), kt._form_ubah(_tampilan())
    assert serialisasi_form(baru) == serialisasi_form(lama)
    assert ("h3a_m", "930") in serialisasi_form(baru) and ("h6b_s", "840") in serialisasi_form(baru)


def test_tidak_ada_field_baru_hanya_28_select_token_dan_mulai():
    html = grid.form_ubah(_tampilan())
    assert nama_kontrol(html) == set(aturan.KUNCI_FORM) | {"token", kt.KUNCI_MULAI}
    for kunci in aturan.KUNCI_FORM:
        assert html.count('name="%s"' % kunci) == 1
    # Tombol grid tidak bernama dan type=button: tidak pernah ikut terkirim/mengirim form.
    tombol = re.findall(r'<button type="button" class="jt-sel"[^>]*>', html)
    assert tombol and all("name=" not in t for t in tombol)


def test_grid_tersembunyi_tanpa_js_dan_dropdown_di_atur_menit():
    html = grid.form_ubah(_tampilan())
    assert '<div class="jt-grid" data-grid hidden>' in html
    assert '<details class="jt-atur-menit" data-atur-menit><summary>Atur menit (30 menit)</summary>' in html
    assert html.index("data-atur-menit") < html.index('name="h1a_m"')
    assert 'action="%s" data-grid-jadwal>' % kt.RUTE in html


def test_grid_tujuh_hari_per_jam_dengan_label_aksesibel():
    html = grid.grid(AKTIF)
    jam = list(grid.rentang_jam(AKTIF))
    assert jam == list(range(6, 21))
    assert html.count('class="jt-sel"') == 7 * len(jam)
    assert 'aria-label="Senin 15.00–16.00"' in html and 'aria-pressed="false"' in html


def test_rentang_jam_diperluas_bila_jadwal_keluar_rentang():
    assert list(grid.rentang_jam(((1, 300, 360), (2, 1290, 1350)))) == list(range(5, 23))


def test_tanpa_token_tanpa_form():
    assert grid.form_ubah(_tampilan(token=None)) == ""


def test_skrip_statis_tanpa_handler_inline_dan_terdaftar_di_lengkapi_respons():
    assert "{" + "}" not in gb.SKRIP_GRID_JADWAL and "%s" not in gb.SKRIP_GRID_JADWAL
    html = grid.form_ubah(_tampilan())
    assert not re.search(r"\son[a-z]+=", html)
    halaman = ("<html><body>%s</body></html>" % html).encode()
    isi, izin = assistant_browser.lengkapi_respons(halaman)
    assert ("<script>" + gb.SKRIP_GRID_JADWAL + "</script>").encode() in isi
    assert "'sha256-%s'" % gb.HASH_GRID_JADWAL in izin


def test_deteksi_hanya_atribut_form_bukan_teks():
    assert gb.memiliki_grid_jadwal(b'<form method="post" data-grid-jadwal>')
    assert not gb.memiliki_grid_jadwal(b"<p>data-grid-jadwal</p>")
    assert not assistant_browser.lengkapi_respons(b"<html><body><p>data-grid-jadwal</p></body></html>")[1]

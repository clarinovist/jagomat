"""Beranda anak mengikuti mockup Ruang Anak 30 Nov 2026: pita sapaan bermaskot, kartu berikon, kartu Peta amber, tombol
Kabari berbentuk pil. Murni render (tanpa DB), data sintetis, tanpa JS."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import beranda_anak  # noqa: E402
import child_beranda_ikon as ikon  # noqa: E402
import child_beranda_style_mockup as gaya  # noqa: E402
import harian_pages  # noqa: E402
import paket_belajar_gate  # noqa: E402
import student_pages  # noqa: E402


def test_ikon_hiasan_tanpa_warna_tetap_dan_tanpa_skrip():
    for svg in (ikon.PETA, ikon.BINTANG, ikon.API, ikon.LONCENG, ikon.ORANG):
        assert svg.startswith("<svg") and 'aria-hidden="true"' in svg and "currentColor" in svg
        assert "#" not in svg and "<script" not in svg and "style=" not in svg


def test_sumber_css_beranda_mockup_tanpa_hex_di_luar_token():
    for modul in (gaya, ikon):
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b", Path(modul.__file__).read_text(encoding="utf-8"))


def test_sapaan_membungkus_hero_dengan_maskot_tanpa_mengubah_h1():
    html = student_pages._hero_sapaan("Raka")
    assert html.startswith('<div class="murid-sapa-st">') and 'class="murid-sapa-maskot-st"' in html
    assert '<h1 id="judul-sapaan">Halo, Raka!</h1>' in html and 'class="ceria-hero"' in html


def test_sapaan_meng_escape_nama():
    html = student_pages._hero_sapaan("<b>x</b>")
    assert "<b>x</b>" not in html and "&lt;b&gt;x&lt;/b&gt;" in html


def test_bagian_menambah_kelas_kartu_hanya_bila_diminta():
    polos = beranda_anak._bagian("j", "Judul", "<p>x</p>")
    kelas = beranda_anak._bagian("j", "Judul", "<p>x</p>", "murid-buka-st")
    assert '<div class="st-kartu"><p>x</p></div>' in polos
    assert '<div class="st-kartu murid-buka-st"><p>x</p></div>' in kelas


def test_kartu_beruntun_berikon_api_dan_tetap_memuat_teks_lama():
    html = harian_pages.kartu_beruntun(5)
    assert "5 hari beruntun" in html and "murid-ik-api-st" in html and html.count("<svg") == 1
    assert harian_pages.kartu_beruntun(0) == ""


def test_kartu_belajar_guru_berikon_dengan_judul_di_dalam_kartu(monkeypatch):
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    html = beranda_anak.kartu_belajar_bareng(ada_paket=False, ada_ortu=True)
    assert re.search(
        r'<div class="st-kartu murid-buka-st murid-putus-st"><span class="murid-ik-st"><svg[^>]*>.*?</svg></span>'
        r'<div><h2 class="murid-judul-kartu-st" id="judul-belajar-guru">Belajar bareng guru</h2>', html)


def test_kartu_belajar_guru_berbingkai_putus_putus_dan_judul_tanpa_margin():
    css = gaya.GAYA_BERANDA_MOCKUP
    assert ".murid-latihan-lain-st > .st-kartu.murid-putus-st { border-style: dashed;" in css
    assert ".murid-buka-st h2 { margin: 0; }" in css


def test_kartu_utama_beranda_bersapaan_hanya_di_bawah_pita_sapaan():
    css = gaya.GAYA_BERANDA_MOCKUP
    aturan_utama = [baris for baris in css.splitlines() if "[data-utama]" in baris and "{" in baris]
    assert aturan_utama and all(".murid-beranda-st:has(.murid-sapa-st) " in baris for baris in aturan_utama)


def test_kartu_utama_tanpa_grid_judul_sedang_dan_maskot_besar_disembunyikan():
    css = gaya.GAYA_BERANDA_MOCKUP
    assert "background-image: none" in css and "font: 800 1.5rem/1.25" in css and "2.65rem" not in css
    assert ".murid-beranda-st:has(.murid-sapa-st) .st-kartu-baris[data-utama] .murid-ilustrasi-st { display: none; }" in css

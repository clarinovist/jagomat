"""Kontrak statis cetak Peta untuk WebKit/Safari (tanpa Playwright, tanpa browser).

Runner ini tidak memasang WebKit; tes mengunci aturan CSS yang paling sering beda di Safari
(prefiks `-webkit-print-color-adjust`, fallback `page-break-*`, tanpa `position: fixed` saat cetak)
dan memastikan tombol laporan tidak lagi bergantung pada dialog cetak. Render Safari nyata
tetap checklist manual (lihat `docs/spec.md`).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import peta_style_laporan_v3  # noqa: E402
import peta_style_laporan_v4 as v4  # noqa: E402
import peta_style_lembar  # noqa: E402
import peta_v3_halaman1 as halaman1  # noqa: E402


def test_cetak_v4_memakai_fallback_webkit_tanpa_fixed():
    css = v4.GAYA_CETAK_V4
    assert "@page laporan-v4 { size: A4 portrait; margin: 8mm; }" in css
    assert "break-before: page; page-break-before: always;" in css
    assert "break-inside: avoid; page-break-inside: avoid;" in css
    assert "position: fixed" not in css


def test_cetak_v3_mengunci_warna_cetak_dan_fallback_halaman():
    css = peta_style_laporan_v3.GAYA_PETA_V3
    assert "-webkit-print-color-adjust: exact; print-color-adjust: exact;" in css
    assert "break-before: page; page-break-before: always;" in css
    assert "break-inside: avoid; page-break-inside: avoid;" in css


def test_lembar_satu_halaman_tanpa_margin_dan_warna_cetak():
    css = peta_style_lembar.GAYA_LEMBAR
    assert "@page { size: A4 portrait; margin: 0; }" in css
    assert "-webkit-print-color-adjust: exact; print-color-adjust: exact;" in css
    assert "transform-origin: top left" in css  # skala HP tanpa gulir mendatar


def test_laporan_v4_memakai_unduhan_pdf_v3_tetap_tombol_cetak():
    assert halaman1.RUTE_UNDUH == "/murid/orang-tua/peta/pdf"
    assert "Unduh laporan (PDF)" == halaman1.COPY_UNDUH
    v4 = halaman1._tombol_unduh({"versi": 4})
    assert 'href="/murid/orang-tua/peta/pdf"' in v4 and "data-peta-cetak" not in v4
    v3 = halaman1._tombol_unduh({"versi": 3})
    assert 'data-peta-cetak' in v3 and "Unduh PDF" in v3

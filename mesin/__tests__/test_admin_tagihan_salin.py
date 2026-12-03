"""Detail tagihan: tombol "Salin kode tagihan" (P9-2) lewat skrip berhash CSP, dengan kode yang tetap bisa diseleksi.

Yang dibuktikan: kode tampil di `<code>` yang bisa diseleksi, tombol bertipe button tanpa `onclick` inline, kode
di-escape, skrip salin punya jalur Clipboard dan cadangan pilih-teks, dan hash setiap `<script>` pada respons cocok
dengan CSP. Data sintetis (order dari `pesanan_http_kit`).
"""
from __future__ import annotations

import base64
import hashlib
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_tagihan_browser as browser  # noqa: E402
import admin_tagihan_pages as tagihan_ui  # noqa: E402
from admin_pesanan_kit import login_admin, minta_admin, order_bayar  # noqa: E402
from pesanan_http_kit import bayar, jam, keluarga, server, tertutup  # noqa: E402,F401

KODE_SINTETIS = "kor_" + "e" * 32
POLA_SKRIP = re.compile(r"<script>(.*?)</script>", re.S)


@pytest.fixture()
def admin(bayar):
    return login_admin(bayar)


def _hash_csp(isi_skrip: str) -> str:
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(isi_skrip.encode()).digest()).decode()


def test_kode_salin_memuat_kode_di_code_dan_tombol_bertipe_button():
    # Arrange, Act
    isi = tagihan_ui.kode_salin(KODE_SINTETIS)

    # Assert
    assert '<code class="admin-id" id="kode-tagihan">%s</code>' % KODE_SINTETIS in isi
    assert 'type="button"' in isi and tagihan_ui.COPY_SALIN in isi
    assert "onclick" not in isi


def test_kode_salin_meng_escape_kode_yang_tidak_aman():
    isi = tagihan_ui.kode_salin('x"><script>alert(1)</script>')

    assert "<script>" not in isi
    assert "&lt;script&gt;" in isi and "&quot;" in isi


def test_skrip_salin_punya_jalur_clipboard_dan_cadangan_pilih_teks():
    skrip = browser.SKRIP_SALIN_KODE

    assert "navigator.clipboard.writeText" in skrip
    assert "getSelection" in skrip and "selectNodeContents" in skrip
    assert "addEventListener('click'" in skrip
    assert "%(" not in skrip and browser.ID_KODE in skrip and browser.ID_TOMBOL in skrip


def test_detail_tagihan_memuat_skrip_salin_dengan_hash_csp_cocok(bayar, admin):
    # Arrange
    order, _trx = order_bayar(bayar)

    # Act
    kode, isi, tajuk = minta_admin(bayar, "/admin/pesanan/tagihan?kode=" + order["order_id"], admin)

    # Assert
    assert kode == 200
    skrip = POLA_SKRIP.findall(isi)
    assert any(browser.SKRIP_SALIN_KODE in s for s in skrip)
    for isi_skrip in skrip:
        assert _hash_csp(isi_skrip) in tajuk["Content-Security-Policy"]
    assert 'id="kode-tagihan"' in isi and 'id="salin-kode-tagihan"' in isi
    assert 'id="kode-tagihan">%s</code>' % order["order_id"] in isi
    assert "onclick" not in isi


def test_detail_tagihan_tanpa_zona_bahaya_tetap_memuat_skrip_salin(bayar, admin):
    order, _trx = order_bayar(bayar)

    _kode, isi, tajuk = minta_admin(bayar, "/admin/pesanan/tagihan?kode=" + order["order_id"], admin)

    assert "data-konfirmasi" not in isi
    assert any(browser.SKRIP_SALIN_KODE in s for s in POLA_SKRIP.findall(isi))
    assert "'sha256-" in tajuk["Content-Security-Policy"]



def test_sel_bukti_pdf_tautan_unduh_gambar_tetap_buka():
    pdf = tagihan_ui._sel_bukti({"nomor": 1, "jalur": "/admin/pesanan/bukti?id=3", "mime": "application/pdf"})[-1]
    assert 'href="/admin/pesanan/bukti?id=3&amp;unduh=1"' in pdf and tagihan_ui.COPY_UNDUH_PDF in pdf
    gambar = tagihan_ui._sel_bukti({"nomor": 1, "jalur": "/admin/pesanan/bukti?id=3", "mime": "image/png"})[-1]
    assert "unduh=1" not in gambar and ">%s<" % tagihan_ui.COPY_BUKA in gambar
    assert tagihan_ui._sel_bukti({"nomor": 1, "jalur": "/x?id=1", "mime": "application/pdf",
                                  "keadaan": "dihapus"})[-1] == ""

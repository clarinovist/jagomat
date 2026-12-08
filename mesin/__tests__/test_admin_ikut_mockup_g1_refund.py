"""Ikut mockup Pengembalian dana (G1, 8 Des 2026): tombol kirim "Catat pengembalian" dan Batal sebaris di form.

Data SINTETIS. Tanpa I/O dan tanpa DB; hanya render form.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pesanan_detail_pages as dp  # noqa: E402

TOKEN = ("csrf-sintetis", "tinjauan-sintetis")
TOMBOL_BATAL = '<a class="admin-tombol admin-tombol-sekunder" href="">%s</a>' % dp.COPY_BATAL_REFUND


def test_tombol_kirim_refund_memakai_copy_catat_pengembalian_gaya_bahaya():
    # Arrange / Act
    form = dp.form_refund(TOKEN, 49000)

    # Assert
    assert '<button class="admin-tombol admin-bahaya" type="submit">Catat pengembalian</button>' in form


def test_batal_sebaris_dengan_submit_di_dalam_form_dan_bukan_tombol_kirim():
    # Arrange / Act
    form = dp.form_refund(TOKEN, 49000)

    # Assert: tautan (bukan button), berada di baris yang sama dengan submit, dan tetap di dalam form
    assert TOMBOL_BATAL in form
    assert form.index(TOMBOL_BATAL) < form.index("</form>")
    assert "<button" in form and form.count('type="submit"') == 1
    assert '<button class="admin-tombol admin-tombol-sekunder"' not in form


def test_lipatan_refund_tidak_lagi_memuat_batal_di_luar_form():
    # Arrange / Act
    isi = dp.zona_refund(dp.form_refund(TOKEN, 49000))

    # Assert
    assert isi.count(TOMBOL_BATAL) == 1
    assert isi.index(TOMBOL_BATAL) < isi.index("</form>") < isi.index("</details>")


def test_zona_refund_harian_dan_kelas_memuat_batal_sebaris_sekali():
    # Arrange: form Latihan Harian dan Paket Belajar lewat jalur yang sama dengan admin_pesanan_http
    import admin_pesanan_http as ph

    # Act
    zona = [ph._zona_harian({"bisa_refund": True, "rupiah": 49000, "nominal": None}, TOKEN),
            ph._zona_kelas({"bisa_refund": True, "rupiah": 49000, "nominal": None}, TOKEN)]

    # Assert
    for isi in zona:
        assert isi.count(TOMBOL_BATAL) == 1 and isi.index(TOMBOL_BATAL) < isi.index("</form>")

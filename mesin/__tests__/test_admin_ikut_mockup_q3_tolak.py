"""Q3 admin ikut mockup (8 Des 2026): Tolak bukti Paket Belajar memakai pola tombol halaman verifikasi.

Tombol ada di pembungkus `hidden` dan form tampil di markup, jadi tanpa JavaScript Tolak tetap bisa dilakukan.
Skrip verifikasi membuka form dan mengatur tombol. Server tetap memeriksa sandi dan tinjauan (tidak diuji di sini).
"""
import re

import admin_verifikasi_browser as browser
import kelas_admin_pages as kelas_ui

TOKEN = ("csrf-sintetis", "tinjauan-sintetis")


def test_tolak_paket_belajar_memakai_tombol_bukan_details_summary():
    # Arrange / Act
    isi = kelas_ui._form_tolak(TOKEN)

    # Assert
    assert isi.startswith('<div class="admin-form-tolak"><div hidden><button')
    assert 'data-buka-tolak aria-expanded="false"' in isi
    assert "<details" not in isi and "<summary" not in isi


def test_form_tolak_paket_belajar_tampil_di_markup_tanpa_disabled():
    # Arrange / Act
    isi = kelas_ui._form_tolak(TOKEN)

    # Assert
    assert re.search(r'<form method="post" action="%s" data-konfirmasi="[^"]*">' % kelas_ui.RUTE_TOLAK, isi)
    assert "disabled" not in isi


def test_skrip_verifikasi_membuka_tolak_lewat_pembungkus_dan_menyembunyikan_form():
    # Arrange
    skrip = browser.SKRIP_KUNCI_SETUJU

    # Act / Assert
    assert "tombol.closest('.admin-form-tolak')" in skrip
    assert "tombol.parentNode.hidden = false;" in skrip
    assert "form.hidden = true;" in skrip

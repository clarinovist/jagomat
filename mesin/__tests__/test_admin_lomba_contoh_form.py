"""Formulir Unggah contoh soal Lomba (T4b-F) lewat HTTP nyata: zona seret, Format lomba, batas berkas, dan galat yang menyebut batas."""
import re

import pytest

import admin_lomba_contoh_pages as pages
import admin_pages
from admin_style import GAYA_ADMIN
import lomba_contoh_bentuk as B
import lomba_contoh_dasar as dasar
from cek_http_kit import AKUN_ADMIN, server  # noqa: F401
from csp_test_kit import assert_skrip_inline_berhash
from test_admin_lomba_contoh_http import (  # noqa: F401
    PDF, _cookie, _db, _halaman_bank, _kepala_admin, _kirim, _sepi, _unggah_sah, contoh)

FORMAT_CONTOH = "25 soal · 90 menit · ada isian"
RUTE_BANK = "/admin/lomba?tab=bank"
RUTE_DETAIL = "/admin/lomba/contoh/%s"


def _pdf_ke(indeks):
    isi = PDF[:-len(b"\n%%EOF\n")] + str(indeks).encode() + b"\n%%EOF\n"
    return ("contoh%d.pdf" % indeks, isi, "application/pdf")


def _format_db(tmp_path):
    import sqlite3
    kon = sqlite3.connect(_db(tmp_path))
    try:
        return kon.execute("SELECT format_lomba, format_beda FROM contoh_berkas").fetchall()
    finally:
        kon.close()


def test_tab_bank_memuat_zona_seret_dan_kolom_format_tanpa_centang(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    isi = _halaman_bank(server, cookie).decode("utf-8")

    # Assert
    assert "Pilih atau seret berkas soal" in isi and "data-zona-berkas" in isi
    assert 'name="format_lomba" maxlength="80" placeholder="%s"' % FORMAT_CONTOH in isi
    assert "Bila berbeda dari 35 soal, format event perlu kode baru (lihat tab Event)." in isi
    assert 'name="format_beda"' not in isi
    assert "(maks. 5)" not in isi
    assert "PDF, JPG, atau PNG · beberapa berkas sekaligus · maks. 20 MB per berkas" in isi
    assert "Unggah dan mulai pemetaan" in isi


def test_skrip_zona_seret_hanya_memakai_api_aman():
    # Arrange / Act
    skrip = pages.SKRIP_UNGGAH

    # Assert
    assert "dragover" in skrip and "'drop'" in skrip and "preventDefault" in skrip
    assert "innerHTML" not in skrip and "</script" not in skrip.lower()


def test_lima_berkas_sekaligus_diterima(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, isi, _h = _unggah_sah(server, cookie, [_pdf_ke(i) for i in range(5)], bank_baru="", format_lomba="")

    # Assert
    teks = isi.decode("utf-8")
    assert kode == 303, teks[teks.find("<main"):][:500]
    assert len(dasar.daftar()) == 5


def test_enam_berkas_ditolak_dengan_pesan_batas_tanpa_efek(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, isi, _h = _unggah_sah(server, cookie, [_pdf_ke(i) for i in range(6)], bank_baru="", format_lomba="")

    # Assert
    assert kode == 400
    assert "maksimal 5 berkas" in isi.decode("utf-8")
    assert _sepi(tmp_path)


def test_format_lomba_disimpan_dan_menyalakan_format_beda(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie, format_lomba="  %s  " % FORMAT_CONTOH)

    # Assert
    assert kode == 303
    assert _format_db(tmp_path) == [(FORMAT_CONTOH, 1)]


def test_format_lomba_kosong_jadi_format_standar(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie, format_lomba="   ")

    # Assert
    assert kode == 303
    assert _format_db(tmp_path) == [(None, 0)]


@pytest.mark.parametrize("teks", ["x" * (B.MAKS_FORMAT_LOMBA + 1), "baris\npertama"], ids=["panjang", "dua-baris"])
def test_format_lomba_tidak_sah_ditolak_tanpa_efek(server, tmp_path, contoh, teks):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, _isi, _h = _unggah_sah(server, cookie, format_lomba=teks)

    # Assert
    assert kode == 400
    assert _sepi(tmp_path)


def test_detail_menampilkan_format_lomba_yang_di_escape(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)
    _unggah_sah(server, cookie, format_lomba="<b>25 soal</b>")
    berkas = dasar.daftar()[0]["id"]

    # Act
    kode, isi, _h = _kirim(server, "GET", RUTE_DETAIL % berkas, b"", _kepala_admin(cookie))

    # Assert
    teks = isi.decode("utf-8")
    assert kode == 200
    assert "&lt;b&gt;25 soal&lt;/b&gt;" in teks and "<b>25 soal</b>" not in teks


def test_skrip_zona_seret_menyalakan_kelas_aktif_saat_berkas_diseret():
    # Arrange / Act
    skrip = pages.SKRIP_UNGGAH

    # Assert
    assert "admin-zona-aktif" in skrip and "classList" in skrip
    assert "dragenter" in skrip and "dragleave" in skrip and "'drop'" in skrip


def test_tab_bank_memuat_skrip_zona_berhash_di_csp_bersama_skrip_konfirmasi(server, tmp_path, contoh):
    # Arrange
    cookie = _cookie(server, AKUN_ADMIN)

    # Act
    kode, isi, header = _kirim(server, "GET", RUTE_BANK, b"", _kepala_admin(cookie))

    # Assert
    assert kode == 200
    assert pages.SKRIP_UNGGAH.encode() in isi
    assert admin_pages.SKRIP_KONFIRMASI_LOGIN.encode() in isi
    assert_skrip_inline_berhash({"Content-Security-Policy": header["content-security-policy"]}, isi)


def test_gaya_zona_seret_memakai_token_tanpa_hex():
    # Arrange / Act
    zona = re.search(r"\.admin-zona-berkas\s*\{([^}]*)\}", GAYA_ADMIN)
    aktif = re.search(r"\.admin-zona-berkas\.admin-zona-aktif\s*\{([^}]*)\}", GAYA_ADMIN)

    # Assert
    assert zona is not None and aktif is not None
    assert "var(--admin-" in zona.group(1) and "#" not in zona.group(1)
    assert "var(--admin-" in aktif.group(1) and "#" not in aktif.group(1)

"""Kotak masuk pembayaran: pencarian lewat POST, kata kunci tidak masuk URL (T4c-0).

Data sintetis lewat harness HTTP `hidup` (akun murid dan tagihan harian). Nama anak hanya di body POST.
"""
from __future__ import annotations

import re

import pytest

from admin_pesanan_kit import login_admin, minta_admin
from harian_kit import buat, buat_murid, hidup, jam, mati, server  # noqa: F401

RUTE = "/admin/pesanan"
NAMA_ALFA = "Anak Alfa"  # sintetis
NAMA_BETA = "Anak Beta"  # sintetis
POLA_CSRF = re.compile(r'name="csrf" value="([^"]+)"')
POLA_FORM_CARI = re.compile(r'<form [^>]*role="search"[^>]*>')
POLA_HREF = re.compile(r'href="([^"]*)"')


@pytest.fixture
def kotak(hidup):
    admin = login_admin(hidup)
    for akun, nama in (("murid-a", NAMA_ALFA), ("murid-b", NAMA_BETA)):
        assert buat(hidup, buat_murid(hidup, akun, nama))[0] == 303
    return admin


def _daftar(hidup, admin):
    kode, isi, _tajuk = minta_admin(hidup, RUTE + "?status=semua", admin)
    assert kode == 200
    return isi


def _csrf(isi):
    return POLA_CSRF.search(isi).group(1)


def test_form_cari_memakai_post_dan_membawa_csrf(hidup, kotak):
    isi = _daftar(hidup, kotak)
    form = POLA_FORM_CARI.search(isi)
    assert form is not None and 'method="post"' in form.group(0)
    assert 'method="get"' not in form.group(0)
    assert 'name="csrf"' in isi


def test_post_cari_dengan_token_sah_memfilter(hidup, kotak):
    csrf = _csrf(_daftar(hidup, kotak))
    kode, isi, _tajuk = minta_admin(hidup, RUTE, kotak, {"csrf": csrf, "q": NAMA_ALFA, "status": "semua"})
    assert kode == 200
    assert NAMA_ALFA in isi and NAMA_BETA not in isi


def test_post_cari_tanpa_csrf_ditolak_403_tanpa_menggema_kata_kunci(hidup, kotak):
    kode, isi, _tajuk = minta_admin(hidup, RUTE, kotak, {"q": NAMA_ALFA, "status": "semua"})
    assert kode == 403
    assert NAMA_ALFA not in isi


def test_post_cari_dengan_csrf_salah_ditolak_403(hidup, kotak):
    kode, isi, _tajuk = minta_admin(hidup, RUTE, kotak,
                                    {"csrf": "token-salah", "q": NAMA_ALFA, "status": "semua"})
    assert kode == 403
    assert NAMA_ALFA not in isi


def test_post_cari_dengan_field_tak_dikenal_ditolak_400(hidup, kotak):
    csrf = _csrf(_daftar(hidup, kotak))
    kode, _isi, _tajuk = minta_admin(hidup, RUTE, kotak, {"csrf": csrf, "q": NAMA_ALFA, "x": "1"})
    assert kode == 400


def test_get_q_tidak_memfilter_dan_tidak_menggema(hidup, kotak):
    kode, isi, _tajuk = minta_admin(hidup, RUTE + "?status=semua&q=Anak%20Alfa", kotak)
    assert kode == 200
    assert NAMA_ALFA in isi and NAMA_BETA in isi          # tidak difilter: kedua baris tampil
    assert 'value="Anak Alfa"' not in isi                 # tidak digemakan ke kotak cari
    assert "q=Anak" not in isi


def test_hasil_post_cari_tidak_membawa_kata_kunci_di_tautan(hidup, kotak):
    csrf = _csrf(_daftar(hidup, kotak))
    _kode, isi, _tajuk = minta_admin(hidup, RUTE, kotak, {"csrf": csrf, "q": NAMA_ALFA, "status": "semua"})
    assert all("q=" not in tautan for tautan in POLA_HREF.findall(isi))
    assert NAMA_ALFA in isi                              # nama hanya sebagai data baris


def test_pager_hasil_cari_memakai_post_dan_membawa_kata_kunci_di_isian(hidup, kotak):
    for nomor in range(1, 10):  # sembilan anak sintetis: lebih dari satu halaman (PER_HALAMAN = 8)
        assert buat(hidup, buat_murid(hidup, "murid-g%d" % nomor, "Anak Gema %d" % nomor))[0] == 303
    csrf = _csrf(_daftar(hidup, kotak))
    _kode, isi, _tajuk = minta_admin(hidup, RUTE, kotak, {"csrf": csrf, "q": "Anak Gema", "status": "semua"})
    assert '<input type="hidden" name="q" value="Anak Gema">' in isi
    assert 'action="/admin/pesanan"' in isi and "Berikutnya" in isi
    assert all("q=" not in tautan for tautan in POLA_HREF.findall(isi))

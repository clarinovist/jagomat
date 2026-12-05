"""G2A — font lokal admin dan Honor guru di Aturan les (data sintetis).

Satu sumber data honor dipakai dua halaman: bagian Aturan les menulis lewat rute baru,
`/admin/honor` tetap memakai rute lamanya. Tidak ada DB nyata yang disentuh.
"""
from __future__ import annotations

import html
import os
import re
import time
from pathlib import Path

import pytest

import admin_http
import admin_pola
import auth
import admin_pages
import admin_security
import admin_style
import database
import design_tokens as T
import font_lokal
import guru_honor_dasar as hd
import pengaturan_les as pl
from admin_honor_aturan_http import AKSI_SIMPAN, RUTE as RUTE_HONOR, TARGET, revisi
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_MURID, SANDI_ADMIN, minta_mentah
from pesanan_transfer_http_kit import server  # noqa: F401

RUTE_LES = "/admin/kelas/pengaturan-les"
POLA_FORM = re.compile(r'<form method="post" action="([^"]+)"[^>]*>(.*?)</form>', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)"')


def _form(isi: str, aksi: str) -> str:
    return next(badan for a, badan in POLA_FORM.findall(isi) if a == aksi)


def _hidden(badan: str) -> dict:
    return {nama: html.unescape(nilai) for nama, nilai in POLA_HIDDEN.findall(badan)}


@pytest.fixture()
def siap(server, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setenv(hd.ENV_BERKAS_DB, str(tmp_path / "honor-g2a.db"))
    with database.buka(server.db) as kon:
        pl.simpan(kon, {"honor_guru_aktif": "1", "pengganti_tawar_aktif": "1"},
                  "admin_sintetis", "2026-12-02 10.00.00")
    return server


def _aturan():
    return hd.aturan_aktif(path=Path(os.environ[hd.ENV_BERKAS_DB]))


def _simpan_aturan(private=63, mini=27, tanggal=11):
    return hd.simpan_aturan(private, mini, tanggal, "admin_sintetis", "2026-12-02T09:00:00",
                            path=Path(os.environ[hd.ENV_BERKAS_DB]))


def _token(cookie, *, revisi_form=None, sekarang=None, aksi=AKSI_SIMPAN, target=TARGET):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    isi = {"target_id": target,
           "target_revisi": revisi(_aturan()) if revisi_form is None else revisi_form}
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, aksi, isi, sekarang=sekarang),
            "reauth": SANDI_ADMIN}


def test_head_admin_memakai_font_lokal_sameorigin_dan_css_memakai_token_font():
    isi = admin_pages.halaman_admin("aturan_les", "", pengguna="Pengelola Uji").decode()
    assert font_lokal.tag_font_lokal() in isi
    assert '/aset/font-plus-jakarta-sans-800-v1.ttf' in isi
    assert '/aset/font-be-vietnam-pro-400-v1.ttf' in isi
    assert "fonts.googleapis.com" not in isi and "fonts.gstatic.com" not in isi
    assert "fonts.googleapis.com" not in admin_style.GAYA_ADMIN
    assert T.FONT_HEADLINE in admin_style.GAYA_ADMIN
    assert T.FONT_BODY in admin_style.GAYA_ADMIN
    assert T.FONT_LAYAR not in admin_style.GAYA_ADMIN


def test_aturan_les_menampilkan_nilai_honor_aktif_dan_flag_baca_saja(siap):
    cookie = login_admin(siap)
    awal = _simpan_aturan()
    kode, isi, _ = minta_admin(siap, RUTE_LES, cookie)
    assert kode == 200
    badan = _form(isi, RUTE_HONOR)
    assert set(_hidden(badan)) == {"csrf", "tinjauan"}
    assert sorted(re.findall(r'name="(\w+)"', badan)) == sorted(
        ["csrf", "tinjauan", "reauth", "persen_private", "persen_mini", "tanggal_bayar"])
    for nama, nilai in (("persen_private", 63), ("persen_mini", 27), ("tanggal_bayar", 11)):
        assert 'name="%s"' % nama in badan and 'value="%d"' % nilai in badan
    assert badan.count("% dari yang ditransfer klien ÷ 8") == 2
    assert "bulan berikutnya" in badan
    assert "Berlaku sejak" in isi and admin_pola.tanggal_wib(awal["berlaku_sejak"]) in isi
    assert "Akses guru pengganti sampai laporan dikirim" in isi
    assert "Ubah di Sakelar" in isi and 'href="/admin/sakelar' in isi
    assert "pengganti_tawar_aktif" not in badan  # penulis tetap satu: form Sakelar lama
    # Form aturan lama tidak berubah isiannya, kecuali sandi admin wajib (N2, 5 Des 2026).
    assert set(re.findall(r'name="(\w+)"', _form(isi, RUTE_LES))) == set(pl.DEFINISI) | {"csrf", "tinjauan", "reauth"}


def test_simpan_honor_di_aturan_les_dibaca_juga_oleh_halaman_honor_lama(siap):
    cookie = login_admin(siap)
    revisi_awal = revisi(_aturan())
    data = {**_token(cookie), "persen_private": "61", "persen_mini": "29", "tanggal_bayar": "17"}
    kode, _isi, tajuk = minta_admin(siap, RUTE_HONOR, cookie, data)
    assert kode == 303 and tajuk["Location"] == RUTE_LES
    aturan = _aturan()
    assert (aturan["persen_private"], aturan["persen_mini"], aturan["tanggal_bayar"]) == (61, 29, 17)
    for jalur in (RUTE_LES, "/admin/honor"):
        kode, isi, _ = minta_admin(siap, jalur, cookie)
        assert kode == 200
        for nama, nilai in (("persen_private", 61), ("persen_mini", 29), ("tanggal_bayar", 17)):
            assert 'name="%s"' % nama in isi and 'value="%d"' % nilai in isi
    # Form usang ditolak konflik; revisi aturan ikut diikat tinjauan.
    lama = {**_token(cookie, revisi_form=revisi_awal), "persen_private": "70",
            "persen_mini": "30", "tanggal_bayar": "18"}
    assert minta_admin(siap, RUTE_HONOR, cookie, lama)[0] == 409
    # /admin/honor tetap bisa mengubah aturan yang sama lewat handler lamanya.
    kode, isi, _ = minta_admin(siap, "/admin/honor", cookie)
    data_lama = {**_hidden(_form(isi, "/admin/honor/aturan")), "persen_private": "55",
                 "persen_mini": "26", "tanggal_bayar": "8", "reauth": SANDI_ADMIN}
    assert minta_admin(siap, "/admin/honor/aturan", cookie, data_lama)[0] == 303
    assert (_aturan()["persen_private"], _aturan()["tanggal_bayar"]) == (55, 8)
    kode, isi, _ = minta_admin(siap, RUTE_LES, cookie)
    assert kode == 200 and 'value="55"' in isi and 'value="8"' in isi


@pytest.mark.parametrize("ubah", [
    {"reauth": None},
    {"csrf": "salah"},
    {"tinjauan": None},
    {"sekarang": lambda: int(time.time()) - 1000},
    {"persen_private": "101"},
    {"persen_mini": "0"},
    {"tanggal_bayar": "29"},
])
def test_tolak_tanpa_sandi_csrf_tinjauan_basi_atau_nilai_di_luar_batas(siap, ubah):
    cookie = login_admin(siap)
    awal = _aturan()
    data = _token(cookie)
    for kunci, nilai in ubah.items():
        if nilai is None:
            data.pop(kunci, None)
        elif callable(nilai):
            data = _token(cookie, sekarang=nilai())
        else:
            data[kunci] = nilai
    data.setdefault("persen_private", "61")
    data.setdefault("persen_mini", "29")
    data.setdefault("tanggal_bayar", "17")
    kode, _isi, _ = minta_admin(siap, RUTE_HONOR, cookie, data)
    assert kode in (400, 403)
    assert _aturan() == awal


@pytest.mark.parametrize("akun", [
    None,
    AKUN_A,
    AKUN_MURID,
])
@pytest.mark.parametrize("metode,jalur", [("get", RUTE_HONOR), ("post", RUTE_HONOR)])
def test_non_admin_mendapat_404_identik(siap, akun, metode, jalur):
    acuan = minta_mentah(siap, "/admin/tidak-ada-sama-sekali", akun)
    if metode == "post":
        kode, isi, tajuk = minta_mentah(siap, jalur, akun, {"csrf": "x", "reauth": "x"})
    else:
        kode, isi, tajuk = minta_mentah(siap, jalur, akun)
    assert (kode, isi) == (acuan[0], acuan[1]) and kode == 404
    assert "Location" not in tajuk

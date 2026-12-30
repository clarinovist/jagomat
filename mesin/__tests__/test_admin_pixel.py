"""Kartu "Meta Pixel" di Pengaturan layanan: POST /admin/iklan/pixel lewat HTTP nyata, akses, dan mutation guard.

Data sintetis di tmp_path; ID Pixel contoh. Tanpa jaringan keluar.
"""
import html
import logging
import re
import sqlite3
from pathlib import Path

import pytest

import admin_pixel_pages as ui
import database
import meta_pixel
import meta_pixel_atur
import pengaturan_les
from akun_ortu_kit import daftarkan, pasang_pin
from harian_mutasi_kit import uji_mutasi
from pixel_kit import KINI, OLEH, PIXEL, baris_pixel, pasang_pixel, tanam_mentah
from test_akun_ortu_http import SANDI_ADMIN, _identitas, minta
from test_registration_ortu_http import mode_ortu, server  # noqa: F401

RUTE = "/admin/iklan/pixel"
HALAMAN = "/admin/sakelar"
TUJUAN = "/admin/sakelar?hasil=pixel_tersimpan#pixel-iklan"
PIXEL_LAIN = "9876543210"
TOKEN_SALAH_TEMPEL = "EAAsintetisTokenSalahTempel0123456789"
LINTAS_SITUS = {"Sec-Fetch-Site": "cross-site"}
_POLA_FORM = re.compile(r'<form[^>]*action="/admin/iklan/pixel"[^>]*>(.*?)</form>', re.S)
_POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)"')


@pytest.fixture
def funnel(mode_ortu, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    return mode_ortu


@pytest.fixture
def admin(funnel):
    return _identitas(None, "admin")


def _kartu(isi: str) -> str:
    return isi.split('id="%s"' % ui.ID_KARTU, 1)[1].split("</section>", 1)[0]


def _isian(server, admin) -> dict:
    """csrf dan tinjauan persis seperti yang dirender kartu."""
    kode, isi, _ = minta(server, HALAMAN, **admin)
    assert kode == 200
    badan = _POLA_FORM.search(isi).group(1)
    return {nama: html.unescape(nilai) for nama, nilai in _POLA_HIDDEN.findall(badan)}


def _kirim(server, admin, pixel_id, *, ganti=None, hapus=(), header=None, isian=None):
    data = {**(isian or _isian(server, admin)), "pixel_id": pixel_id, "reauth": SANDI_ADMIN, **(ganti or {})}
    for kunci in hapus:
        data.pop(kunci, None)
    return minta(server, RUTE, data=data, header=header, **admin)


# --- kartu ----------------------------------------------------------------------------------------------

def test_kartu_belum_diisi_ada_di_panel_layanan_sesudah_kontak_bantuan(funnel, admin):
    kode, isi, _ = minta(funnel, HALAMAN, **admin)
    assert kode == 200
    panel = isi.split('id="panel-layanan"', 1)[1]
    assert panel.index('id="dukungan"') < panel.index('id="%s"' % ui.ID_KARTU)
    kartu = _kartu(isi)
    assert "Meta Pixel (iklan Facebook dan Instagram)" in kartu and ">Mati</span>" in kartu
    assert "Belum diisi, jadi Meta belum menerima apa pun dari jagomat.id." in kartu
    assert "Tidak pernah dipasang di halaman anak." in kartu and "META_PIXEL_ID" not in isi
    form = _POLA_FORM.search(isi).group(1)
    masukan = re.search(r'<input[^>]*name="pixel_id"[^>]*>', form).group(0)
    for atribut in ('type="text"', 'inputmode="numeric"', 'pattern="[0-9]*"', 'maxlength="20"', 'value=""'):
        assert atribut in masukan, atribut
    assert "required" not in masukan and 'name="reauth"' in form and "Simpan ID Pixel" in form


def test_kartu_aktif_menampilkan_id_waktu_wib_dan_nama(funnel, admin):
    assert _kirim(funnel, admin, PIXEL)[0] == 303
    kartu = _kartu(minta(funnel, HALAMAN, **admin)[1])
    assert ">Aktif</span>" in kartu and 'value="%s"' % PIXEL in kartu
    assert re.search(r"ID %s\. Diperbarui \d+ \w+ \d{4}, \d\d\.\d\d WIB oleh admin-sintetis\." % PIXEL, kartu)


def test_waktu_tersimpan_utc_tampil_dalam_wib(funnel, admin):
    pasang_pixel()  # KINI = 2026-12-31 00.00 UTC
    assert "Diperbarui 31 Des 2026, 07.00 WIB" in _kartu(minta(funnel, HALAMAN, **admin)[1])


def test_sesi_basic_baca_saja(funnel):
    pasang_pixel()
    kode, isi, _ = minta(funnel, HALAMAN, basic=("admin-sintetis", SANDI_ADMIN))
    assert kode == 200 and not _POLA_FORM.search(isi)
    assert PIXEL in _kartu(isi) and 'name="pixel_id"' not in isi


# --- simpan, ubah, matikan ------------------------------------------------------------------------------

def test_simpan_ubah_matikan_menambah_baris_hanya_saat_berubah(funnel, admin):
    kode, _, header = _kirim(funnel, admin, " %s " % PIXEL)
    assert (kode, header["Location"]) == (303, TUJUAN) and baris_pixel() == [PIXEL]
    assert _kirim(funnel, admin, PIXEL)[0] == 303 and baris_pixel() == [PIXEL]
    assert _kirim(funnel, admin, PIXEL_LAIN)[0] == 303 and baris_pixel() == [PIXEL, PIXEL_LAIN]
    assert _kirim(funnel, admin, "")[0] == 303 and baris_pixel() == [PIXEL, PIXEL_LAIN, "mati"]
    assert _kirim(funnel, admin, "")[0] == 303 and len(baris_pixel()) == 3
    assert meta_pixel.id_pixel() is None


def test_matikan_saat_belum_pernah_diisi_tanpa_baris(funnel, admin):
    assert _kirim(funnel, admin, "")[0] == 303 and baris_pixel() == []


def test_umpan_balik_tampil_di_panel_layanan_dan_tab_dibuka(funnel, admin):
    kode, isi, _ = minta(funnel, HALAMAN + "?hasil=pixel_tersimpan", **admin)
    assert kode == 200
    panel_sakelar = isi.split('id="panel-sakelar"', 1)[1].split('id="panel-layanan"', 1)[0]
    panel_layanan = isi.split('id="panel-layanan"', 1)[1]
    assert "Pengaturan Meta Pixel tersimpan." in panel_layanan
    assert "Pengaturan Meta Pixel tersimpan." not in panel_sakelar
    assert "hasil=(pendaftaran|pixel)_tersimpan" in isi


def test_kunci_pixel_tidak_ikut_aturan_les(funnel):
    assert meta_pixel_atur.KUNCI not in pengaturan_les.DEFINISI
    pasang_pixel()
    assert meta_pixel_atur.KUNCI not in pengaturan_les.semua()


# --- isian ditolak --------------------------------------------------------------------------------------

@pytest.mark.parametrize("isian", [
    chr(0x661) * 15, chr(0xff11) * 15, "12345 67890", PIXEL + "\n", "\t" + PIXEL, "1" * 21, "1" * 9, "-" + PIXEL,
    TOKEN_SALAH_TEMPEL, "1234567890');alert(1)//",
], ids=["arab", "lebar", "spasi_tengah", "newline", "tab", "21_digit", "9_digit", "minus", "token", "skrip"])
def test_format_salah_400_tanpa_tulis_dan_tanpa_gema(funnel, admin, caplog, isian):
    pasang_pixel(PIXEL_LAIN)
    with caplog.at_level(logging.DEBUG):
        kode, isi, _ = _kirim(funnel, admin, isian)
    assert kode == 400 and "ID Pixel harus 10 sampai 20 angka, tanpa huruf. Tidak ada yang diubah." in isi
    assert isian not in isi and html.escape(isian) not in isi
    assert isian not in caplog.text and baris_pixel() == [PIXEL_LAIN]


def test_penanda_mati_tidak_bisa_dikirim_sebagai_isian(funnel, admin):
    pasang_pixel(PIXEL_LAIN)
    assert _kirim(funnel, admin, meta_pixel_atur.MATI)[0] == 400
    assert baris_pixel() == [PIXEL_LAIN]


def test_revisi_usang_409_tanpa_menimpa(funnel, admin):
    lama = _isian(funnel, admin)
    pasang_pixel(PIXEL_LAIN)
    kode, isi, _ = _kirim(funnel, admin, PIXEL, isian=lama)
    assert kode == 409 and "ID Pixel sudah diubah sejak halaman ini dibuka." in isi
    assert baris_pixel() == [PIXEL_LAIN]


def test_kirim_ganda_tidak_menambah_baris(funnel, admin):
    isian = _isian(funnel, admin)
    assert _kirim(funnel, admin, PIXEL, isian=isian)[0] == 303
    assert _kirim(funnel, admin, PIXEL, isian=isian)[0] == 409
    assert baris_pixel() == [PIXEL]


@pytest.mark.parametrize("ubah,kode_harap", [
    (dict(ganti={"reauth": "sandi-salah-sintetis"}), 403),
    (dict(hapus=("reauth",)), 403),
    (dict(hapus=("csrf",)), 403),
    (dict(hapus=("tinjauan",)), 403),
    (dict(ganti={"asing": "1"}), 400),
    (dict(ganti={"revisi": "0"}), 400),
    (dict(hapus=("pixel_id",)), 400),
    (dict(header=LINTAS_SITUS), None),
], ids=["sandi_salah", "tanpa_sandi", "tanpa_csrf", "tanpa_tinjauan", "field_asing", "revisi_dari_form",
        "tanpa_isian", "asal_lain"])
def test_penjagaan_form_tanpa_efek(funnel, admin, ubah, kode_harap):
    kode, _, header = _kirim(funnel, admin, PIXEL, **ubah)
    assert "Location" not in header and (kode == kode_harap if kode_harap else kode in (400, 403, 404))
    assert baris_pixel() == []


# --- akses ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("peran", ["anonim", "murid", "mode_anak", "guru", "ortu", "ortu_basic"])
def test_bukan_admin_404_identik_tanpa_membaca_atau_menulis(funnel, monkeypatch, peran):
    hasil = daftarkan(funnel.lembaga_id)
    pasang_pin(hasil)
    identitas = _identitas(hasil, peran)
    acuan = minta(funnel, "/admin/tidak-ada", data={}, **identitas)

    def tolak(*a, **kw):
        raise AssertionError("penyimpanan Pixel disentuh sebelum palang admin")

    monkeypatch.setattr(meta_pixel_atur, "simpan", tolak)
    monkeypatch.setattr(meta_pixel_atur, "keadaan", tolak)
    kode, isi, _ = minta(funnel, RUTE, data={"pixel_id": PIXEL, "reauth": SANDI_ADMIN}, **identitas)
    assert (kode, isi) == acuan[:2] and kode == 404
    assert baris_pixel() == []


@pytest.mark.parametrize("peran", ["anonim", "murid", "guru", "admin"])
def test_get_rute_404_seperti_rute_admin_tak_dikenal(funnel, peran):
    identitas = _identitas(None, peran) if peran in ("anonim", "guru", "admin") else {}
    if peran == "murid":
        identitas = _identitas(daftarkan(funnel.lembaga_id), peran)
    acuan = minta(funnel, "/admin/tidak-ada", **identitas)
    kode, isi, _ = minta(funnel, RUTE, **identitas)
    assert (kode, isi) == acuan[:2] and kode == 404


# --- DB rusak -------------------------------------------------------------------------------------------

def _rusakkan_tabel(server) -> None:
    with server.buka() as kon:
        kon.execute("DROP TABLE pengaturan_les")
        kon.execute("CREATE TABLE pengaturan_les (id INTEGER)")


def test_db_rusak_kartu_galat_bagian_lain_tetap_tampil(funnel, admin):
    pasang_pixel()
    _rusakkan_tabel(funnel)
    kode, isi, _ = minta(funnel, HALAMAN, **admin)
    assert kode == 200
    kartu = _kartu(isi)
    assert 'role="alert"' in isi and ui.COPY_GALAT_BACA in kartu and not _POLA_FORM.search(isi)
    assert 'id="kesiapan"' in isi and 'id="dukungan"' in isi


def test_db_rusak_halaman_publik_tetap_200_tanpa_pixel(funnel, caplog):
    pasang_pixel()
    _rusakkan_tabel(funnel)
    with caplog.at_level(logging.WARNING):
        kode, isi, header = minta(funnel, "/?dari=iklan")
    assert kode == 200 and "fbq(" not in isi and "facebook" not in header["Content-Security-Policy"]
    assert meta_pixel.id_pixel() is None and PIXEL not in caplog.text


def test_berkas_db_bukan_sqlite_mematikan_pixel_tanpa_galat(tmp_path, monkeypatch, caplog):
    rusak = tmp_path / "rusak.db"
    rusak.write_bytes(b"bukan sqlite " * 64)
    monkeypatch.setattr(database, "BAWAAN", rusak)
    with caplog.at_level(logging.WARNING):
        assert meta_pixel.id_pixel() is None
    assert str(rusak) not in caplog.text
    with pytest.raises(RuntimeError):
        meta_pixel_atur.keadaan()


# --- baca -----------------------------------------------------------------------------------------------

def test_baca_tidak_membuat_berkas_atau_tabel(tmp_path, monkeypatch):
    path = tmp_path / "belum-ada.db"
    monkeypatch.setattr(database, "BAWAAN", path)
    assert meta_pixel_atur.keadaan() == meta_pixel_atur.Keadaan(None, 0, None, None)
    assert meta_pixel.id_pixel() is None and not path.exists()
    sqlite3.connect(str(path)).close()
    assert meta_pixel.id_pixel() is None
    with sqlite3.connect(str(path)) as kon:
        assert kon.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == 0


def test_revisi_hanya_milik_kunci_pixel():
    pasang_pixel()
    awal = meta_pixel_atur.keadaan()
    with database.buka() as kon:
        pengaturan_les.simpan(kon, {"xp_level_aktif": "1"}, OLEH, KINI)
    assert meta_pixel_atur.keadaan() == awal and awal.revisi > 0
    assert (awal.pixel, awal.diperbarui, awal.oleh) == (PIXEL, KINI, OLEH)


@pytest.mark.parametrize("nilai", ["1');alert(1)//", "123456789", PIXEL + "\n", chr(0x661) * 15, "   "],
                         ids=["skrip", "pendek", "newline", "arab", "spasi"])
def test_nilai_buatan_tangan_dibaca_sebagai_mati_tanpa_nilai_di_log(caplog, nilai):
    tanam_mentah(nilai)
    with caplog.at_level(logging.WARNING):
        assert meta_pixel.id_pixel() is None
    assert caplog.records and nilai not in caplog.text


def test_sumber_selain_iklan_tidak_membuka_pengaturan_pixel(funnel, monkeypatch):
    pasang_pixel()
    dibaca = []
    monkeypatch.setattr(meta_pixel_atur, "pixel_berlaku", lambda: dibaca.append(1) or PIXEL)
    for jalur in ("/", "/?dari=ig", "/cek-kemampuan?dari=wa"):
        assert minta(funnel, jalur)[0] == 200
    assert dibaca == []


# --- ujung ke ujung -------------------------------------------------------------------------------------

def test_simpan_di_admin_lalu_halaman_depan_memuat_pageview_dan_matikan_kembali_identik(funnel, admin):
    awal = minta(funnel, "/?dari=iklan")
    assert "fbq(" not in awal[1]
    assert _kirim(funnel, admin, PIXEL)[0] == 303
    kode, isi, header = minta(funnel, "/?dari=iklan")
    assert kode == 200 and "fbq('init','%s');fbq('track','PageView');" % PIXEL in isi
    assert "https://connect.facebook.net" in header["Content-Security-Policy"]
    assert _kirim(funnel, admin, "")[0] == 303
    akhir = minta(funnel, "/?dari=iklan")
    assert akhir[:2] == awal[:2]
    assert akhir[2]["Content-Security-Policy"] == awal[2]["Content-Security-Policy"]


# --- mutation -------------------------------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_registration_ortu_http.py", "test_akun_ortu_http.py", TES)


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("meta_pixel_atur.py", [("if type(nilai) is str and POLA_ID.fullmatch(nilai):", "if type(nilai) is str:")],
     "test_nilai_buatan_tangan"),
    ("meta_pixel_atur.py", [("if not POLA_ID.fullmatch(bersih):", "if False:")], "test_format_salah"),
    ("meta_pixel_atur.py", [("if sekarang.revisi != revisi:", "if False:")], "test_revisi_usang"),
    ("admin_pixel_http.py", [("principal = h._principal_admin(penangan)", "principal = penangan._principal()")],
     "test_bukan_admin and (guru or murid or ortu or mode_anak)"),
], ids=["format_saat_baca", "format_saat_simpan", "cek_revisi", "palang_admin"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)

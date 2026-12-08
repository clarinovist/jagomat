"""Pratinjau langsung Cetakan soal baru (N1c): fragmen panel 3 soal, skrip berhash, dan connect-src khusus.

Data SINTETIS. DB cetakan diarahkan ke tmp_path. Fragmen wajib nol tulis dan memakai guard yang sama dengan
`RUTE_PRATINJAU` (CSRF, tinjauan bertanda tangan, sandi ulang). Tes sandi salah hanya memakai satu kegagalan
per tes karena pembatas reauth menghitung kegagalan.
"""
from __future__ import annotations

import base64
import hashlib
from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_security  # noqa: E402
import admin_kurikulum_cetakan_pages as ui  # noqa: E402
import cetakan_store as store  # noqa: E402
from admin_style import GAYA_ADMIN  # noqa: E402
from admin_transfer_kit import login_admin, minta_admin  # noqa: E402
from cetakan_admin_kit import (  # noqa: E402
    BAB_ADA, BAB_BELUM, TAK_ADA, buat_langsung, daftar_halaman, isi_sah, kirim, stempel, token,
)
from pesanan_transfer_http_kit import jam, keluarga, minta_mentah, server, tertutup  # noqa: E402,F401

BAB_SASARAN = "%d/%d" % BAB_BELUM
POLA_SOAL = re.compile(r'<div class="kur-soal"><p>')
SKRIP_HASH = "'sha256-%s'" % base64.b64encode(
    hashlib.sha256(ui.SKRIP_PRATINJAU_LANGSUNG.encode()).digest()).decode()
CSP_LAMA = ("default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; font-src 'self'; "
            "script-src 'none'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
TOMBOL_PRATINJAU = ('<button class="admin-tombol admin-tombol-sekunder" type="submit" '
                    'formaction="/admin/kurikulum/cetakan/baru/pratinjau">Pratinjau 3 soal</button>')
WADAH_KOSONG = '<div id="%s" data-url="%s" hidden></div>' % (ui.ID_WADAH_PRATINJAU, ui.RUTE_PRATINJAU_FRAGMEN)
WADAH_BERISI = '<div id="%s" data-url="%s">' % (ui.ID_WADAH_PRATINJAU, ui.RUTE_PRATINJAU_FRAGMEN)


@pytest.fixture(autouse=True)
def _db_cetakan_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(store.ENV_BERKAS_DB, str(tmp_path / "cetakan.db"))
    store.bersihkan_cache()
    yield
    store.bersihkan_cache()


@pytest.fixture()
def admin(tertutup):
    return login_admin(tertutup)


def _db() -> Path:
    return store._path_db(None)


def _csp(header) -> str:
    return header["Content-Security-Policy"]


def _form_baru(server, cookie):
    return minta_admin(server, "%s?kelas=%d&bab=%d" % (ui.RUTE_BARU, *BAB_BELUM), cookie)


def _fragmen(server, cookie, isi=None, **kw):
    return kirim(server, cookie, ui.AKSI_BUAT, BAB_SASARAN, 0, isi_sah() if isi is None else isi,
                 jalur=ui.RUTE_PRATINJAU_FRAGMEN, **kw)


def _pratinjau_penuh(server, cookie, isi=None, **kw):
    return kirim(server, cookie, ui.AKSI_BUAT, BAB_SASARAN, 0, isi_sah() if isi is None else isi,
                 jalur=ui.RUTE_PRATINJAU, **kw)


# --- halaman dan CSP ---------------------------------------------------------

def test_form_baru_memuat_skrip_berhash_dan_connect_self(tertutup, admin):
    # Arrange and Act
    kode, isi, header = _form_baru(tertutup, admin)

    # Assert
    assert kode == 200
    assert "connect-src 'self'" in _csp(header) and SKRIP_HASH in _csp(header)
    assert "<script>" + ui.SKRIP_PRATINJAU_LANGSUNG + "</script>" in isi
    assert WADAH_KOSONG in isi
    assert "kur-cetakan-dua kur-cetakan-satu" in isi
    assert TOMBOL_PRATINJAU in isi


def test_form_baru_400_memuat_skrip_berhash_dan_connect_self(tertutup, admin):
    # Arrange and Act: isian belum sah, halaman form dirender ulang
    kode, isi, header = kirim(tertutup, admin, ui.AKSI_BUAT, BAB_SASARAN, 0, isi_sah(var_1_max=""))

    # Assert
    assert kode == 400
    assert "connect-src 'self'" in _csp(header) and SKRIP_HASH in _csp(header)
    assert "<script>" + ui.SKRIP_PRATINJAU_LANGSUNG + "</script>" in isi


def test_pratinjau_penuh_memuat_wadah_berisi_panel_dan_skrip_berhash(tertutup, admin):
    # Arrange and Act
    kode, isi, header = _pratinjau_penuh(tertutup, admin)

    # Assert
    assert kode == 200
    assert ui.ATRIBUT_CONTOH in isi and len(POLA_SOAL.findall(isi)) == 3
    assert WADAH_BERISI in isi
    assert "connect-src 'self'" in _csp(header) and SKRIP_HASH in _csp(header)


def test_halaman_admin_lain_tidak_mendapat_connect_src(tertutup, admin):
    # Arrange
    item = buat_langsung(bab=BAB_ADA)
    jalur_halaman = ["/admin", ui.url_periksa(item.id)]

    # Act and Assert
    for jalur in jalur_halaman:
        kode, _, header = daftar_halaman(tertutup, admin, jalur)
        assert kode == 200, jalur
        assert "connect-src" not in _csp(header), jalur
        assert SKRIP_HASH not in _csp(header), jalur


def test_daftar_cetakan_memuat_pratinjau_langsung_dengan_connect_src(tertutup, admin):
    # Arrange: daftar bab kini satu layar dengan form baru dan pratinjau kanan (mockup)
    jalur = "%s?kelas=%d&bab=%d" % (ui.RUTE, *BAB_ADA)

    # Act
    kode, isi, header = daftar_halaman(tertutup, admin, jalur)

    # Assert
    assert kode == 200 and ui.ID_WADAH_PRATINJAU in isi
    assert "connect-src" in _csp(header) and SKRIP_HASH in _csp(header)


def test_halaman_periksa_400_tidak_mendapat_connect_src(tertutup, admin):
    # Arrange
    item = buat_langsung(bab=BAB_ADA)

    # Act: isian ubah tak sah = halaman periksa 400
    kode, _, header = kirim(tertutup, admin, ui.AKSI_UBAH, item.id, item.revisi, isi_sah(var_1_max=""))

    # Assert
    assert kode == 400
    assert "connect-src" not in _csp(header)


def test_header_privat_default_identik_dengan_csp_lama():
    # Arrange and Act
    csp = admin_security.header_privat()["Content-Security-Policy"]

    # Assert
    assert csp == CSP_LAMA


def test_header_privat_connect_self_hanya_menambah_connect_src():
    # Arrange and Act
    csp = admin_security.header_privat(connect_self=True)["Content-Security-Policy"]

    # Assert
    assert csp == CSP_LAMA.replace("script-src 'none'", "connect-src 'self'; script-src 'none'")


def test_skrip_pratinjau_kirim_urlencoded_tanpa_innerhtml():
    # Arrange
    skrip = ui.SKRIP_PRATINJAU_LANGSUNG

    # Act and Assert
    assert "new URLSearchParams(new FormData(form))" in skrip
    assert "innerHTML" not in skrip
    assert ui.ID_WADAH_PRATINJAU in skrip and ui.ATRIBUT_CONTOH in skrip


def test_kelas_satu_kolom_punya_aturan_css():
    # Arrange and Act and Assert
    assert ".kur-cetakan-satu {" in GAYA_ADMIN


# --- fragmen -----------------------------------------------------------------

def test_fragmen_isi_sah_200_berisi_tiga_contoh_dan_bagian_dari_halaman_penuh(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)

    # Act
    kode_fragmen, isi_fragmen, _ = _fragmen(tertutup, admin)
    kode_penuh, isi_penuh, _ = _pratinjau_penuh(tertutup, admin)

    # Assert
    assert kode_fragmen == 200 and kode_penuh == 200
    assert ui.ATRIBUT_CONTOH in isi_fragmen
    assert "<html" not in isi_fragmen.lower()
    assert len(POLA_SOAL.findall(isi_fragmen)) == 3
    assert isi_fragmen in isi_penuh


def test_fragmen_tanpa_tulis_store_dan_tanpa_berkas_db(tertutup, admin, monkeypatch):
    # Arrange: jebakan; fragmen yang menulis gagal di sini
    def _jebakan(*_args, **_kwargs):
        raise AssertionError("pratinjau langsung tidak boleh menulis cetakan")

    monkeypatch.setattr(store, "buat_draf", _jebakan)
    monkeypatch.setattr(store, "ubah_draf", _jebakan)
    assert not _db().exists()

    # Act
    kode, _, _ = _fragmen(tertutup, admin)

    # Assert
    assert kode == 200
    assert not _db().exists()


def test_fragmen_tidak_mengubah_baris_dan_audit_cetakan(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)
    sebelum = stempel(_db())

    # Act
    kode, _, _ = _fragmen(tertutup, admin)

    # Assert
    assert kode == 200
    assert stempel(_db()) == sebelum


def test_fragmen_isian_tak_lengkap_400_dengan_panel_galat_tanpa_tulis(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)
    sebelum = stempel(_db())

    # Act
    kode, isi, _ = _fragmen(tertutup, admin, isi_sah(var_1_max=""))

    # Assert
    assert kode == 400
    assert ui.ATRIBUT_CONTOH in isi and "Variabel baris 1 belum lengkap" in isi
    assert POLA_SOAL.search(isi) is None
    assert stempel(_db()) == sebelum


def test_fragmen_tanpa_csrf_dan_tinjauan_ditolak_403_seperti_rute_lama(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)
    sebelum = stempel(_db())

    # Act
    kode_fragmen = kirim(tertutup, admin, ui.AKSI_BUAT, BAB_SASARAN, 0, isi_sah(),
                         jalur=ui.RUTE_PRATINJAU_FRAGMEN, hapus=("csrf", "tinjauan"))[0]
    kode_lama = kirim(tertutup, admin, ui.AKSI_BUAT, BAB_SASARAN, 0, isi_sah(),
                      jalur=ui.RUTE_PRATINJAU, hapus=("csrf", "tinjauan"))[0]

    # Assert
    assert kode_fragmen == 403 and kode_lama == 403
    assert stempel(_db()) == sebelum


def test_fragmen_tinjauan_rusak_atau_aksi_lain_ditolak_403(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)

    # Act
    kode_rusak = _fragmen(tertutup, admin, ganti={"tinjauan": "bukan-tinjauan"})[0]
    kode_aksi = _fragmen(tertutup, admin, token_aksi=ui.AKSI_UBAH)[0]

    # Assert
    assert kode_rusak == 403 and kode_aksi == 403


def test_fragmen_sandi_salah_ditolak_403_tanpa_tulis(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)
    sebelum = stempel(_db())

    # Act
    kode, _, _ = _fragmen(tertutup, admin, ganti={"reauth": "sandi-salah-uji"})

    # Assert
    assert kode == 403
    assert stempel(_db()) == sebelum


def test_fragmen_anonim_404_identik_rute_tak_dikenal(tertutup):
    # Arrange and Act
    tak_dikenal = minta_mentah(tertutup, TAK_ADA, None, {})[0:2]
    anonim = minta_mentah(tertutup, ui.RUTE_PRATINJAU_FRAGMEN, None, {})[0:2]

    # Assert
    assert anonim == tak_dikenal and anonim[0] == 404


def test_tinjauan_fragmen_berulang_tetap_dipakai_simpan(tertutup, admin):
    # Arrange: form terbuka, isian diubah beberapa kali memakai tinjauan yang sama
    tinjauan = token(admin, ui.AKSI_BUAT, BAB_SASARAN, 0)
    headers = {"Cookie": "osn_sesi=" + admin}
    isian = [isi_sah(), isi_sah(var_1_max="20"), isi_sah(var_1_max="30")]

    # Act
    kode_fragmen = [minta_mentah(tertutup, ui.RUTE_PRATINJAU_FRAGMEN, None, {**tinjauan, **i}, headers)[0]
                    for i in isian]
    kode_simpan = minta_mentah(tertutup, ui.RUTE_BARU, None, {**tinjauan, **isi_sah()}, headers)[0]

    # Assert
    assert kode_fragmen == [200, 200, 200]
    assert kode_simpan == 303
    assert len(store.daftar(kelas=BAB_BELUM[0], bab=BAB_BELUM[1])) == 1

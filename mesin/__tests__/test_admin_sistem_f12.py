"""F12 — Riset, Sakelar satu halaman, Aturan les, Riwayat filter Jenis, dan Laporan kosong.

Data SINTETIS. DB sakelar dan DB admin diarahkan ke tmp_path oleh fixture bersama; tidak ada DB nyata.
"""
from __future__ import annotations

import html
import re
import sys
from urllib.parse import quote_plus
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pages  # noqa: E402
import feature_switch as fs  # noqa: E402
import pengaturan_les as pl  # noqa: E402
import pengaturan_les_admin_http as pl_http  # noqa: E402
from admin_riwayat_pages import JENIS_GABUNGAN  # noqa: E402
from admin_transfer_kit import TAK_ADA, login_admin, minta_admin  # noqa: E402
from cek_http_kit import AKUN_ADMIN  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402,F401
    jam, keluarga, minta_mentah, server, tertutup, transfer,
)

SAKELAR = "/admin/sakelar"
RUTE_LES = "/admin/kelas/pengaturan-les"
LAPORAN = "/admin/laporan"
POLA_NAV = re.compile(r'<nav class="admin-nav admin-menu"[^>]*>(.*?)</nav>', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)"')
AKUN_NON_ADMIN = (None, ("guru", SANDI_GURU), ("feby", SANDI_MURID))


def test_tautan_aturan_honor_hanya_bila_modul_honor_hidup():
    hidup = pl_http._kartu_tautan({"honor_guru_aktif": True})
    # GET /admin/honor (POST-only /admin/honor/aturan tidak boleh jadi tautan; perbaikan T3a).
    assert 'href="/admin/honor"' in hidup and 'href="/admin/sakelar"' in hidup
    assert 'href="/admin/honor/aturan"' not in hidup
    mati = pl_http._kartu_tautan({"honor_guru_aktif": False})
    assert 'href="/admin/honor"' not in mati and 'href="/admin/sakelar"' in mati
    assert pl_http.COPY_HONOR_MATI in mati


@pytest.fixture(autouse=True)
def _db_sakelar_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))
    for nama in fs.NAMA_SAKELAR:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


@pytest.fixture()
def admin(transfer):
    return login_admin(transfer)


def _utama(isi: str) -> str:
    return isi.split('<main id="konten-admin"', 1)[1].split("</main>", 1)[0]


def _menu(isi: str) -> str:
    return POLA_NAV.search(isi).group(1)


def _semua_hidden(form: str):
    return {nama: html.unescape(nilai) for nama, nilai in POLA_HIDDEN.findall(form)}


# --- Sakelar satu halaman ----------------------------------------------------------------

def test_semua_sakelar_tampil_sekali_di_tabel_per_area(transfer, admin):
    """S2: satu kartu per area (7 area) menggantikan satu tabel panjang."""
    kode, isi, _t = minta_admin(transfer, SAKELAR, admin)
    assert kode == 200
    utama = _utama(isi)
    tabel = utama.split('id="sakelar"', 1)[1]
    import admin_sakelar_pages as _sak
    assert tabel.count('class="admin-kartu admin-sakelar-area"') == len(_sak.AREA)
    assert "<table" not in tabel.split('id="pembayaran"', 1)[0]
    # Sakelar fitur Pengaturan layanan + sakelar Pengaturan les, masing-masing tepat sekali.
    for nama in fs.NAMA_SAKELAR:
        assert utama.count('id="s-%s"' % nama.lower()) == 1, nama
    for kunci in (k for k, d in pl.DEFINISI.items() if d[0] == pl.BOOL):
        assert utama.count('id="s-les-%s"' % kunci) == 1, kunci
    # Judul area muncul sekali, berurutan.
    for _id, judul, _anggota in __import__("admin_sakelar_pages").AREA:
        assert tabel.count(">%s</h2>" % html.escape(judul)) == 1, judul
    assert 'aria-label="Sakelar %s"' % html.escape(_sak.AREA[0][1]) in utama
    # Kesiapan layanan tampil di atas daftar sakelar per area.
    assert utama.index('id="kesiapan"') < utama.index('id="sakelar"')
    assert "Kesiapan layanan" in utama and "Cadangan" in utama


def test_satu_form_sakelar_memuat_semua_centang_dan_satu_sandi(transfer, admin):
    """KP-36: satu form #form-sakelar untuk fitur dan Pengaturan les, satu sandi, satu tombol simpan."""
    utama = _utama(minta_admin(transfer, SAKELAR, admin)[1])
    formulir = re.findall(r'<form id="form-sakelar"[^>]*action="([^"]+)"[^>]*>(.*?)</form>', utama, re.S)
    assert [aksi for aksi, _isi in formulir] == [SAKELAR]
    tubuh = formulir[0][1]
    assert tubuh.count('name="reauth"') == 1 and tubuh.count("Simpan perubahan sakelar") == 1
    centang = set(re.findall(r'<input type="checkbox" name="(\w+)"', tubuh))
    les_bool = {kunci for kunci, data in pl.DEFINISI.items() if data[0] == pl.BOOL}
    assert les_bool <= centang
    assert set(fs.NAMA_SAKELAR) - centang <= {"PESANAN_TRANSFER_AKTIF"}  # hanya prasyarat yang boleh tak tercentang


def test_tombol_sakelar_netral_bukan_merah(transfer, admin):
    utama = _utama(minta_admin(transfer, SAKELAR, admin)[1])
    assert "admin-bahaya" not in utama
    assert "admin-tombol admin-bahaya" not in utama
    assert "Simpan perubahan sakelar" in utama


def test_basic_auth_baca_saja_tanpa_form_sakelar(transfer):
    kode, isi, _t = minta_mentah(transfer, SAKELAR, AKUN_ADMIN)
    utama = _utama(isi)
    assert kode == 200 and "Tampilan baca-saja" in utama
    for terlarang in ("<form", "<button", 'name="reauth"', 'name="tinjauan"'):
        assert terlarang not in utama, terlarang


# --- Aturan les: angka/teks saja ---------------------------------------------------------

def test_aturan_les_hanya_angka_teks_tanpa_sakelar_dan_tanpa_harga(transfer, admin):
    kode, isi, _t = minta_admin(transfer, RUTE_LES, admin)
    assert kode == 200 and '<h1 id="judul-admin">Aturan les</h1>' in isi
    utama = _utama(isi)
    bool_les = [k for k, d in pl.DEFINISI.items() if d[0] == pl.BOOL]
    harga = list(pl.KUNCI_HARGA_HARIAN.values())
    for kunci in bool_les + harga:
        assert '<input type="hidden" name="%s" value="' % kunci in utama, kunci
        assert 'type="number" name="%s"' % kunci not in utama, kunci
        assert '<select name="%s">' % kunci not in utama, kunci
        assert 'name="%s" min=' % kunci not in utama, kunci
    assert "<select" not in utama  # sakelar tidak punya kendali di halaman ini
    for kunci in ("bintang_tiga_persen", "bintang_dua_persen", "menit_buka_kelas", "izin_hari_minimal",
                  "jendela_wa_hari"):
        assert 'type="number" name="%s"' % kunci in utama, kunci
    for kunci in ("nama_lencana_rajin", "nama_lencana_tepat"):
        assert 'type="text" name="%s"' % kunci in utama, kunci
    assert 'href="/admin/sakelar"' in utama and 'href="/admin/harga"' in utama
    # F13: tautan honor hanya tampil bila modul honor hidup; saat mati halamannya 404 (tautan mati dihilangkan).
    assert 'href="/admin/honor"' not in utama and 'href="/admin/honor/aturan"' not in utama
    assert pl.semua()["honor_guru_aktif"] is False


# --- Riwayat: filter Jenis --------------------------------------------------------------

def test_riwayat_punya_filter_chip_jenis_dan_filter_tanggal(transfer, admin):
    # P9-5: riwayat satu daftar gabungan; chip aksi lama (tab `sumber=panel`) diganti chip Jenis catatan,
    # dan URL tab lama dialihkan 303 ke Jenis yang setara (filter aksi tidak punya padanan lagi).
    kode, isi, _t = minta_admin(transfer, "/admin?section=riwayat", admin)
    assert kode == 200
    utama = _utama(isi)
    assert 'aria-label="Jenis catatan"' in utama
    assert utama.count('class="admin-chip admin-chip-jenis"') == len(JENIS_GABUNGAN)
    for jenis in JENIS_GABUNGAN:
        assert "jenis=%s" % quote_plus(jenis) in utama or jenis == "Semua", jenis
    for nama in ("oleh", "mulai", "selesai"):
        assert 'name="%s"' % nama in utama
    kode, isi, _t = minta_admin(transfer, "/admin?section=riwayat&sumber=gabungan&jenis=Akun", admin)
    assert kode == 200 and 'aria-current="true"' in _utama(isi)
    kode, _isi, kepala = minta_admin(transfer, "/admin?section=riwayat&sumber=panel", admin)
    assert kode == 303 and "jenis=Akun" in next(v for k, v in kepala.items() if k.lower() == "location")
    # Tanggal manusiawi: WIB, bukan angka epoch.
    assert "WIB" in isi


# --- Laporan kosong ---------------------------------------------------------------------

def test_laporan_200_dua_kartu_dan_punya_butir_menu(transfer, admin):
    kode, isi, _t = minta_admin(transfer, LAPORAN, admin)
    assert kode == 200
    utama = _utama(isi)
    assert "Laporan" in isi and "Pemasukan per bulan" in utama and "Honor guru per bulan" in utama
    assert "Belum ada laporan" not in utama
    assert "admin-kosong-langkah" in utama
    menu = _menu(isi)
    assert '<a href="/admin/laporan" aria-current="page">' in menu
    assert "laporan" in dict(admin_pages.GRUP_SECTION)[admin_pages.GRUP_LAINNYA]
    assert "laporan" in admin_pages.SECTION_LOKAL
    assert ("laporan", "Laporan", LAPORAN) in admin_pages.SECTION
    # Query asing ditolak sama seperti rute admin lain.
    assert minta_admin(transfer, LAPORAN + "?x=1", admin)[0] == 404
    # Bookmark ?section=laporan dialihkan ke rute kanonis.
    kode, _isi, tajuk = minta_admin(transfer, "/admin?section=laporan", admin)
    assert kode == 303 and tajuk["Location"] == LAPORAN


# --- Riset: tab GET, form di balik details, zona bahaya tetap ---------------------------

def _token_buat(isi: str):
    body = re.search(r'<form method="post" action="/admin/riset/buat">(.*?)</form>', isi, re.S).group(1)
    return _semua_hidden(body)


def test_riset_tab_get_dan_form_mulai_di_balik_details(transfer, admin):
    kode, isi, _t = minta_admin(transfer, "/admin/riset", admin)
    assert kode == 200
    utama = _utama(isi)
    assert 'aria-label="Tampilan riset konsumen"' in utama
    assert re.search(r'<a class="admin-tab" href="/admin/riset" aria-current="page">Wawancara</a>', utama)
    assert re.search(r'<a class="admin-tab" href="/admin/riset/matriks">Matriks</a>', utama)
    assert '<details class="admin-kartu riset-mulai" id="mulai-wawancara"><summary>+ Mulai wawancara</summary>' in utama
    assert 'action="/admin/riset/buat"' in utama
    kode, isi, _t = minta_admin(transfer, "/admin/riset/matriks", admin)
    assert kode == 200
    utama = _utama(isi)
    assert re.search(r'<a class="admin-tab" href="/admin/riset/matriks" aria-current="page">Matriks</a>', utama)


def test_detail_wawancara_status_per_topik_dan_zona_bahaya_tetap(transfer, admin):
    isi = minta_admin(transfer, "/admin/riset", admin)[1]
    data = {**_token_buat(isi), "kode_responden": "R09", "sumber": "internal",
            "diwawancarai": "2026-12-01T09:00", "consent_wawancara": "1"}
    kode, _isi, tajuk = minta_admin(transfer, "/admin/riset/buat", admin, data)
    assert kode == 303
    detail = re.match(r"^/admin/riset/isi\?id=([^&]+)&q=Q1$", tajuk["Location"]).group(1)
    kode, isi, _t = minta_admin(transfer, "/admin/riset/wawancara?id=" + detail, admin)
    assert kode == 200
    utama = _utama(isi)
    assert "Topik wawancara" in utama and "Belum diberi status" in utama
    assert utama.count('class="riset-nomor"') == 9  # status per topik bila datanya ada
    tag = re.search(r'<form[^>]*class="admin-zona-bahaya"[^>]*>', utama).group(0)
    assert 'action="/admin/riset/tarik"' in tag and "data-konfirmasi=" in tag
    zona = utama.split(tag, 1)[1].split("</form>", 1)[0]
    assert 'name="reauth"' in zona and "Tarik consent dan hapus jawaban" in zona


# --- Palang: rute baru 404 identik untuk non-admin --------------------------------------

RUTE_BARU = (LAPORAN, SAKELAR, RUTE_LES, "/admin/riset", "/admin/riset/matriks")


@pytest.mark.parametrize("jalur", RUTE_BARU)
@pytest.mark.parametrize("akun", AKUN_NON_ADMIN, ids=["anonim", "guru", "murid"])
def test_rute_baru_404_identik_untuk_non_admin(transfer, jalur, akun):
    acuan = minta_mentah(transfer, TAK_ADA, akun)
    kode, isi, tajuk = minta_mentah(transfer, jalur, akun)
    assert (kode, isi) == (acuan[0], acuan[1]) and kode == 404
    assert "Location" not in tajuk

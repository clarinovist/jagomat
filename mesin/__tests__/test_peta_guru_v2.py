"""Editor Peta Kemampuan di shell Panel Guru v2 (P6 6d, KP-13): tampilan, jejak, penghitung, CSP, dan batas akses.

Memakai fixture `lunas` dari `test_peta_laporan_guru_http` (order lunas sintetis). Hanya tampilan yang berubah: aturan
(kepemilikan 404 identik, konfirmasi server, admin baca-saja) tetap diuji di berkas HTTP lama; di sini dibuktikan bahwa jalur
v2 tidak melonggarkannya.
"""
from __future__ import annotations

import re

import pytest

import assistant_browser
import guru_murid_http
import guru_panel_http
import guru_panel_v2_browser as hitung
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, minta_mentah  # noqa: F401
from test_peta_laporan_guru_http import (  # noqa: F401
    CATATAN, _get, _post, _siapkan_draf, _teks, _terbitkan, _url, jam, lunas, server, tanpa_terbit_otomatis,
)
from pesanan_http_kit import bayar, keluarga, ledger, tertutup  # noqa: F401
from pesanan_transfer_http_kit import transfer  # noqa: F401
from purna_http_kit import bayar_purna, jadikan_ditahan, transfer_purna  # noqa: F401

SHELL_V2 = 'aria-label="Menu Panel Guru"'
TOPBAR_V1 = 'class="menu-keluar-st"'


def _sakelar(monkeypatch, v2: bool) -> None:
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_panel_http, "v2_aktif", lambda: v2)


@pytest.fixture()
def v2_hidup(monkeypatch):
    _sakelar(monkeypatch, True)


@pytest.fixture()
def v2_mati(monkeypatch):
    _sakelar(monkeypatch, False)


# --- keadaan belum dibuat, draf, terbit ------------------------------------------------------------

def test_belum_dibuat_shell_v2_jejak_murid_chip_status_bar_dan_tombol_buat(lunas, v2_hidup):
    server, _admin, _oid = lunas
    kode, isi, _h = _get(server)
    teks = _teks(isi)
    assert kode == 200 and SHELL_V2 in isi and TOPBAR_V1 not in isi
    assert 'class="v2-kembali-l" href="/guru/anak/%d"' % server.anak_a in isi and "← Murid" in teks
    assert "Peta Kemampuan · " in teks and "Belum dibuat" in teks
    assert "Peta sudah dibayar orang tua. Satu laporan per anak." in teks
    assert "Buat draf laporan" in teks and f'action="{_url(server, "/buat")}"' in isi
    assert isi.count('class="v2-bar-m"') == 3 and "Skor 67 dari 100" in teks
    assert "Draf membekukan ringkasan cek ini" in teks and "<textarea" not in isi


def test_draf_textarea_penghitung_awal_dari_server_dan_form_terbit_hapus(lunas, v2_hidup):
    server, _admin, _oid = lunas
    _siapkan_draf(server)
    kode, isi, header = _get(server)
    teks = _teks(isi)
    assert kode == 200 and SHELL_V2 in isi and ">Draf<" in isi
    assert re.search(r'<textarea id="catatan" name="catatan" maxlength="2000" data-hitung-karakter="pk-hit">', isi)
    assert '<span id="pk-hit">%d</span>/2000 karakter' % len(CATATAN) in isi
    assert "Teks biasa, tanpa nomor telepon, tautan, atau email" in teks
    assert f'action="{_url(server, "/catatan")}"' in isi and f'action="{_url(server, "/terbitkan")}"' in isi
    assert f'action="{_url(server, "/hapus")}"' in isi and isi.count('name="konfirmasi" value="1" required') == 2
    assert hitung.HASH_HITUNG_KARAKTER in header["Content-Security-Policy"]
    assert hitung.SKRIP_HITUNG_KARAKTER in isi


def test_terbit_baca_saja_tautan_laporan_orang_tua_ke_pratinjau_tanpa_form(lunas, v2_hidup):
    server, _admin, _oid = lunas
    _siapkan_draf(server)
    assert _terbitkan(server)[0] == 303
    kode, isi, _h = _get(server)
    teks = _teks(isi)
    assert kode == 200 and "Diterbitkan" in teks and "Buka laporan seperti dilihat orang tua" in teks
    assert 'href="#pratinjau-ortu"' in isi and 'id="pratinjau-ortu"' in isi and "Ditinjau Guru Jagomat" in teks
    assert "/anak/%d/peta/" % server.anak_a not in isi and "<textarea" not in isi


def test_galat_form_dirender_di_shell_v2_dengan_kode_asli_dan_tanpa_efek(lunas, v2_hidup):
    server, _admin, _oid = lunas
    _siapkan_draf(server)
    kode, isi, _h = _post(server, "terbitkan", {"konfirmasi": "0"})
    assert kode == 400 and SHELL_V2 in isi and "Centang kotak konfirmasi dulu" in _teks(isi)
    kode_catatan, isi_catatan, _h2 = _post(server, "catatan", {"catatan": "Hubungi 0812 3456 7890"})
    assert kode_catatan == 400 and SHELL_V2 in isi_catatan and "0812 3456 7890" in isi_catatan  # dipantulkan escaped
    assert '<span id="pk-hit">%d</span>' % len("Hubungi 0812 3456 7890") in isi_catatan


def test_catatan_dan_nama_di_escape_di_halaman_v2(lunas, v2_hidup):
    server, _admin, _oid = lunas
    _siapkan_draf(server, catatan="")
    _post(server, "catatan", {"catatan": "<script>alert(1)</script> tulis"})
    kode, isi, _h = _get(server)
    assert kode == 200 and "<script>alert(1)" not in isi and "&lt;script&gt;alert(1)" in isi


# --- batas akses tidak longgar di jalur v2 ---------------------------------------------------------

def test_bukan_pemilik_404_identik_dan_tanpa_halaman_v2(lunas, v2_hidup):
    server, _admin, _oid = lunas
    acuan = minta_mentah(server, "/anak/99999/peta", AKUN_B)
    assert acuan[0] == 404
    assert _get(server, AKUN_B)[:2] == acuan[:2] and SHELL_V2 not in acuan[1]
    for aksi in ("buat", "catatan", "terbitkan", "hapus"):
        assert _post(server, aksi, {"catatan": "x", "konfirmasi": "1"}, AKUN_B)[:2] == acuan[:2], aksi


def test_admin_tetap_halaman_lama_baca_saja_tanpa_shell_v2(lunas, v2_hidup):
    server, _admin, _oid = lunas
    _siapkan_draf(server)
    kode, isi, _h = _get(server, AKUN_ADMIN)
    assert kode == 200 and SHELL_V2 not in isi and "<textarea" not in isi
    assert "Admin hanya dapat melihat" in _teks(isi)


def test_v2_mati_halaman_lama_tidak_berubah(lunas, v2_mati):
    server, _admin, _oid = lunas
    _siapkan_draf(server)
    kode, isi, _h = _get(server)
    assert kode == 200 and SHELL_V2 not in isi and "v2-" not in isi.split("<main", 1)[1]
    assert "Perkembangan" in _teks(isi) and 'data-hitung-karakter' not in isi and 'maxlength="2000"' in isi


def test_order_ditahan_halaman_info_di_shell_v2_tanpa_form(lunas, v2_hidup, jam):
    server, _admin, oid = lunas
    jadikan_ditahan(server, oid, jam)
    kode, isi, _h = _get(server)
    assert kode == 200 and SHELL_V2 in isi and "sedang diperiksa" in _teks(isi)
    assert "/anak/%d/peta/" % server.anak_a not in isi
    assert _post(server, "buat")[0] == 409


# --- penghitung karakter (JS bebas, CSP berhash) --------------------------------------------------

def test_deteksi_hanya_textarea_bertanda_bukan_teks_biasa():
    assert hitung.memiliki_hitung_karakter(b'<textarea id="c" data-hitung-karakter="pk-hit" maxlength="2000"></textarea>')
    assert not hitung.memiliki_hitung_karakter(b'<p>tulis data-hitung-karakter="x" di teks</p>')
    assert not hitung.memiliki_hitung_karakter(b'<textarea name="a"></textarea><p data-hitung-karakter="x">')


def test_respons_menyisipkan_skrip_dan_hash_hanya_bila_ada_penanda():
    ada, izin = assistant_browser.lengkapi_respons(
        b'<html><body><textarea data-hitung-karakter="pk-hit"></textarea></body></html>')
    assert hitung.SKRIP_HITUNG_KARAKTER.encode() in ada and "'sha256-%s'" % hitung.HASH_HITUNG_KARAKTER in izin
    assert ada.count(hitung.SKRIP_HITUNG_KARAKTER.encode()) == 1
    tanpa, izin_tanpa = assistant_browser.lengkapi_respons(b"<html><body><p>data-hitung-karakter</p></body></html>")
    assert hitung.SKRIP_HITUNG_KARAKTER.encode() not in tanpa and izin_tanpa == ""


# --- 6d bagian 2: item "Terbitkan Peta Kemampuan" dan tautan dari tab profil ---------------------------------

def _murid_saya_palsu(monkeypatch, *siswa_ids):
    import guru_murid_baca
    import guru_panel_baca
    monkeypatch.setattr(guru_panel_baca, "_baca_jadwal", lambda fungsi, bawaan: fungsi(None))  # tanpa store jadwal
    monkeypatch.setattr(guru_murid_baca, "murid_saya",
                        lambda kon, guru_id, kini: [{"siswa_id": i, "order_id": "o%d" % i} for i in siswa_ids])


def test_peta_perlu_terbit_hanya_draf_milik_murid_guru_dan_hilang_setelah_terbit(lunas, monkeypatch):
    import guru_panel_baca as baca
    server, _admin, _oid = lunas
    _murid_saya_palsu(monkeypatch, server.anak_a)
    assert baca.peta_perlu_terbit("guru-x", "2026-12-02T10:00:00") == []          # belum ada draf
    _siapkan_draf(server)
    hasil = baca.peta_perlu_terbit("guru-x", "2026-12-02T10:00:00")
    assert [d["siswa_id"] for d in hasil] == [server.anak_a] and set(hasil[0]) == {"siswa_id", "nama"}
    _murid_saya_palsu(monkeypatch, 987654)                                         # draf anak lain tidak ikut
    assert baca.peta_perlu_terbit("guru-x", "2026-12-02T10:00:00") == []
    _murid_saya_palsu(monkeypatch, server.anak_a)
    assert _terbitkan(server)[0] == 303
    assert baca.peta_perlu_terbit("guru-x", "2026-12-02T10:00:00") == []          # terbit = tidak lagi perlu


def _perlu_palsu(monkeypatch, v2: bool):
    import guru_panel_baca as baca
    import guru_usul_pindah
    monkeypatch.setattr(baca, "catatan_akhir", lambda g, k: [])
    monkeypatch.setattr(guru_usul_pindah, "kandidat_beranda", lambda g, k: [])
    monkeypatch.setattr(baca, "peta_perlu_terbit", lambda g, k: [{"siswa_id": 7, "nama": "Anak Sintetis"}])
    return guru_panel_http._perlu("guru-x", "2026-12-02T10:00:00", {}, [], [], {}, v2=v2)


def test_item_terbitkan_peta_hanya_di_beranda_v2_dengan_tautan_editor(monkeypatch):
    perlu = _perlu_palsu(monkeypatch, True)
    assert perlu == [{"judul": "Terbitkan Peta Kemampuan Anak Sintetis", "meta": "Draf sudah dibuat, belum diterbitkan",
                      "href": "/anak/7/peta", "aksi": "Terbitkan"}]
    assert _perlu_palsu(monkeypatch, False) == []


def test_tab_ringkasan_v2_menaut_ke_editor_hanya_bila_ada_peta():
    import guru_v2_pages
    dasar = {"siswa_id": 7, "order_id": "o7", "penguasaan_topik": [], "harian": None, "kunci_tingkat": None}
    ada = guru_v2_pages._tab_ringkasan_v2({**dasar, "peta": {"pola": [], "kuat": [], "urutan": []}}, False, "", "")
    assert 'href="/anak/7/peta">Kelola Peta Kemampuan</a>' in ada
    tanpa = guru_v2_pages._tab_ringkasan_v2({**dasar, "peta": None}, False, "", "")
    assert "/anak/7/peta" not in tanpa

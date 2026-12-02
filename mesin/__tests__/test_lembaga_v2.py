"""Lembaga les di shell Panel Guru v2 (P6 6b): tampilan, menu "Lembaga", penghitung centang, dan batas akses tetap.

Memakai fixture `server` dari `test_lembaga_http` (data sintetis). Penegakan pindah (maksimal, kepemilikan, sesi berjalan)
diuji di berkas lama; di sini dibuktikan jalur v2 tidak melonggarkannya dan v2 mati = halaman lama.
"""
from __future__ import annotations

import re

import pytest

import assistant_browser
import guru_murid_http
import guru_panel_http
import lembaga_browser as hitung
from test_lembaga_http import (  # noqa: F401
    GURU_A, GURU_B, LUAR, PEMILIK, TIDAK_ADA, _pindah, _sebagai, _snapshot, server,
)

SHELL_V2 = 'aria-label="Menu Panel Guru"'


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


def _teks(isi: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)\b.*?</\1>", " ", isi, flags=re.S)))


def test_pemilik_melihat_lembaga_di_shell_v2_dengan_menu_aktif_dan_jejak_beranda(server, v2_hidup):
    kode, isi, header = server.minta("/lembaga", auth=_sebagai(PEMILIK))
    teks = _teks(isi)
    assert kode == 200 and SHELL_V2 in isi and header["Cache-Control"] == "no-store"
    assert re.search(r'<a href="/lembaga" aria-current="page">.*?<span class="v2-lbl-d">Lembaga</span>', isi, re.S)
    assert 'class="v2-kembali-l" href="/guru"' in isi and "← Beranda" in teks
    assert "Les Sintetis Cerdas" in teks and "3 guru, 3 anak" in teks
    for nama in ("Anak Alfa", "Anak Beta", "Anak Omega"):
        assert nama in teks
    assert "Anak Luar" not in teks and LUAR not in teks
    assert "pemilik les" in teks and "Belum ada anak yang menunggu konfirmasi." in teks


def test_pindah_banyak_penghitung_centang_form_terkait_dan_csp_berhash(server, v2_hidup):
    kode, isi, header = server.minta("/lembaga", auth=_sebagai(PEMILIK))
    assert kode == 200
    assert 'data-hitung-centang="form-pindah-banyak-0"' in isi and 'form="form-pindah-banyak-0"' in isi
    assert "Pindahkan yang dicentang</button>" in isi  # tanpa JS: label dasar, angka diisi skrip
    assert hitung.HASH_HITUNG_CENTANG in header["Content-Security-Policy"]
    assert hitung.SKRIP_HITUNG_CENTANG in isi


def test_pindah_banyak_tetap_ditegakkan_server_dan_banner_di_shell_v2(server, v2_hidup):
    # Guru anggota bukan pemilik les: ditolak server (404) tanpa efek, walau halaman v2 hidup.
    sebelum = _snapshot(server)
    kode_lain, _i, _h = _pindah(server, GURU_A, server.anak["b"], GURU_B)
    assert kode_lain == 404 and _snapshot(server) == sebelum
    kode, _i2, tajuk = _pindah(server, PEMILIK, server.anak["o"], GURU_A)
    assert kode == 303 and _snapshot(server) != sebelum
    kode3, isi3, _h3 = server.minta(tajuk["Location"], auth=_sebagai(PEMILIK))
    assert kode3 == 200 and SHELL_V2 in isi3 and 'role="status"' in isi3 and "Anak sudah dipindahkan" in _teks(isi3)


def test_bukan_pemilik_dan_admin_404_identik_di_v2(server, v2_hidup):
    acuan = server.minta(TIDAK_ADA, auth=_sebagai(GURU_A))
    for nama in (GURU_A, GURU_B, LUAR, "pengelola-l"):
        hasil = server.minta("/lembaga", auth=_sebagai(nama))
        assert hasil[0] == 404 and hasil[1] == acuan[1], nama
        assert SHELL_V2 not in hasil[1]


def test_v2_mati_halaman_lama_tanpa_penghitung(server, v2_mati):
    kode, isi, _h = server.minta("/lembaga", auth=_sebagai(PEMILIK))
    assert kode == 200 and SHELL_V2 not in isi and "data-hitung-centang" not in isi
    assert "Kembali ke ruang guru" in isi


def test_menu_beranda_v2_pemilik_berlabel_lembaga_dan_murid_bukan_nama_lama(server, v2_hidup):
    kode, isi, _h = server.minta("/guru", auth=_sebagai(PEMILIK))
    assert kode == 200 and re.search(r'href="/lembaga"[^>]*>.*?<span class="v2-lbl-d">Lembaga</span>', isi, re.S)
    assert "Lembaga les</span>" not in isi and "Murid Private</span>" not in isi
    lain = server.minta("/guru", auth=_sebagai(GURU_A))
    assert lain[0] == 200 and 'href="/lembaga"' not in lain[1]


def test_nama_guru_di_sidebar_menaut_ke_akun(server, v2_hidup):
    _kode, isi, _h = server.minta("/guru", auth=_sebagai(PEMILIK))
    assert re.search(r'<a class="v2-profil-g" href="/akun" aria-label="Akun [^"]+">', isi)
    assert "Akun dan nomor WhatsApp" in isi


def test_deteksi_tombol_bertanda_bukan_teks_biasa_dan_skrip_aman():
    assert hitung.memiliki_hitung_centang(b'<button class="x" type="submit" data-hitung-centang="form-a-1">P</button>')
    assert not hitung.memiliki_hitung_centang(b'<p>data-hitung-centang="x"</p>')
    assert not hitung.memiliki_hitung_centang(b'<a data-hitung-centang="x">tautan</a>')
    ada, izin = assistant_browser.lengkapi_respons(
        b'<html><body><button data-hitung-centang="f-1">P</button></body></html>')
    assert hitung.SKRIP_HITUNG_CENTANG.encode() in ada and "'sha256-%s'" % hitung.HASH_HITUNG_CENTANG in izin
    assert "innerHTML" not in hitung.SKRIP_HITUNG_CENTANG

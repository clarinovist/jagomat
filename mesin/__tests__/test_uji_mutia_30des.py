"""Regresi temuan daftar uji Mutia 30 Des 2026: WhatsApp admin terbuka dengan pesan siap kirim, dan arti total waktu di
laporan Peta. Data sintetis."""
from __future__ import annotations

import html
import re
import urllib.parse
from types import SimpleNamespace

import pytest

import akun_ortu_kelola_pages
import akun_ortu_pages
import jadwal_private_otomatis_http as jpo
import kelas_pages
import kode_murid
import peta_v3_halaman2 as hal2
from test_orang_tua_gaya_mockup import _tagihan

URL_WA = "https://wa.me/620000000000"
KODE = "JM-K7P-4QX"


def _pesan(href: str) -> str:
    assert href.startswith(URL_WA + "?text=")
    return urllib.parse.parse_qs(urllib.parse.urlparse(href).query)["text"][0]


def _pesan_tautan(isi: str) -> str:
    return _pesan(html.unescape(re.search(r'href="(https://wa\.me/[^"]+)"', isi).group(1)))


@pytest.fixture
def dukungan(monkeypatch):
    monkeypatch.setattr(jpo.support_settings, "baca_publik", lambda: SimpleNamespace(whatsapp_url=URL_WA))


def test_atur_jadwal_membawa_pesan_dengan_kode_murid(dukungan, monkeypatch):
    monkeypatch.setattr(kode_murid, "ambil", lambda kon, siswa_id: KODE if siswa_id == 7 else None)
    pesan = _pesan(jpo.tautan_admin(7))
    assert "mengatur jadwal" in pesan and KODE in pesan and "Hari dan jam yang cocok" in pesan


def test_atur_jadwal_tetap_berpesan_saat_kode_murid_gagal_dibaca(dukungan, monkeypatch):
    def gagal(kon, siswa_id):
        raise OSError("uji")
    monkeypatch.setattr(kode_murid, "ambil", gagal)
    pesan = _pesan(jpo.tautan_admin(7))
    assert "mengatur jadwal" in pesan and "None" not in pesan and "kode murid" not in pesan


def test_atur_jadwal_tanpa_nomor_dukungan_tetap_tanpa_tautan(monkeypatch):
    monkeypatch.setattr(jpo.support_settings, "baca_publik", lambda: None)
    assert jpo.tautan_admin(7) is None


def test_hubungi_admin_di_tagihan_membawa_pesan_tanpa_nama_anak():
    isi = kelas_pages.kartu_tagihan([_tagihan("belum_bayar")], "Raka", URL_WA, kode_murid=KODE)
    pesan = _pesan_tautan(isi)
    assert "ganti jadwal atau format" in pesan and KODE in pesan and "Raka" not in pesan


def test_bantuan_akun_orang_tua_membawa_pesan():
    assert "Tambah anak" in _pesan_tautan(akun_ortu_kelola_pages.halaman_bantuan("Tambah anak", "Uji", URL_WA).decode())
    assert "belum berisi anak" in _pesan_tautan(akun_ortu_pages.halaman_beranda((), URL_WA).decode())


def test_total_waktu_peta_menyebut_jeda():
    isi = {"menit_total": 27, "jumlah_soal": 20, "rata_detik_soal": 20, "rata_detik": 81, "jumlah_cepat": 0, "dilewati": 0}
    ubin = dict(hal2._ubin(isi))
    assert ubin["27 menit"] == "Dari mulai sampai selesai 20 soal, termasuk jeda"
    assert ubin["20 detik"] == "Rata-rata per soal"

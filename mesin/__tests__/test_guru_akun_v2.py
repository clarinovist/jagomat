"""Akun Panel Guru v2 (P6c): /akun satu halaman (WhatsApp, sandi, Anak saya) untuk guru saat v2 hidup.

Identitas hanya dari sesi. v2 mati, admin, dan section lain tetap halaman lama. Data sintetis di tmp_path; nomor WA
rekaan. Berkas ini hanya mengimpor modul produk dan *_kit.py agar harness mutasi bisa menyalinnya.
"""
from __future__ import annotations

import base64
import hashlib
import re

import pytest

import guru_murid_http
import guru_panel_http
import kontak_akun
from cek_http_kit import (  # noqa: F401
    AKUN_A, AKUN_ADMIN, AKUN_B, NAMA_A, NAMA_B, POLA_TOKEN, id_akun, keluarga, minta_mentah, server,
)

WA_MENTAH = "0812-3456-7890"
WA_BAKU = "6281234567890"


@pytest.fixture()
def v2_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def _wa_tersimpan(server, akun):
    with server.buka() as kon:
        baris = kontak_akun.ambil(kon, id_akun(akun))
    return baris["wa"] if baris else None


def _token_wa(isi: str) -> str:
    m = re.search(r'<form method="post" action="/akun/kontak"><input type="hidden" name="token" value="([^"]+)"', isi)
    assert m, isi[:400]
    return m.group(1)


def test_akun_v2_satu_halaman_hanya_anak_sendiri(server, keluarga, v2_hidup, monkeypatch):
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)
    kode, isi, _ = minta_mentah(server, "/akun", AKUN_A)
    assert kode == 200 and "Nomor WhatsApp" in isi and "Kata sandi" in isi and "Anak saya" in isi
    assert 'action="/akun/kontak"' in isi and 'name="aksi" value="sandi"' in isi and 'value="anak_baru"' in isi
    assert NAMA_A in isi and 'href="/guru/anak/%d"' % server.anak_a in isi
    assert NAMA_B not in isi and 'href="/guru/anak/%d"' % server.anak_b not in isi
    assert "tidak pernah ditampilkan ke anak" in isi
    assert "/pendamping" not in isi  # kartu Data Pendamping dihapus (3 Des)
    assert "section=langganan" not in isi and "Langganan" not in isi
    _, isi_b, _ = minta_mentah(server, "/akun", AKUN_B)
    assert NAMA_B in isi_b and NAMA_A not in isi_b


def test_akun_v2_profil_murid_mati_tanpa_tautan_lihat_di_murid(server, keluarga, v2_hidup, monkeypatch):
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: False)
    kode, isi, _ = minta_mentah(server, "/akun", AKUN_A)
    assert kode == 200 and NAMA_A in isi
    assert "Lihat di Murid" not in isi and 'href="/guru/anak/%d"' % server.anak_a not in isi


def test_akun_v2_semua_skrip_inline_diizinkan_csp(server, keluarga, v2_hidup):
    _, isi, hdr = minta_mentah(server, "/akun", AKUN_A)
    csp = hdr.get("Content-Security-Policy", "")
    skrip = re.findall(r"<script>(.*?)</script>", isi, re.S)
    assert skrip, "toggle mata sandi wajib ada"
    for badan in skrip:
        h = base64.b64encode(hashlib.sha256(badan.encode("utf-8")).digest()).decode()
        assert "'sha256-%s'" % h in csp, badan[:80]


def test_akun_v2_mati_dan_admin_tetap_halaman_lama(server, keluarga, v2_hidup, monkeypatch):
    _, admin, _ = minta_mentah(server, "/akun", AKUN_ADMIN)
    assert "Nomor WhatsApp" not in admin
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    _, lama, _ = minta_mentah(server, "/akun", AKUN_A)
    assert "Nomor WhatsApp" not in lama and "Daftar anak" not in lama


def test_akun_v2_query_asing_tetap_404_dan_section_lain_halaman_lama(server, keluarga, v2_hidup):
    acuan = minta_mentah(server, "/akun?x=1", AKUN_A)[:2]
    assert acuan[0] == 404
    for jalur in ("/akun?pesan=bebas", "/akun?pesan=wa-tersimpan&x=1", "/akun?section=akun&section=akun"):
        assert minta_mentah(server, jalur, AKUN_A)[:2] == acuan, jalur
    kode, isi, _ = minta_mentah(server, "/akun?section=siswa", AKUN_A)
    assert kode == 200 and "Daftar anak" in isi
    kode, isi, _ = minta_mentah(server, "/akun?pesan=wa-tersimpan", AKUN_A)
    assert kode == 200 and "Nomor WhatsApp tersimpan." in isi


WA_LAIN_MENTAH = "0855-5123-4567"
WA_LAIN_BAKU = "6285551234567"


def test_akun_v2_tidak_menampilkan_nomor_akun_lain(server, keluarga, v2_hidup):
    _, isi_b, _ = minta_mentah(server, "/akun", AKUN_B)
    kode, _, _ = minta_mentah(server, "/akun/kontak", AKUN_B, data={"token": _token_wa(isi_b), "wa": WA_LAIN_MENTAH})
    assert kode == 303 and _wa_tersimpan(server, AKUN_B) == WA_LAIN_BAKU
    _, isi_a, _ = minta_mentah(server, "/akun", AKUN_A)
    assert WA_LAIN_BAKU not in isi_a and 'id="akun-wa" type="tel" name="wa" value=""' in isi_a


def test_kontak_v2_get_alih_dan_post_simpan_ke_akun(server, keluarga, v2_hidup):
    kode, _, hdr = minta_mentah(server, "/akun/kontak", AKUN_A)
    assert kode == 303 and hdr.get("Location", "").endswith("/akun#wa")
    _, isi, _ = minta_mentah(server, "/akun", AKUN_A)
    kode, _, hdr = minta_mentah(server, "/akun/kontak", AKUN_A, data={"token": _token_wa(isi), "wa": WA_MENTAH})
    assert kode == 303 and hdr.get("Location", "").endswith("/akun?pesan=wa-tersimpan#wa")
    assert _wa_tersimpan(server, AKUN_A) == WA_BAKU and _wa_tersimpan(server, AKUN_B) is None
    _, isi2, _ = minta_mentah(server, "/akun", AKUN_A)
    assert 'value="%s"' % WA_BAKU in isi2
    assert WA_BAKU not in minta_mentah(server, "/akun", AKUN_B)[1]


def test_kontak_v2_nomor_tidak_sah_400_di_layar_akun_tanpa_simpan(server, keluarga, v2_hidup):
    _, isi, _ = minta_mentah(server, "/akun", AKUN_A)
    kode, isi2, _ = minta_mentah(server, "/akun/kontak", AKUN_A, data={"token": _token_wa(isi), "wa": "12"})
    assert kode == 400 and "Nomor WhatsApp" in isi2 and 'role="alert"' in isi2
    assert _wa_tersimpan(server, AKUN_A) is None


def test_kontak_v2_token_akun_lain_403_tanpa_simpan(server, keluarga, v2_hidup):
    _, isi_b, _ = minta_mentah(server, "/akun", AKUN_B)
    kode, _, _ = minta_mentah(server, "/akun/kontak", AKUN_A, data={"token": _token_wa(isi_b), "wa": WA_MENTAH})
    assert kode == 403 and _wa_tersimpan(server, AKUN_A) is None


def test_post_sandi_salah_dan_tambah_anak_kembali_ke_layar_v2(server, keluarga, v2_hidup):
    kode, isi, _ = minta_mentah(server, "/akun", AKUN_A, data={"aksi": "sandi", "lama": "salah-sekali-123",
                                                                 "baru": "baru-panjang-12345", "ulang": "baru-panjang-12345"})
    assert kode == 200 and "Sandi lama salah." in isi and "Nomor WhatsApp" in isi
    kode, isi, _ = minta_mentah(server, "/akun", AKUN_A, data={
        "aksi": "anak_baru", "nama": "Anak Sintetis Gama", "kelas_sekolah": "", "nama_akun": "gama-sintetis",
        "sandi_anak": "sandi-gama-123"})
    assert kode == 200 and "Anak Sintetis Gama" in isi and "Nomor WhatsApp" in isi
    assert "Anak Sintetis Gama" not in minta_mentah(server, "/akun", AKUN_B)[1]

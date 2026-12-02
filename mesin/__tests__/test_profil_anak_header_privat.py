"""Profil anak guru (GET /anak/<id>) memuat data anak: wajib no-store dan CSP privat di semua tab, dan setiap skrip
inline yang dirender harus berhash di CSP (tab, filter, dan form tetap jalan). Berbasis header dan body respons,
bukan nama fungsi, supaya mudah dibawa saat rute /anak dipindah."""
from __future__ import annotations

import base64
import hashlib
import re

import pytest

import database
from http_test_kit import SANDI_GURU, ServerUji

BAGIAN = ["", "?section=rencana", "?section=latihan", "?section=riwayat", "?section=perkembangan"]
SKRIP_INLINE = re.compile(r"<script(?P<attr>[^>]*)>(?P<isi>.*?)</script>", re.S)
HANDLER_INLINE = re.compile(r"<[a-zA-Z][^>]*\son[a-z]+\s*=", re.S)


@pytest.fixture(params=["dengan_pendamping", "tanpa_pendamping"])
def profil(request, tmp_path, monkeypatch):
    """Tanpa tombol Pendamping halaman tidak memuat penanda panel yang memicu jalur privat di `_kirim`: header privat
    harus tetap berlaku (bukan kebetulan dari isi halaman)."""
    if request.param == "tanpa_pendamping":
        import child_header
        monkeypatch.setattr(child_header, "tombol_pendamping", lambda *a, **k: "")
    s = ServerUji(tmp_path, monkeypatch)
    with s.buka() as kon:
        anak = database.tambah_siswa(kon, "Anak Sintetis", "P3", pemilik="guru")
        asing = database.tambah_siswa(kon, "Anak keluarga lain", "P3", pemilik="asing")
    yield s, anak, asing
    s.berhenti()


def _hash(isi: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(isi.encode()).digest()).decode() + "'"


def _header(header: dict, nama: str) -> str:
    return next((v for k, v in header.items() if k.lower() == nama.lower()), "")


@pytest.mark.parametrize("bagian", BAGIAN)
def test_profil_anak_no_store_dan_csp_privat(profil, bagian):
    s, anak, _ = profil
    kode, isi, header = s.minta(f"/anak/{anak}{bagian}", auth=("guru", SANDI_GURU))
    assert kode == 200 and "Anak Sintetis" in isi
    assert _header(header, "Cache-Control") == "no-store"
    csp = _header(header, "Content-Security-Policy")
    assert "default-src 'none'" in csp and "frame-ancestors 'none'" in csp and "form-action 'self'" in csp
    assert _header(header, "Referrer-Policy") == "no-referrer"
    assert _header(header, "X-Robots-Tag") == "noindex, nofollow"


@pytest.mark.parametrize("bagian", BAGIAN)
def test_profil_anak_semua_skrip_inline_berhash_di_csp_dan_tanpa_handler_inline(profil, bagian):
    s, anak, _ = profil
    _kode, isi, header = s.minta(f"/anak/{anak}{bagian}", auth=("guru", SANDI_GURU))
    csp = _header(header, "Content-Security-Policy")
    skrip = SKRIP_INLINE.findall(isi)
    for attr, tubuh in skrip:
        if "src=" in attr:
            continue
        assert _hash(tubuh) in csp, "skrip inline tanpa hash di CSP: %r" % tubuh[:60]
    assert not HANDLER_INLINE.search(isi)           # atribut onclick dkk akan diblokir CSP


def test_profil_anak_punya_skrip_inline_yang_diverifikasi(profil):
    # penjaga agar pemeriksaan hash di atas tidak kosong: shell memuat skrip offline berhash
    s, anak, _ = profil
    _kode, isi, header = s.minta(f"/anak/{anak}?section=rencana", auth=("guru", SANDI_GURU))
    assert [t for a, t in SKRIP_INLINE.findall(isi) if "src=" not in a]
    assert "script-src" in _header(header, "Content-Security-Policy")


def test_profil_anak_tanpa_pendamping_memang_tanpa_penanda_panel(tmp_path, monkeypatch):
    # penjaga varian: tanpa tombol, isi halaman tidak memuat penanda panel/latihan/bagikan yang mengalihkan `_kirim`
    import assistant_browser
    import child_header
    monkeypatch.setattr(child_header, "tombol_pendamping", lambda *a, **k: "")
    s = ServerUji(tmp_path, monkeypatch)
    try:
        with s.buka() as kon:
            anak = database.tambah_siswa(kon, "Anak Sintetis", "P3", pemilik="guru")
        _k, isi, _h = s.minta(f"/anak/{anak}?section=rencana", auth=("guru", SANDI_GURU))
        assert not assistant_browser.memiliki_panel(isi.encode())
    finally:
        s.berhenti()


def test_profil_anak_asing_tetap_404_tanpa_data(profil):
    s, _, asing = profil
    kode, isi, _h = s.minta(f"/anak/{asing}", auth=("guru", SANDI_GURU))
    assert kode == 404 and "Anak keluarga lain" not in isi


def test_rute_profil_memanggil_renderer_dengan_shell_privat(profil, monkeypatch):
    # shell privat: tanpa skrip sandi/kirim-ganda dan tanpa CDN font, yang akan diblokir CSP privat
    import web
    s, anak, _ = profil
    asli = web.halaman_anak
    kwargs_terakhir = {}

    def pantau(*args, **kwargs):
        kwargs_terakhir.update(kwargs)
        return asli(*args, **kwargs)

    monkeypatch.setattr(web, "halaman_anak", pantau)
    assert s.minta(f"/anak/{anak}", auth=("guru", SANDI_GURU))[0] == 200
    assert kwargs_terakhir.get("privat") is True

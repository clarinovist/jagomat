"""Laporan anak guru (GET /laporan/<id>) memuat data anak: wajib no-store dan CSP privat, dan setiap skrip inline yang
dirender harus berhash di CSP. Berbasis header dan body respons supaya mudah dibawa saat rute dipindah."""
from __future__ import annotations

import base64
import hashlib
import re

import pytest

import database
from http_test_kit import SANDI_GURU, ServerUji

BAGIAN = ["", "?section=ringkasan", "?section=perkembangan"]
SKRIP_INLINE = re.compile(r"<script(?P<attr>[^>]*)>(?P<isi>.*?)</script>", re.S)
HANDLER_INLINE = re.compile(r"<[a-zA-Z][^>]*\son[a-z]+\s*=", re.S)


@pytest.fixture()
def laporan(tmp_path, monkeypatch):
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
def test_laporan_anak_no_store_dan_csp_privat(laporan, bagian):
    s, anak, _ = laporan
    kode, isi, header = s.minta(f"/laporan/{anak}{bagian}", auth=("guru", SANDI_GURU))
    assert kode == 200 and "Anak Sintetis" in isi
    assert _header(header, "Cache-Control") == "no-store"
    csp = _header(header, "Content-Security-Policy")
    assert "default-src 'none'" in csp and "frame-ancestors 'none'" in csp and "form-action 'self'" in csp
    assert _header(header, "Referrer-Policy") == "no-referrer"
    assert _header(header, "X-Robots-Tag") == "noindex, nofollow"


@pytest.mark.parametrize("bagian", BAGIAN)
def test_laporan_anak_semua_skrip_inline_berhash_di_csp_dan_tanpa_handler_inline(laporan, bagian):
    s, anak, _ = laporan
    _kode, isi, header = s.minta(f"/laporan/{anak}{bagian}", auth=("guru", SANDI_GURU))
    csp = _header(header, "Content-Security-Policy")
    for attr, tubuh in SKRIP_INLINE.findall(isi):
        if "src=" in attr:
            continue
        assert _hash(tubuh) in csp, "skrip inline tanpa hash di CSP: %r" % tubuh[:60]
    assert not HANDLER_INLINE.search(isi)


def test_laporan_anak_asing_tetap_404_tanpa_data(laporan):
    s, _, asing = laporan
    kode, isi, _h = s.minta(f"/laporan/{asing}", auth=("guru", SANDI_GURU))
    assert kode == 404 and "Anak keluarga lain" not in isi


def test_rute_laporan_memanggil_renderer_dengan_shell_privat(laporan, monkeypatch):
    # shell privat: tanpa skrip sandi/kirim-ganda dan tanpa CDN font, yang akan diblokir CSP privat
    import web
    s, anak, _ = laporan
    asli = web.halaman_laporan
    kwargs_terakhir = {}

    def pantau(*args, **kwargs):
        kwargs_terakhir.update(kwargs)
        return asli(*args, **kwargs)

    monkeypatch.setattr(web, "halaman_laporan", pantau)
    assert s.minta(f"/laporan/{anak}", auth=("guru", SANDI_GURU))[0] == 200
    assert kwargs_terakhir.get("privat") is True


def test_laporan_non_guru_dirender_privat_tanpa_skrip_yang_diblokir_csp(laporan):
    # identitas non-guru (mis. pengelola) tadinya memakai shell publik dengan skrip sandi/kirim-ganda
    import reports
    s, anak, _ = laporan
    with s.buka() as kon:
        isi = reports.halaman_laporan(kon, anak, pengguna="pengelola", peran="admin", privat=True).decode()
    skrip = [t for a, t in SKRIP_INLINE.findall(isi) if "src=" not in a]
    assert len(skrip) == 1                                   # hanya skrip offline; tanpa sandi/kirim-ganda

"""Chip daftar Murid Panel Guru v2 (P6e): Semua / Private / Anak saya / Perlu ditinjau.

Penyaringan per guru (Kritis): setiap chip hanya menampilkan murid milik guru sesi; anak keluarga lain dan order guru
lain tidak pernah muncul, juga saat anak itu punya sesi perlu ditinjau. Data sintetis dari fixture `dunia`.
"""
from __future__ import annotations

import pytest

import database
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_anak_v2 import (  # noqa: F401
    AKUN_C, berkas_ekstra, dunia, v2_hidup,
)

TOPIK = "pola-bilangan"
RUTE = "/guru/murid"


def _anak(sid: int) -> str:
    return 'href="/guru/anak/%d"' % sid


def _order(order_id: str) -> str:
    return 'href="/guru/murid/%s"' % order_id


def _sesi_perlu(kon, siswa_id: int, seed: int) -> None:
    sesi_id = database.buat_sesi(kon, siswa_id, seed, topik=TOPIK)
    kon.execute("UPDATE sesi SET selesai='2026-11-20 10:00:00' WHERE id=?", (sesi_id,))


def _buka(server, jenis: str, akun=AKUN_A) -> str:
    kode, isi, _ = server.minta(RUTE + ("?jenis=" + jenis if jenis else ""), auth=akun)
    assert kode == 200, isi[:200]
    return isi


def test_chip_tampil_dan_semua_aktif_bawaan(server, dunia):
    isi = _buka(server, "")
    for label in ("Semua", "Private", "Anak saya", "Perlu ditinjau"):
        assert ">%s<span" % label in isi
    assert 'href="/guru/murid" aria-pressed="true">Semua' in isi
    assert 'href="/guru/murid?jenis=tinjau" aria-pressed="false">Perlu ditinjau' in isi


def test_chip_private_hanya_tabel_tanpa_bagian_anak(server, dunia):
    isi = _buka(server, "private")
    assert 'aria-pressed="true">Private' in isi
    assert _order(dunia.ord_beta) in isi and _order(dunia.ord_titipan) in isi
    assert _anak(dunia.rumah) not in isi  # chip Private: tanpa baris anak akun
    assert _order(dunia.ord_delta) not in isi and _anak(dunia.delta) not in isi


def test_chip_anak_saya_hanya_anak_pemilik_akun(server, dunia):
    isi = _buka(server, "anak")
    assert 'aria-pressed="true">Anak saya' in isi
    for sid in (dunia.rumah, dunia.beta, dunia.alfa):
        assert _anak(sid) in isi
    assert _anak(dunia.titipan) not in isi  # Private di A, pemilik B
    assert _anak(dunia.delta) not in isi
    assert _order(dunia.ord_beta) not in isi and _order(dunia.ord_titipan) not in isi  # tabel Private disembunyikan


def test_chip_anak_saya_guru_lain_hanya_anaknya(server, dunia):
    isi = _buka(server, "anak", akun=AKUN_B)
    assert _anak(dunia.delta) in isi and _anak(dunia.titipan) in isi
    for sid in (dunia.rumah, dunia.beta, dunia.alfa):
        assert _anak(sid) not in isi


def test_chip_anak_saya_kosong_tampil_pesan(server, dunia):
    isi = _buka(server, "anak", akun=AKUN_C)
    assert "Belum ada anak yang terdaftar langsung" in isi


def test_chip_perlu_ditinjau_hanya_milik_guru_sesi(server, dunia):
    with server.buka() as kon:
        _sesi_perlu(kon, dunia.rumah, seed=501)
        _sesi_perlu(kon, dunia.titipan, seed=502)
        _sesi_perlu(kon, dunia.delta, seed=503)
    isi = _buka(server, "tinjau")
    assert 'aria-pressed="true">Perlu ditinjau' in isi
    assert _anak(dunia.rumah) in isi  # anak di akun A dengan sesi perlu ditinjau
    assert _order(dunia.ord_titipan) in isi  # Private di A dengan sesi perlu ditinjau
    assert _order(dunia.ord_beta) not in isi  # Private A tanpa hal yang perlu ditinjau
    assert _anak(dunia.alfa) not in isi and _anak(dunia.beta) not in isi
    assert _anak(dunia.delta) not in isi and _order(dunia.ord_delta) not in isi  # milik B, walau perlu ditinjau


def test_chip_perlu_ditinjau_tanpa_apa_pun_kosong(server, dunia):
    isi = _buka(server, "tinjau")
    for sid in (dunia.rumah, dunia.beta, dunia.alfa, dunia.titipan, dunia.delta):
        assert _anak(sid) not in isi
    assert _order(dunia.ord_beta) not in isi and _order(dunia.ord_titipan) not in isi


@pytest.mark.parametrize("jenis", ["asing", "ANAK", "%3Cscript%3E"])
def test_jenis_asing_sama_dengan_semua(server, dunia, jenis):
    isi = _buka(server, jenis)
    assert 'href="/guru/murid" aria-pressed="true">Semua' in isi
    assert "<script>" not in isi.split("<body", 1)[-1].split("</nav>", 1)[0]
    assert _order(dunia.ord_beta) in isi and _anak(dunia.rumah) in isi


def test_paging_membawa_jenis(server, dunia):
    isi = _buka(server, "private")
    assert "jenis=private" in isi.replace("&amp;", "&").split('aria-pressed="true">Private', 1)[1]

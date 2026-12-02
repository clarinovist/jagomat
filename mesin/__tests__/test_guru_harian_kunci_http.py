"""Fase 7-1: POST guru pasang/lepas kunci tingkat — token, kepemilikan 404 identik, mutation."""
from __future__ import annotations

import re

import pytest

import auth
import harian_kunci_store
from cek_http_kit import AKUN_A, AKUN_B, minta_mentah
from test_guru_murid_v2 import jadwal, jam, server, v1_murid_hidup, v2_murid_hidup  # noqa: F401

RUTE = "/guru/murid/kunci-tingkat"
_PAT = re.compile(
    r'<form[^>]*action="/guru/murid/kunci-tingkat"[^>]*>.*?name="token" value="([^"]+)"', re.S)


def _token(isi: str) -> str:
    m = _PAT.search(isi)
    assert m, isi[:500]
    return m.group(1)


def _siswa(jadwal):  # noqa: F811
    import admin_store
    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        return int(kon.execute("SELECT siswa_id FROM kelas_order WHERE id=?", (jadwal["ord_beta"],)).fetchone()[0])


def test_profil_v2_sakelar_asli_dan_post_pasang_lepas(server, jadwal, jam, v2_murid_hidup):  # noqa: F811
    order = jadwal["ord_beta"]
    sid = _siswa(jadwal)
    kode, isi, _ = server.minta("/guru/murid/%s?tab=ringkasan" % order, auth=AKUN_A)
    assert kode == 200 and "Kunci di Tingkat N" in isi and "Simpan kunci" in isi
    token = _token(isi)
    kode, _, _ = minta_mentah(server, RUTE, akun=AKUN_A, data={
        "token": token, "order": order, "tingkat": "t5", "aksi": "pasang",
    }, headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})
    assert kode == 303
    with server.buka() as kon:
        assert harian_kunci_store.kunci_untuk(kon, sid) == "t5"
    _, isi2, _ = server.minta("/guru/murid/%s?tab=ringkasan" % order, auth=AKUN_A)
    assert "Anak hanya mendapat soal Kelas 5" in isi2 and "value=\"t5\" selected" in isi2
    kode, _, _ = minta_mentah(server, RUTE, akun=AKUN_A, data={
        "token": _token(isi2), "order": order, "tingkat": "t5", "aksi": "lepas",
    }, headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})
    assert kode == 303
    with server.buka() as kon:
        assert harian_kunci_store.kunci_untuk(kon, sid) is None


def test_post_guru_lain_404_tanpa_efek_dan_mutation(server, jadwal, jam, v2_murid_hidup, monkeypatch):  # noqa: F811
    order = jadwal["ord_beta"]
    sid = _siswa(jadwal)
    _, isi, _ = server.minta("/guru/murid/%s?tab=ringkasan" % order, auth=AKUN_A)
    token = _token(isi)
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_B)
    kode, body, _ = server.minta(RUTE, auth=AKUN_B, data={
        "token": token, "order": order, "tingkat": "t6", "aksi": "pasang",
    }, headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})
    assert (kode, body) == acuan[:2]
    with server.buka() as kon:
        assert harian_kunci_store.kunci_untuk(kon, sid) is None

    # Mutation: guard kepemilikan dimatikan -> guru B bisa mengunci murid guru A.
    import guru_murid_baca
    import guru_murid_http
    import guru_harian_kunci_http as hk
    import sessions
    token_b = hk.buat_token(sessions.principal_basic(*AKUN_B), None, order)
    asli = guru_murid_baca.murid_milik
    guru_a = auth.cari_akun(AKUN_A[0])["id_akun"]
    monkeypatch.setattr(guru_murid_http.baca, "murid_milik",
                        lambda kon, gid, oid, kini: asli(kon, guru_a, oid, kini))
    kode_mutan, _, _ = minta_mentah(server, RUTE, akun=AKUN_B, data={
        "token": token_b, "order": order, "tingkat": "t6", "aksi": "pasang",
    }, headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})
    assert kode_mutan == 303

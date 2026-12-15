"""Kartu "Beri akses gratis" di halaman anak (U5) lewat HTTP nyata, dan label paket di Panel Guru (U6). Data sintetis."""
from __future__ import annotations

import html
import re

import pytest

import admin_anak_lomba_http as kartu
import contest_gate
import lomba_hasil_resmi
import lomba_paket_kit as K
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, SANDI_ADMIN
from kelas_http_kit import buat_murid, jam, kidup, kmati, minta_mentah, server  # noqa: F401
from test_lomba_paket_http import ORTU, TAK_ADA, _isi, _keadaan, lomba  # noqa: F401

ALASAN = "Saudara <b>kandung</b>"


def _halaman(server, cookie, siswa_id=None, akhir=""):
    kode, isi, _ = minta_admin(server, "/admin?section=siswa&id=%d&tab=paket%s"
                               % (siswa_id or server.murid.siswa_id, akhir), cookie)
    assert kode == 200
    return isi


def _form(isi, rute) -> dict:
    potongan = re.search(r'<form method="post" action="%s".*?</form>' % re.escape(rute), isi, re.S).group(0)
    return {n: html.unescape(v) for n, v in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', potongan)}


def _kirim(server, cookie, rute, siswa_id=None, hapus=(), **ubah):
    data = {**_form(_halaman(server, cookie, siswa_id), rute), "reauth": SANDI_ADMIN,
            **({"event": K.EVENT, "alasan": ALASAN} if rute == kartu.RUTE_BERI else {}), **ubah}
    return minta_mentah(server, rute, None, {k: v for k, v in data.items() if k not in hapus},
                        {"Cookie": "osn_sesi=" + cookie})


def _hidup(server, siswa_id=None):
    with server.buka() as kon:
        return K.aktif(kon, siswa_id or server.murid.siswa_id)


def test_beri_lalu_cabut_dari_halaman_anak(lomba):
    cookie = login_admin(lomba)
    isi = _halaman(lomba, cookie)
    assert "Beri akses gratis" in isi and "Alasan (wajib)" in isi and "Persiapan OSN-K" in isi
    assert kartu.RUTE_BERI not in minta_admin(lomba, "/admin?section=siswa&id=%d" % lomba.murid.siswa_id, cookie)[1]

    kode, _i, tajuk = _kirim(lomba, cookie, kartu.RUTE_BERI)
    assert kode == 303 and tajuk["Location"].endswith("&tab=paket&pesan=akses-lomba-diberi")
    assert "Saudara" not in tajuk["Location"] and _hidup(lomba)
    isi = _halaman(lomba, cookie, akhir="&pesan=akses-lomba-diberi")
    assert kartu.PESAN["akses-lomba-diberi"] in isi and "Akses gratis" in isi and kartu.RUTE_BERI not in isi
    assert html.escape(ALASAN) in isi and ALASAN not in isi and "data-konfirmasi" in isi
    assert "Saudara" not in _isi(lomba, ORTU, lomba.murid.akun)  # alasan hanya untuk admin
    assert "Persiapan OSN-K" in _isi(lomba, ORTU, lomba.murid.akun)

    kode, _i, tajuk = _kirim(lomba, cookie, kartu.RUTE_CABUT)
    assert kode == 303 and tajuk["Location"].endswith("pesan=akses-lomba-dicabut") and not _hidup(lomba)
    isi = _halaman(lomba, cookie)
    assert "dicabut" in isi and kartu.RUTE_BERI in isi


@pytest.mark.parametrize("ubah,hapus,kode", [
    ({"alasan": ""}, (), 400), ({"alasan": "ab"}, (), 400), ({}, ("alasan",), 400), ({}, ("event",), 400),
    ({"tak_dikenal": "1"}, (), 400), ({"event": "tidak_ada"}, (), 409), ({"reauth": "salah-sekali-123"}, (), 403),
    ({"csrf": "palsu"}, (), 403), ({"tinjauan": "palsu"}, (), None),
])
def test_isian_atau_sandi_salah_tanpa_efek(lomba, ubah, hapus, kode):
    cookie = login_admin(lomba)
    sebelum = _keadaan(lomba)
    hasil = _kirim(lomba, cookie, kartu.RUTE_BERI, hapus=hapus, **ubah)
    assert hasil[0] == kode if kode else hasil[0] in (400, 403, 409)
    assert _keadaan(lomba) == sebelum and "Saudara" not in hasil[1]


def test_tinjauan_hanya_untuk_anak_dan_aksi_itu(lomba):
    lain = buat_murid(lomba, "murid-b", "Anak Beta")
    cookie = login_admin(lomba)
    _kirim(lomba, cookie, kartu.RUTE_BERI, lain.siswa_id)
    assert _hidup(lomba, lain.siswa_id) and not _hidup(lomba)  # anak = dari tinjauan halaman yang dibuka
    cabut = _form(_halaman(lomba, cookie, lain.siswa_id), kartu.RUTE_CABUT)
    beri = _form(_halaman(lomba, cookie), kartu.RUTE_BERI)
    sebelum = _keadaan(lomba)
    for rute, pinjam, isian in ((kartu.RUTE_BERI, cabut, {"event": K.EVENT, "alasan": ALASAN}), (kartu.RUTE_CABUT, beri, {})):
        kode = minta_mentah(lomba, rute, None, {**pinjam, **isian, "reauth": SANDI_ADMIN},
                            {"Cookie": "osn_sesi=" + cookie})[0]
        assert kode in (400, 403, 409)
    assert _keadaan(lomba) == sebelum


def test_selain_admin_dan_sakelar_mati_404_tanpa_efek(lomba, monkeypatch):
    cookie = login_admin(lomba)
    data = {**_form(_halaman(lomba, cookie), kartu.RUTE_BERI), "event": K.EVENT, "alasan": ALASAN, "reauth": SANDI_ADMIN}
    sebelum = _keadaan(lomba)
    for akun in (None, AKUN_A, lomba.murid.akun):
        for rute in (kartu.RUTE_BERI, kartu.RUTE_CABUT):
            hasil, acuan = minta_mentah(lomba, rute, akun, data), minta_mentah(lomba, TAK_ADA, akun, data)
            assert hasil[:2] == acuan[:2] and hasil[0] in (401, 404), (akun, rute)
    monkeypatch.setenv("OSN_LOMBA", "0")
    assert "akses-lomba" not in _halaman(lomba, cookie)
    kepala = {"Cookie": "osn_sesi=" + cookie}
    assert minta_mentah(lomba, kartu.RUTE_BERI, None, data, kepala)[0] == 404
    assert _keadaan(lomba) == sebelum


def test_anak_dengan_paket_lunas_tidak_ditawari_akses_atau_cabut(lomba):
    with lomba.buka() as kon:
        K.lunas(kon, lomba.murid.siswa_id, lomba.paket)
    isi = _halaman(lomba, login_admin(lomba))
    assert "Paket lunas" in isi and kartu.RUTE_BERI not in isi and kartu.RUTE_CABUT not in isi


def test_akses_gratis_tetap_bisa_dicabut_saat_paket_juga_lunas(lomba):
    """Tagihan dibuat dulu, akses gratis diberikan, lalu tagihan disetujui: keduanya berlaku, akses tetap bisa dicabut."""
    cookie, siswa = login_admin(lomba), lomba.murid.siswa_id
    with lomba.buka() as kon:
        order = K.tagih(kon, siswa, lomba.paket)
    assert _kirim(lomba, cookie, kartu.RUTE_BERI)[0] == 303
    with lomba.buka() as kon:
        K.putusan.setujui(kon, order, K.ADMIN, K.BESOK, bukti_dilihat=K.unggah(kon, siswa))
    assert "Paket lunas" in _halaman(lomba, cookie)
    assert _kirim(lomba, cookie, kartu.RUTE_CABUT)[0] == 303
    assert _hidup(lomba) and kartu.RUTE_CABUT not in _halaman(lomba, cookie)  # paketnya tetap berlaku


def test_sesudah_hari_h_latihan_tertutup_tetapi_hasil_resmi_tetap_di_halaman_orang_tua(lomba, monkeypatch):
    cookie = login_admin(lomba)
    _kirim(lomba, cookie, kartu.RUTE_BERI)
    assert minta_mentah(lomba, "/murid/lomba", lomba.murid.akun)[0] == 200
    monkeypatch.setattr(contest_gate, "_sekarang", lambda: 1_800_000_000)  # 15 Jan 2027
    sebelum = _keadaan(lomba)
    for jalur, data in (("/murid/lomba", None), ("/murid/lomba/mulai", {"mode": "latihan"})):
        assert minta_mentah(lomba, jalur, lomba.murid.akun, data)[0] == 404
    assert _keadaan(lomba) == sebelum
    with lomba.buka() as kon:  # hasil dicatat guru sesudah lomba
        lomba_hasil_resmi.catat(kon, K.EVENT, lomba.murid.siswa_id, "emas", None, "guru-sintetis", 1_800_000_000)
    assert "Medali emas" in _isi(lomba, ORTU, lomba.murid.akun)

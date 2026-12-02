"""Ganti koordinator lembaga lewat HTTP nyata: tinjau → CSRF + sandi + konfirmasi → 303.

Tinjauan basi ditolak 409, non-admin melihat 404 yang sama dengan rute admin lain,
dan log aplikasi hanya memuat id lembaga/id akun (tanpa data anak).
"""
from __future__ import annotations

import re
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_lembaga_pages as ui  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import lembaga_koordinator as K  # noqa: E402
import lembaga_store as L  # noqa: E402
from test_admin_http_c import (  # noqa: E402,F401
    SANDI_ADMIN, SANDI_ORANG_TUA, _hidden, _login, _minta, server,
)

SANDI = "sandi-koordinator-http-123"
LAMA, BARU = "koor-http-lama", "guru-http-baru"
ANAK_SATU, ANAK_DUA = "ANAK-SINTETIS-RAHASIA-SATU", "ANAK-SINTETIS-RAHASIA-DUA"


@pytest.fixture()
def siap(server):
    for nama in (LAMA, BARU):
        auth.tambah_akun(nama, SANDI + nama, "guru")
    with server.buka() as kon:
        lid = L.buat_lembaga(kon, nama="Les Tinjau Koordinator", pemilik=LAMA)
        L.tambah_anggota(kon, lembaga_id=lid, guru=BARU)
        for nama in (ANAK_SATU, ANAK_DUA):
            database.tambah_siswa(kon, nama, "P3", pemilik=LAMA)
    server.lembaga_id = lid
    server.token = _login(server, "Admin-C", SANDI_ADMIN)
    return server


def _halaman(siap, jalur=None):
    kode, isi, _ = _minta(siap, jalur or "/admin/lembaga", cookie=siap.token)
    assert kode == 200
    return isi


def _tinjau(siap):
    """Buka tinjauan memakai pilihan yang benar-benar ada di kartu lembaga."""
    isi = _halaman(siap)
    blok = re.search(
        r'<form class="admin-form-cari" method="get" action="/admin/lembaga">.*?</form>', isi, re.S)
    assert blok is not None and ('name="calon"' in blok.group(0))
    kode, isi, _ = _minta(
        siap, "/admin/lembaga?" + urllib.parse.urlencode({
            "tinjau_koordinator": "1", "lembaga_id": str(siap.lembaga_id), "calon": BARU,
        }), cookie=siap.token)
    assert kode == 200
    return isi


def _post(siap, data, token=None):
    return _minta(siap, ui.RUTE_GANTI_KOORDINATOR, cookie=token or siap.token, data=data,
                  headers={"Origin": siap.alamat, "Sec-Fetch-Site": "same-origin"})


def _form_tinjau(siap):
    isi = _tinjau(siap)
    return {
        "lembaga_id": str(siap.lembaga_id), "guru_baru": BARU,
        "csrf": _hidden(isi, "csrf"), "tinjauan": _hidden(isi, "tinjauan"),
        "reauth": SANDI_ADMIN,
    }


def _pemilik(siap):
    with siap.buka() as kon:
        return L.lembaga_milik(kon, BARU) is not None, tuple(
            r[0] for r in kon.execute("SELECT pemilik FROM siswa ORDER BY id"))


def test_kartu_menawarkan_pilihan_anggota_tanpa_form_tulis_baru(siap):
    isi = _halaman(siap)
    assert "Ganti koordinator…" in isi
    assert 'method="get" action="/admin/lembaga"' in isi
    assert '<option value="%s">%s</option>' % (BARU, BARU) in isi
    # Palang lama tidak berubah: daftar aksi tulis masih empat rute.
    aksi = {re.search(r'action="([^"]+)"', b).group(1)
            for b in re.findall(r'<form\b.*?</form>', isi, re.S)
            if 'action="/admin/lembaga/' in b}
    assert aksi == {"/admin/lembaga/buat", "/admin/lembaga/anggota",
                    "/admin/lembaga/lepas", "/admin/lembaga/bubarkan"}


def test_halaman_tinjau_menyebut_jumlah_anak_tanpa_nama_serta_data_konfirmasi(siap):
    isi = _tinjau(siap)
    assert "Koordinator saat ini" in isi and BARU in isi
    assert "<strong>2 anak</strong> akan ikut pindah" in isi
    assert ANAK_SATU not in isi and ANAK_DUA not in isi
    assert 'data-konfirmasi="Ganti koordinator menjadi' in isi
    assert 'action="%s"' % ui.RUTE_GANTI_KOORDINATOR in isi
    assert 'name="csrf"' in isi and 'name="tinjauan"' in isi
    assert 'type="password" name="reauth"' in isi
    assert 'name="lembaga_id" value="%d"' % siap.lembaga_id in isi
    assert 'name="guru_baru" value="%s"' % BARU in isi


def test_post_sukses_memindahkan_kepemilikan_dan_mencatat_log_tanpa_nama_anak(siap, caplog):
    data = _form_tinjau(siap)
    caplog.set_level("INFO", logger="admin_lembaga_http")
    kode, _, header = _post(siap, data)
    assert kode == 303 and header["Location"] == "/admin/lembaga"
    punya, pemilik = _pemilik(siap)
    assert punya and pemilik[-2:] == (BARU, BARU)
    with siap.buka() as kon:
        assert L.anggota(kon, siap.lembaga_id) == (LAMA,)
    pesan = "\n".join(r.getMessage() for r in caplog.records if r.name == "admin_lembaga_http")
    assert "ganti koordinator" in pesan and str(siap.lembaga_id) in pesan
    assert ANAK_SATU not in pesan and ANAK_DUA not in pesan and LAMA not in pesan and BARU not in pesan
    for akun in (LAMA, BARU):
        assert auth.cari_akun(akun)["id_akun"] in pesan


@pytest.mark.parametrize("ubah", [
    {"reauth": "sandi-salah-123"},
    {"csrf": "palsu"},
    {"tinjauan": "palsu"},
])
def test_csrf_tinjauan_atau_sandi_salah_ditolak_tanpa_efek(siap, ubah):
    data = {**_form_tinjau(siap), **ubah}
    sebelum = _pemilik(siap)
    kode, _, _ = _post(siap, data)
    assert kode in (400, 403)
    assert _pemilik(siap) == sebelum


def test_tinjauan_basi_koordinator_sudah_berubah_409(siap):
    data = _form_tinjau(siap)
    with siap.buka() as kon:
        kon.execute("UPDATE lembaga SET pemilik=? WHERE id=?", (BARU, siap.lembaga_id))
        kon.execute("DELETE FROM anggota_lembaga WHERE lembaga_id=? AND guru=?", (siap.lembaga_id, BARU))
    sebelum = _pemilik(siap)
    kode, _, _ = _post(siap, data)
    assert kode == 409
    assert _pemilik(siap) == sebelum


def test_tinjauan_terikat_lembaga_dan_guru(siap):
    data = _form_tinjau(siap)
    with siap.buka() as kon:
        lain = L.buat_lembaga(kon, nama="Les Lain", pemilik="Ortu-C")
    sebelum = _pemilik(siap)
    for ubah in ({"lembaga_id": str(lain)}, {"guru_baru": "Ortu-C"}):
        kode, _, _ = _post(siap, {**data, **ubah})
        assert kode in (400, 403, 409)
        assert _pemilik(siap) == sebelum


def test_non_admin_404_identik(siap):
    acuan = _minta(siap, "/admin/tidak-ada")[:2]
    sebelum = _pemilik(siap)
    for jalur in (ui.RUTE_GANTI_KOORDINATOR,
                  "/admin/lembaga?" + urllib.parse.urlencode({
                      "tinjau_koordinator": "1", "lembaga_id": str(siap.lembaga_id), "calon": BARU})):
        assert _minta(siap, jalur)[:2] == acuan
        assert _minta(siap, jalur, auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2] == acuan
        assert _minta(siap, jalur, data={"a": "b"}, auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2] == acuan
    assert _pemilik(siap) == sebelum

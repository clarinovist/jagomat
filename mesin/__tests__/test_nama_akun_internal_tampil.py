"""Nama akun murid internal (`anak_<24 heks>`) tidak tampil di halaman guru dan admin (audit 24 Des 2026, L2).

HTTP nyata, data sintetis. Akun anak biasa tetap tampil seperti semula.
"""
from __future__ import annotations

import html
import re

import pytest

import account_pages
import admin_http
import admin_pages
import admin_queries
import auth
import nama_akun
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, minta_mentah, server, tambah_anak  # noqa: F401

INTERNAL = "anak_" + "0123456789abcdef01234567"
BIASA = "rara-sintetis"
SANDI = "sandi-anak-sintetis-1"
PANGGILAN = "Anak Sintetis Internal"
GANTI_SANDI = 'name="aksi" value="akun_murid_sandi"'


@pytest.fixture()
def anak(server):  # noqa: F811
    """Dua anak milik guru A: satu berakun internal, satu berakun biasa."""
    internal = tambah_anak(server, PANGGILAN, AKUN_A[0], 4)
    biasa = tambah_anak(server, "Anak Sintetis Biasa", AKUN_A[0], 4)
    auth.tambah_akun(INTERNAL, SANDI, "murid", siswa_id=internal)
    auth.tambah_akun(BIASA, SANDI, "murid", siswa_id=biasa)
    return {"internal": internal, "biasa": biasa}


def _id(nama: str) -> str:
    return auth.cari_akun(nama)["id_akun"]


def _guru(server, jalur: str) -> str:  # noqa: F811
    kode, isi, _ = minta_mentah(server, jalur, AKUN_A)
    assert kode == 200, jalur
    return isi


def _admin(server, cookie: str, jalur: str) -> str:  # noqa: F811
    kode, isi, _ = minta_admin(server, jalur, cookie)
    assert kode == 200, jalur
    return isi


def _tanpa_internal(isi: str) -> None:
    assert INTERNAL not in isi


def test_helper_mengenali_hanya_pola_internal():
    assert nama_akun.murid_internal(INTERNAL)
    assert not nama_akun.murid_internal(BIASA) and not nama_akun.murid_internal("anak_" + "a" * 23)
    assert not nama_akun.murid_internal(None)
    assert nama_akun.login_tampil(BIASA) == BIASA
    assert nama_akun.login_tampil(INTERNAL) == nama_akun.TEKS_LEWAT_ORTU


def test_halaman_latihan_guru_tanpa_nama_internal_dan_tanpa_form_sandinya(server, anak):  # noqa: F811
    isi = _guru(server, "/akun?section=siswa")
    _tanpa_internal(isi)
    assert "Login: lewat akun orang tua" in isi and "Login: " + BIASA in isi
    assert isi.count(GANTI_SANDI) == 1 and 'name="nama" value="%s"' % BIASA in isi


def test_tambah_akun_kedua_ditolak_tanpa_nama_internal(server, anak):  # noqa: F811
    with server.buka() as kon:
        pesan, galat = account_pages.proses_akun(kon, {
            "aksi": "akun_murid_tambah", "siswa_id": str(anak["internal"]), "sandi": SANDI,
        }, AKUN_A[0])
    assert not pesan and nama_akun.TEKS_LEWAT_ORTU in galat
    _tanpa_internal(galat)


def test_kartu_anak_di_akun_guru_tanpa_nama_internal(server, anak):  # noqa: F811
    isi = _guru(server, "/akun")
    _tanpa_internal(isi)
    assert "login lewat akun orang tua" in isi and "login " + BIASA in isi


def test_daftar_anak_admin_tanpa_nama_internal(server, anak):  # noqa: F811
    """Daftar anak tidak memuat nama login sama sekali; penjaga supaya tetap begitu."""
    _tanpa_internal(_admin(server, login_admin(server), "/admin?section=siswa"))


def test_kartu_login_admin_tanpa_nama_dan_tanpa_setel_ulang_sandi(server, anak):  # noqa: F811
    cookie = login_admin(server)
    for tab in ("", "&tab=login"):
        isi = _admin(server, cookie, "/admin?section=siswa&id=%d%s" % (anak["internal"], tab))
        _tanpa_internal(isi)
    assert nama_akun.TEKS_LEWAT_ORTU in isi
    assert "Buat sandi sementara" not in isi and "Setel ulang sandi" not in isi
    assert "Keluarkan" in isi
    biasa = _admin(server, cookie, "/admin?section=siswa&id=%d&tab=login" % anak["biasa"])
    assert "<code>%s</code>" % BIASA in biasa and "Buat sandi sementara" in biasa


@pytest.mark.parametrize("aksi", ["account_session_revoke", "account_login_delete"])
def test_tinjau_akun_admin_tanpa_nama_internal(server, anak, aksi):  # noqa: F811
    isi = _admin(server, login_admin(server), "/admin/tinjau?aksi=%s&id=%s" % (aksi, _id(INTERNAL)))
    _tanpa_internal(isi)


def test_render_detail_siswa_admin_tanpa_nama_internal(server, anak):  # noqa: F811
    with server.buka() as kon:
        detail = admin_queries.detail_siswa(kon, admin_http._konteks(kon), anak["internal"])
    isi = admin_pages.render_detail_siswa(detail)
    _tanpa_internal(isi)
    assert nama_akun.TEKS_LEWAT_ORTU in isi and "account_password_reset" not in isi
    assert "account_session_revoke" in isi


def _pilihan_massal(server, cookie: str) -> tuple:  # noqa: F811
    """(halaman pilih, halaman sesudah 'Tambahkan halaman ini ke pilihan')."""
    awal = _admin(server, cookie, "/admin/bulk/pilih?peran=murid")
    form = awal.split('<form class="admin-form-pendek" method="post" action="/admin/bulk/pilih">')[2]
    data = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', form.split("</form>")[0]))
    data = {nama: html.unescape(nilai) for nama, nilai in data.items()}
    data["mode"] = "halaman"
    kode, sesudah, _ = minta_admin(server, "/admin/bulk/pilih", cookie, data)
    assert kode == 200
    return awal, sesudah


def test_pilihan_massal_memakai_nama_panggilan_dan_nilai_form_tetap(server, anak):  # noqa: F811
    awal, sesudah = _pilihan_massal(server, login_admin(server))
    label = "%s · lewat akun orang tua · %s" % (PANGGILAN, _id(INTERNAL)[-4:])
    for isi in (awal, sesudah):
        _tanpa_internal(isi)
        assert label in isi and BIASA in isi
    assert 'value="%s"' % _id(INTERNAL) in awal and 'name="hapus" value="%s"' % _id(INTERNAL) in sesudah


def test_label_massal_tanpa_nama_panggilan_memakai_ekor_id():
    akun = {"pengguna": INTERNAL, "id_akun": "akun_" + "f" * 28 + "1a2b"}
    assert nama_akun.label_akun(akun) == "Anak lewat akun orang tua · 1a2b"
    assert nama_akun.label_akun({"pengguna": BIASA, "id_akun": "akun_x"}) == BIASA


def test_peta_nama_pelaku_tanpa_nama_internal(server, anak):  # noqa: F811
    peta = nama_akun.peta()
    assert INTERNAL not in peta.values() and BIASA in peta.values()
    assert peta[_id(INTERNAL)] == "Anak lewat akun orang tua · " + _id(INTERNAL)[-4:]

"""Sandi sementara anak dari detail anak (POST /admin/siswa/sandi-sementara), HTTP nyata (keputusan 8 Des, K2, Kritis).

Data SINTETIS: "Anak C" dan "Anak Lain" dari harness server, masing-masing dengan akun murid. Tes membuktikan: sandi
dibuat server dan tampil sekali (no-store), berbeda tiap panggilan, hanya hash yang tersimpan, tidak masuk log/
Location/riwayat, sesi murid lama dicabut, dan POST tanpa sandi admin / CSRF / centang verifikasi / ikatan tinjauan
ditolak tanpa efek samping. Mutasi guard (uji_mutasi) membuat tes merah saat cek sandi admin, centang, atau ikatan
dimatikan.
"""
from __future__ import annotations

import logging
import re

import pytest

import admin_anak_sandi_http as sandi_http
import admin_http as H
import admin_security
import auth
import database
from harian_mutasi_kit import uji_mutasi
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: F401

ORIGIN = {"Sec-Fetch-Site": "same-origin"}
SANDI_MURID = "sandi-murid-sandi-sementara-123"
POLA_SANDI = re.compile(r'readonly value="([^"]+)"')
BERKAS = "admin_anak_sandi_http.py"
TES = "test_admin_anak_sandi_sementara.py"
KIT = tuple(sorted(p.name for p in __import__("pathlib").Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES, "test_admin_http_c.py")


@pytest.fixture()
def anak(server, tmp_path, monkeypatch):  # noqa: F811
    with server.buka() as kon:
        server.lain = database.tambah_siswa(kon, "Anak Lain", "P3", pemilik="Ortu-C")
    auth.tambah_akun("anak-c-m", SANDI_MURID, "murid", siswa_id=server.siswa_c)
    auth.tambah_akun("anak-lain-m", SANDI_MURID, "murid", siswa_id=server.lain)
    return server


def _form(server, cookie, siswa_id) -> str:
    akun = auth.cari_akun("Admin-C")
    with server.buka() as kon:
        markup = sandi_http.form_sandi(kon, akun, cookie, H._csrf(akun, cookie), siswa_id)
    assert markup, "form sandi sementara tidak dibuat"
    return markup


def _kirim(server, cookie, siswa_id, *, ubah=None):
    form = _form(server, cookie, siswa_id)
    data = {
        "csrf": _hidden(form, "csrf"), "tinjauan": _hidden(form, "tinjauan"),
        "reauth": SANDI_ADMIN, sandi_http.FIELD_VERIFIKASI: "1",
    }
    data.update(ubah or {})
    data = {nama: nilai for nama, nilai in data.items() if nilai is not None}
    return _minta(server, sandi_http.RUTE, cookie=cookie, data=data,
                  headers={"Origin": server.alamat, **ORIGIN})


def _sandi_dari(isi: str) -> str:
    cocok = POLA_SANDI.search(isi)
    assert cocok is not None, "sandi tidak ditampilkan"
    return cocok.group(1)


def _masuk(server, nama: str, sandi: str) -> bool:
    _, _, hdr = _minta(server, "/masuk", data={"nama": nama, "sandi": sandi})
    return "osn_sesi=" in hdr.get("Set-Cookie", "")


def _murid_masuk(server, sandi: str) -> bool:
    return _masuk(server, "anak-c-m", sandi)


def test_sandi_sementara_tampil_sekali_dan_bisa_dipakai_masuk(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)

    kode, isi, hdr = _kirim(anak, cookie, anak.siswa_c)

    assert kode == 200
    assert hdr["Cache-Control"] == "no-store"
    assert _murid_masuk(anak, _sandi_dari(isi))
    assert not _murid_masuk(anak, SANDI_MURID)


def test_sandi_sementara_tampil_sebagai_popup_dengan_salin_pesan_orang_tua(anak):
    # Arrange
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)

    # Act
    kode, isi, _ = _kirim(anak, cookie, anak.siswa_c)

    # Assert: pop-up 15 Des 2026; sandi sekali di markup, tanpa wa.me/onclick, kembali ke tab Login anak.
    sandi = _sandi_dari(isi)
    assert kode == 200 and '<dialog class="admin-dialog-akses" id="dialog-akses" open' in isi
    assert "Salin pesan untuk orang tua" in isi and "Salin pesan untuk guru" not in isi
    assert isi.count(sandi) == 1
    assert "wa.me" not in isi and "onclick" not in isi
    assert 'href="/admin?section=siswa&amp;id=%d&amp;tab=login">Sudah saya simpan' % anak.siswa_c in isi


def test_sandi_sementara_berbeda_tiap_panggilan(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)

    _, isi_1, _ = _kirim(anak, cookie, anak.siswa_c)
    _, isi_2, _ = _kirim(anak, cookie, anak.siswa_c)

    assert _sandi_dari(isi_1) != _sandi_dari(isi_2)


def test_sandi_tidak_masuk_log_location_berkas_auth_atau_riwayat(anak, caplog):
    caplog.set_level(logging.DEBUG)
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)

    _, isi, hdr = _kirim(anak, cookie, anak.siswa_c)
    sandi = _sandi_dari(isi)
    _, riwayat, _ = _minta(anak, "/admin?section=siswa&id=%d&tab=riwayat" % anak.siswa_c, cookie=cookie)

    assert "Location" not in hdr
    assert sandi not in caplog.text
    assert sandi not in riwayat
    assert sandi.encode() not in auth.BERKAS_SANDI.read_bytes()


def test_sesi_murid_lama_dicabut_setelah_sandi_dibuat(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    murid = _login(anak, "anak-c-m", SANDI_MURID)
    assert _minta(anak, "/murid/", cookie=murid)[0] == 200

    _kirim(anak, cookie, anak.siswa_c)

    assert _minta(anak, "/murid/", cookie=murid)[0] != 200


@pytest.mark.parametrize("ubah,kode_harap", [
    ({"reauth": "sandi-salah-sintetis"}, 403),
    ({"verifikasi": None}, 403),
    ({"verifikasi": "0"}, 403),
    ({"csrf": "csrf-palsu-sintetis"}, 403),
    ({"siswa_id": "999"}, 400),
], ids=["sandi_admin_salah", "centang_hilang", "centang_nol", "csrf_salah", "field_asing"])
def test_isian_tidak_sah_ditolak_tanpa_efek(anak, ubah, kode_harap):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)

    kode, isi, _ = _kirim(anak, cookie, anak.siswa_c, ubah=ubah)

    assert kode == kode_harap
    assert "readonly value=" not in isi
    assert _murid_masuk(anak, SANDI_MURID)


def test_tinjauan_akun_lain_ditolak_tanpa_efek(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    akun = auth.cari_akun("Admin-C")
    akun_lain = auth.cari_akun("anak-lain-m")
    tinjauan = admin_security.buat_tinjauan(akun, cookie, sandi_http.AKSI_SANDI_SEMENTARA, {
        "siswa_id": anak.siswa_c, "target_id": akun_lain["id_akun"],
        "target_revisi": auth.revisi_auth(akun_lain), "target_peran": "murid", "section": "siswa",
    })

    kode, isi, _ = _minta(anak, sandi_http.RUTE, cookie=cookie, data={
        "csrf": H._csrf(akun, cookie), "tinjauan": tinjauan, "reauth": SANDI_ADMIN,
        sandi_http.FIELD_VERIFIKASI: "1",
    }, headers={"Origin": anak.alamat, **ORIGIN})

    assert kode == 403
    assert "readonly value=" not in isi
    assert _masuk(anak, "anak-lain-m", SANDI_MURID)
    assert _murid_masuk(anak, SANDI_MURID)


def test_revisi_akun_berubah_ditolak_409_tanpa_efek(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _form(anak, cookie, anak.siswa_c)
    auth.naikkan_revisi_auth(auth.cari_akun("anak-c-m")["id_akun"])

    kode, isi, _ = _minta(anak, sandi_http.RUTE, cookie=cookie, data={
        "csrf": _hidden(form, "csrf"), "tinjauan": _hidden(form, "tinjauan"),
        "reauth": SANDI_ADMIN, sandi_http.FIELD_VERIFIKASI: "1",
    }, headers={"Origin": anak.alamat, **ORIGIN})

    assert kode == 409
    assert "readonly value=" not in isi
    assert _murid_masuk(anak, SANDI_MURID)


def test_non_admin_mendapat_404_identik(anak):
    acuan = _minta(anak, "/admin/tidak-ada", data={})
    cookie_murid = _login(anak, "anak-c-m", SANDI_MURID)

    kode, isi, _ = _minta(anak, sandi_http.RUTE, cookie=cookie_murid,
                          data={"reauth": SANDI_MURID, sandi_http.FIELD_VERIFIKASI: "1"},
                          headers={"Origin": anak.alamat, **ORIGIN})

    assert (kode, isi) == acuan[:2]
    assert _murid_masuk(anak, SANDI_MURID)


def test_guard_sandi_admin_merah_saat_dimatikan(tmp_path):
    uji_mutasi(tmp_path, "admin_http.py", [("            _sandi_ulang(principal, data)\n", "            pass\n")],
               TES, "sandi_admin_salah", SALIN_TES)


def test_guard_centang_verifikasi_merah_saat_dimatikan(tmp_path):
    uji_mutasi(tmp_path, BERKAS, [("    _pastikan_verifikasi(data)\n", "    pass\n")],
               TES, "centang_hilang", SALIN_TES)


def test_guard_ikatan_tinjauan_merah_saat_dimatikan(tmp_path):
    uji_mutasi(tmp_path, BERKAS, [("    kontak._periksa_ikatan(siswa_id, meta, akun_murid)\n", "    pass\n")],
               TES, "tinjauan_akun_lain", SALIN_TES)

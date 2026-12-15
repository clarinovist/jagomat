"""Sandi awal akun guru dibuat sistem dan tampil sekali (K2, 5 Des 2026), lewat HTTP nyata.

Field sandi_baru tidak lagi dipakai dan tidak ada di form. Respons POST pertama memuat sandi awal langsung
(200, tanpa Location, Cache-Control no-store). Replay token yang sama tidak membuat akun dan tidak menampilkan
sandi lagi. Reauth tetap wajib.
"""
from __future__ import annotations

import base64
import hashlib
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_akses_dialog  # noqa: E402
import admin_http  # noqa: E402
import admin_pages  # noqa: E402
import auth  # noqa: E402
from teacher_style import SKRIP_MATA_SANDI  # noqa: E402
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: E402,F401

ALIAS = "guru-sandi-awal"
KIRIMAN_ADMIN = "kiriman-admin-tidak-dipakai-1"
PANJANG_SANDI_AWAL = 32  # token_urlsafe(24) menghasilkan 32 karakter
JUDUL_KARTU = "Sandi awal, catat sekarang"
POLA_SANDI_AWAL = re.compile(r'value="([^"]+)" aria-label="Sandi awal"')
RUTE_TINJAU = "/admin/tinjau?aksi=account_teacher_create&dari=guru"


@pytest.fixture()
def admin(server):
    server.token = _login(server, "Admin-C", SANDI_ADMIN)
    return server


def _form(server):
    kode, isi, _ = _minta(server, RUTE_TINJAU, cookie=server.token)
    assert kode == 200
    return {
        "aksi": "account_teacher_create", "csrf": _hidden(isi, "csrf"),
        "tinjauan": _hidden(isi, "tinjauan"), "alias": ALIAS, "reauth": SANDI_ADMIN,
    }


def _kirim(server, data):
    return _minta(server, "/admin/akun", cookie=server.token, data=data,
                  headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


def _sandi_awal(isi):
    cocok = POLA_SANDI_AWAL.search(isi)
    assert cocok is not None, "kartu sandi awal tidak tampil"
    return cocok.group(1)


def test_form_tidak_lagi_memuat_field_sandi_baru(admin):
    kode, isi, _ = _minta(admin, RUTE_TINJAU, cookie=admin.token)

    assert kode == 200
    assert 'name="sandi_baru"' not in isi
    assert 'name="reauth"' in isi


def test_sandi_awal_tampil_sekali_dan_memenuhi_panjang_generator(admin):
    kode, isi, _ = _kirim(admin, _form(admin))

    assert kode == 200 and JUDUL_KARTU in isi
    sandi = _sandi_awal(isi)
    assert len(sandi) == PANJANG_SANDI_AWAL and len(sandi) >= 12
    assert isi.count(sandi) == 1


def test_sandi_awal_bisa_dipakai_login_guru_dan_hanya_hash_tersimpan(admin):
    _, isi, _ = _kirim(admin, _form(admin))
    sandi = _sandi_awal(isi)

    assert auth.periksa_peran(ALIAS, sandi, "guru")
    assert _login(admin, ALIAS, sandi)
    assert sandi not in repr(auth.cari_akun(ALIAS))


def test_respons_sandi_awal_no_store_dan_tanpa_redirect(admin):
    kode, _, headers = _kirim(admin, _form(admin))

    assert kode == 200
    assert headers.get("Cache-Control") == "no-store"
    assert "Location" not in headers


def test_sandi_awal_tidak_masuk_url_atau_berkas_state(admin):
    _, isi, headers = _kirim(admin, _form(admin))
    sandi = _sandi_awal(isi)

    assert sandi not in headers.get("Location", "")
    for berkas in Path(admin.db).parent.rglob("*"):
        if berkas.is_file():
            assert sandi.encode("utf-8") not in berkas.read_bytes(), berkas.name


def test_replay_token_sama_tidak_membuat_akun_kedua_dan_tidak_tampilkan_sandi(admin):
    data = _form(admin)
    _, isi_awal, _ = _kirim(admin, data)
    sandi = _sandi_awal(isi_awal)

    kode, isi, _ = _kirim(admin, data)

    assert POLA_SANDI_AWAL.search(isi) is None and sandi not in isi
    assert sum(1 for akun in auth.muat_akun() if akun["pengguna"] == ALIAS) == 1
    assert auth.periksa_peran(ALIAS, sandi, "guru")


@pytest.mark.parametrize("reauth", [None, "sandi-salah-000"])
def test_reauth_hilang_atau_salah_ditolak_tanpa_akun_dan_tanpa_sandi(admin, reauth):
    data = _form(admin)
    if reauth is None:
        del data["reauth"]
    else:
        data["reauth"] = reauth

    kode, isi, _ = _kirim(admin, data)

    assert kode == 403
    assert auth.cari_akun(ALIAS) is None
    assert POLA_SANDI_AWAL.search(isi) is None


def test_field_sandi_baru_dari_form_diabaikan(admin):
    data = {**_form(admin), "sandi_baru": KIRIMAN_ADMIN}

    kode, isi, _ = _kirim(admin, data)

    assert kode == 200
    sandi = _sandi_awal(isi)
    assert sandi != KIRIMAN_ADMIN
    assert not auth.periksa_peran(ALIAS, KIRIMAN_ADMIN, "guru")
    assert auth.periksa_peran(ALIAS, sandi, "guru")


def _hash_csp(skrip: str) -> str:
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(skrip.encode()).digest()).decode()


def test_sandi_awal_tampil_sebagai_popup_dengan_skrip_berhash_csp(admin):
    # Arrange: pop-up (15 Des 2026) menggantikan halaman "Akses baru" dengan kolom password tersamar.
    skrip = SKRIP_MATA_SANDI + admin_pages.SKRIP_KONFIRMASI_LOGIN + admin_akses_dialog.SKRIP_DIALOG_AKSES

    # Act
    _, isi, headers = _kirim(admin, _form(admin))

    # Assert
    assert "<script>" + skrip + "</script>" in isi
    assert _hash_csp(skrip) in headers.get("Content-Security-Policy", "")
    assert '<dialog class="admin-dialog-akses" id="dialog-akses" open' in isi
    assert re.search(r'<input class="admin-akses-sandi"[^>]*type="text"[^>]*readonly', isi)
    assert 'type="password" readonly' not in isi
    assert "Salin sandi" in isi and "Salin pesan untuk guru" in isi and "Sudah saya simpan" in isi
    assert "onclick" not in isi and "wa.me" not in isi


def test_reauth_salah_merender_ulang_form_dengan_isian_dan_pesan_jelas(admin):
    # Arrange
    data = {**_form(admin), "reauth": "sandi-admin-salah-789", "wa": "081234567890"}

    # Act
    kode, isi, headers = _kirim(admin, data)

    # Assert: tetap di form (403), isian dibawa, sandi admin tidak dipantulkan, tanpa akun/sandi.
    assert kode == 403
    assert admin_http.PESAN_REAUTH_SALAH in isi
    assert 'name="alias"' in isi and 'value="%s"' % ALIAS in isi and 'value="081234567890"' in isi
    assert "sandi-admin-salah-789" not in isi
    assert "Form kedaluwarsa atau tidak sah" not in isi
    assert auth.cari_akun(ALIAS) is None and POLA_SANDI_AWAL.search(isi) is None
    assert headers.get("Cache-Control") == "no-store"


def test_reauth_dikunci_menyebut_kunci_bukan_sandi_salah(admin):
    # Arrange: kunci reauth admin lewat BATAS_GAGAL kali sandi salah.
    import laju_masuk
    for _ in range(laju_masuk.BATAS_GAGAL):
        _kirim(admin, {**_form(admin), "reauth": "sandi-admin-salah-789"})

    # Act: sandi BENAR selama terkunci.
    kode, isi, _ = _kirim(admin, _form(admin))

    # Assert
    assert kode == 403
    assert admin_http.PESAN_REAUTH_DIBLOKIR in isi and admin_http.PESAN_REAUTH_SALAH not in isi
    assert 'value="%s"' % ALIAS in isi
    assert auth.cari_akun(ALIAS) is None and POLA_SANDI_AWAL.search(isi) is None


def test_reauth_salah_lalu_kirim_ulang_dari_form_baru_berhasil(admin):
    # Arrange
    _, ditolak, _ = _kirim(admin, {**_form(admin), "reauth": "sandi-admin-salah-789"})
    ulang = {"aksi": "account_teacher_create", "csrf": _hidden(ditolak, "csrf"),
             "tinjauan": _hidden(ditolak, "tinjauan"), "alias": ALIAS, "reauth": SANDI_ADMIN}

    # Act
    kode, isi, _ = _kirim(admin, ulang)

    # Assert
    assert kode == 200
    assert auth.periksa_peran(ALIAS, _sandi_awal(isi), "guru")


def test_csrf_salah_tetap_halaman_galat_umum_tanpa_form_baru(admin):
    # Arrange
    data = {**_form(admin), "csrf": "csrf-palsu"}

    # Act
    kode, isi, _ = _kirim(admin, data)

    # Assert: hanya sandi admin salah yang dirender ulang; CSRF tidak mendapat token baru.
    assert kode == 403
    assert 'name="tinjauan"' not in isi and admin_http.PESAN_REAUTH_SALAH not in isi
    assert auth.cari_akun(ALIAS) is None

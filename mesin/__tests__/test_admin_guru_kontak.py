"""Fase 0b: Nomor WhatsApp guru di admin (daftar, detail, sunting + jurnal audit) dan tampilan mandiri di Panel Guru."""
from __future__ import annotations

import pytest

import admin_guru_kontak_http
import admin_registration as reg
import admin_store
import auth
import database
import guru_kontak_jurnal
import guru_panel_http
import kontak_akun
import schema_contact
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: F401

ORIGIN = {"Sec-Fetch-Site": "same-origin"}
GURU_BARU = "bu-kontak"
GURU_LAIN = "pak-kontak-lain"


def _id(nama: str) -> str:
    return auth.cari_akun(nama)["id_akun"]


@pytest.fixture()
def guru_siap(server, tmp_path, monkeypatch):
    monkeypatch.setenv(guru_kontak_jurnal.ENV_BERKAS_DB, str(tmp_path / "guru-kontak-jurnal.db"))
    reg.daftar_publik(
        admin_store.BAWAAN, auth.BERKAS_SANDI, database.BAWAAN,
        operasi_id="op-" + "c" * 28, alias=GURU_BARU, sandi="sandi-guru-kontak-1",
        token_form="d" * 64, sekarang=1_800_000_000,
    )
    auth.tambah_akun(GURU_LAIN, "sandi-guru-lain-123", "guru")
    return server


def _post_kontak(server, cookie, data):
    return _minta(server, admin_guru_kontak_http.RUTE, cookie=cookie, data=data,
                  headers={"Origin": server.alamat, **ORIGIN})


def test_daftar_dan_detail_menampilkan_kolom_wa(guru_siap):
    token = _login(guru_siap, "Admin-C", SANDI_ADMIN)
    kode, isi, _ = _minta(guru_siap, "/admin?section=guru", cookie=token)
    # P12: kolom WA di daftar diganti kartu "Kontak & ruang kelas" di detail guru.
    assert kode == 200 and "Daftar guru" in isi
    assert "Nomor WA" not in isi

    kode, detail, _ = _minta(guru_siap, "/admin?section=guru&id=" + _id(GURU_BARU), cookie=token)
    assert kode == 200 and "WhatsApp guru" in detail and 'action="/admin/guru/kontak"' in detail


def test_admin_sunting_dan_hapus_wa_tercatat_di_jurnal_tanpa_nomor(guru_siap):
    token = _login(guru_siap, "Admin-C", SANDI_ADMIN)
    _, detail, _ = _minta(guru_siap, "/admin?section=guru&id=" + _id(GURU_BARU), cookie=token)
    data = {
        "csrf": _hidden(detail, "csrf"),
        "tinjauan": _hidden(detail, "tinjauan"),
        "wa": "081234567890",
        "reauth": SANDI_ADMIN,
    }
    kode, _, hdr = _post_kontak(guru_siap, token, data)
    assert kode == 303
    assert "081234567890" not in hdr["Location"] and "6281234567890" not in hdr["Location"]
    assert "pesan=kontak" in hdr["Location"]

    with guru_siap.buka() as kon:
        baris = kontak_akun.ambil(kon, _id(GURU_BARU))
        assert baris is not None and baris["wa"] == "6281234567890"

    jurnal = guru_kontak_jurnal.daftar(id_akun=_id(GURU_BARU))
    assert len(jurnal) == 1 and jurnal[0].aksi == "ubah" and jurnal[0].id_akun == _id(GURU_BARU)

    _, detail2, _ = _minta(guru_siap, "/admin?section=guru&id=" + _id(GURU_BARU), cookie=token)
    assert "6281234567890" in detail2
    kode, _, _ = _post_kontak(guru_siap, token, {
        "csrf": _hidden(detail2, "csrf"),
        "tinjauan": _hidden(detail2, "tinjauan"),
        "wa": "",
        "reauth": SANDI_ADMIN,
    })
    assert kode == 303
    with guru_siap.buka() as kon:
        assert kontak_akun.ambil(kon, _id(GURU_BARU)) is None
    assert guru_kontak_jurnal.daftar(id_akun=_id(GURU_BARU))[0].aksi == "hapus"


def test_tolak_nomor_tidak_sah_dan_non_admin_404_identik(guru_siap):
    token = _login(guru_siap, "Admin-C", SANDI_ADMIN)
    _, detail, _ = _minta(guru_siap, "/admin?section=guru&id=" + _id(GURU_BARU), cookie=token)
    kode, isi, _ = _post_kontak(guru_siap, token, {
        "csrf": _hidden(detail, "csrf"),
        "tinjauan": _hidden(detail, "tinjauan"),
        "wa": "12345-bukan-wa",
        "reauth": SANDI_ADMIN,
    })
    assert kode == 400 and "12345-bukan-wa" not in isi

    acuan = _minta(guru_siap, "/admin/tidak-ada", data={})
    guru_cookie = _login(guru_siap, GURU_BARU, "sandi-guru-kontak-1")
    kode_g, isi_g, _ = _post_kontak(guru_siap, guru_cookie, {"wa": "081234567890"})
    assert (kode_g, isi_g) == acuan[:2]


def test_panel_guru_hanya_menampilkan_wa_sendiri(guru_siap, monkeypatch):
    # Sejak P8c (v1 pensiun) nomor WA guru tampil di Akun Panel Guru v2 (/akun), bukan di beranda /guru.
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    with guru_siap.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(schema_contact.SKEMA_KONTAK_AKUN)
        kontak_akun.simpan(kon, _id(GURU_BARU), "628111222333", "2026-12-01T10:00:00")
        kontak_akun.simpan(kon, _id(GURU_LAIN), "628999888777", "2026-12-01T10:00:00")
        kon.commit()

    cookie_baru = _login(guru_siap, GURU_BARU, "sandi-guru-kontak-1")
    kode, isi, _ = _minta(guru_siap, "/akun", cookie=cookie_baru)
    assert kode == 200
    assert "628111222333" in isi
    assert "628999888777" not in isi


def test_mutation_guard_non_admin_di_kontak_http(guru_siap, monkeypatch):
    """Mutation test: bila guard _principal_admin dimatikan, non-admin tidak ditolak 404."""
    guru_cookie = _login(guru_siap, GURU_BARU, "sandi-guru-kontak-1")
    acuan = _minta(guru_siap, "/admin/tidak-ada", data={})
    kode_asli, isi_asli, _ = _post_kontak(guru_siap, guru_cookie, {"wa": "081234567890"})
    assert (kode_asli, isi_asli) == acuan[:2]

    # Simulasikan guard dimatikan: _principal_admin mengembalikan principal guru
    import admin_http
    monkeypatch.setattr(admin_http, "_principal_admin", lambda penangan: penangan._principal())
    kode_mutan, _, _ = _post_kontak(guru_siap, guru_cookie, {"wa": "081234567890"})
    assert kode_mutan != 404

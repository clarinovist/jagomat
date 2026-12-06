"""Penghargaan "Guru bintang" (keputusan Pemilik 7 Des 2026): admin memberi ke Guru terbaik bulan berjalan, guru
melihat lencananya di Panel Guru. Data SINTETIS. Peringkat tetap dihitung server lewat pembaca metrik palsu yang sama
dengan test_bintang_guru_http (hanya pembaca metrik yang dipalsukan; hitungan peringkat tidak)."""
from __future__ import annotations

import pytest

import admin_guru_penghargaan_http as PH
import admin_http
import admin_security
import auth
import guru_panel_http
import guru_status
import pesanan_alur as alur
from test_admin_guru_rumah import MANDIRI, RUTE, _id, siap  # noqa: F401
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: F401
from test_bintang_guru_http import SANDI, _kartu, guru_bintang  # noqa: F401

ADMIN = "Admin-C"
GURU_TERBAIK = "bintang-a"  # peringkat 1 Desember (PENUH, nama menaik)
GURU_PERINGKAT_DUA = "bintang-d"  # skor sama dengan peringkat 1: hanya urutan yang membedakan
WAKTU = "2026-12-07T03:00:00"  # 10.00 WIB, Desember 2026
JUDUL = "Guru bintang Desember"
ORIGIN = {"Sec-Fetch-Site": "same-origin"}
COPY_BUKAN_TERBAIK = "hanya bisa diberikan kepada Guru terbaik"


@pytest.fixture()
def waktu_tetap(monkeypatch):
    monkeypatch.setattr(alur, "waktu_sekarang", lambda: WAKTU)


@pytest.fixture()
def panel_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def _id_guru(nama):
    return auth.cari_akun(nama)["id_akun"]


def _daftar(server, token):
    kode, isi, _ = _minta(server, RUTE, cookie=token)
    assert kode == 200
    return isi


def _tanda_form(isi):
    """Csrf dan tinjauan dari form yang dirender kartu Guru terbaik (bukan dibuat di tes)."""
    kartu = _kartu(isi)
    return {"csrf": _hidden(kartu, "csrf"), "tinjauan": _hidden(kartu, "tinjauan"), "reauth": SANDI_ADMIN}


def _tanda_untuk(token, nama):
    """Tanda bertanda tangan untuk guru mana pun, dibuat dari sesi admin (dipakai untuk menguji penolakan server)."""
    akun = auth.cari_akun(ADMIN)
    target = auth.cari_akun(nama)
    return {
        "csrf": admin_http._csrf(akun, token),
        "tinjauan": admin_security.buat_tinjauan(akun, token, PH.AKSI_PENGHARGAAN, {
            "target_id": target["id_akun"], "target_revisi": auth.revisi_auth(target),
            "target_peran": "guru", "section": "guru"}),
        "reauth": SANDI_ADMIN,
    }


def _kirim(server, cookie, data):
    return _minta(server, PH.RUTE, cookie=cookie, data=data, headers=ORIGIN)


def _jumlah_penghargaan(server):
    with server.buka() as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='guru_penghargaan'").fetchone()
        return kon.execute("SELECT COUNT(*) FROM guru_penghargaan").fetchone()[0] if ada else 0


def test_admin_beri_penghargaan_lalu_guru_terbaik_melihat_lencana(guru_bintang, waktu_tetap, panel_hidup):
    # Arrange
    token = _login(guru_bintang, ADMIN, SANDI_ADMIN)
    isi = _daftar(guru_bintang, token)
    assert "Beri penghargaan" in _kartu(isi) and "Penghargaan sudah diberikan" not in _kartu(isi)

    # Act
    kode, _, hdr = _kirim(guru_bintang, token, _tanda_form(isi))

    # Assert
    assert kode == 303 and "pesan=penghargaan" in hdr["Location"]
    with guru_bintang.buka() as kon:
        baris = kon.execute("SELECT guru_id, bulan, judul FROM guru_penghargaan").fetchall()
    assert [tuple(b) for b in baris] == [(_id_guru(GURU_TERBAIK), "2026-12", JUDUL)]
    sesudah = _daftar(guru_bintang, token)
    assert "Penghargaan sudah diberikan" in _kartu(sesudah) and "Beri penghargaan" not in _kartu(sesudah)
    _, banner, _ = _minta(guru_bintang, RUTE + "&pesan=penghargaan", cookie=token)
    assert "Penghargaan dicatat." in banner and JUDUL in banner

    guru = _login(guru_bintang, GURU_TERBAIK, SANDI)
    kode, panel, _ = _minta(guru_bintang, "/guru", cookie=guru)
    assert kode == 200 and JUDUL in panel and "★" not in panel


def test_beri_penghargaan_dua_kali_tetap_satu_baris(guru_bintang, waktu_tetap):
    token = _login(guru_bintang, ADMIN, SANDI_ADMIN)
    assert _kirim(guru_bintang, token, _tanda_untuk(token, GURU_TERBAIK))[0] == 303

    kode, _, _ = _kirim(guru_bintang, token, _tanda_untuk(token, GURU_TERBAIK))

    assert kode == 303
    assert _jumlah_penghargaan(guru_bintang) == 1
    with guru_bintang.buka() as kon:
        assert kon.execute("SELECT judul FROM guru_penghargaan").fetchone()[0] == JUDUL


def test_guru_biasa_mendapat_404_identik_tanpa_tulis(guru_bintang, waktu_tetap):
    token_admin = _login(guru_bintang, ADMIN, SANDI_ADMIN)
    token_guru = _login(guru_bintang, GURU_TERBAIK, SANDI)
    acuan = _minta(guru_bintang, "/admin/tidak-ada", data={})

    kode, isi, _ = _kirim(guru_bintang, token_guru, _tanda_untuk(token_admin, GURU_TERBAIK))

    assert (kode, isi) == acuan[:2]
    assert _jumlah_penghargaan(guru_bintang) == 0


@pytest.mark.parametrize("nama", [GURU_PERINGKAT_DUA, "bintang-b", "bintang-e"])
def test_target_bukan_guru_terbaik_ditolak_tanpa_tulis(guru_bintang, waktu_tetap, nama):
    token = _login(guru_bintang, ADMIN, SANDI_ADMIN)

    kode, isi, _ = _kirim(guru_bintang, token, _tanda_untuk(token, nama))

    assert kode == 400 and COPY_BUKAN_TERBAIK in isi
    assert _jumlah_penghargaan(guru_bintang) == 0


def test_tanpa_guru_terbaik_bulan_ini_ditolak_tanpa_tulis(siap, waktu_tetap):
    token = _login(siap, ADMIN, SANDI_ADMIN)

    kode, isi, _ = _kirim(siap, token, _tanda_untuk(token, MANDIRI))

    assert kode == 400 and COPY_BUKAN_TERBAIK in isi
    assert _jumlah_penghargaan(siap) == 0


def test_guru_terbaik_yang_nonaktif_ditolak_tanpa_tulis(guru_bintang, waktu_tetap):
    akun = auth.cari_akun(GURU_TERBAIK)
    guru_status.nonaktifkan(akun["id_akun"], auth.revisi_auth(akun), _id(ADMIN), 1_800_000_000)
    token = _login(guru_bintang, ADMIN, SANDI_ADMIN)

    kode, _, _ = _kirim(guru_bintang, token, _tanda_untuk(token, GURU_TERBAIK))

    assert kode == 400
    assert _jumlah_penghargaan(guru_bintang) == 0


def test_guru_lain_tidak_melihat_lencana_penerima(guru_bintang, waktu_tetap, panel_hidup):
    token = _login(guru_bintang, ADMIN, SANDI_ADMIN)
    assert _kirim(guru_bintang, token, _tanda_untuk(token, GURU_TERBAIK))[0] == 303

    lain = _login(guru_bintang, GURU_PERINGKAT_DUA, SANDI)
    kode, panel, _ = _minta(guru_bintang, "/guru", cookie=lain)

    assert kode == 200 and JUDUL not in panel and "Guru bintang" not in panel


def test_mutation_guard_non_admin_di_penghargaan_http(guru_bintang, waktu_tetap, monkeypatch):
    """Mutation test: bila guard _principal_admin dimatikan, guru tidak lagi ditolak 404 identik di rute ini."""
    token_admin = _login(guru_bintang, ADMIN, SANDI_ADMIN)
    token_guru = _login(guru_bintang, GURU_TERBAIK, SANDI)
    acuan = _minta(guru_bintang, "/admin/tidak-ada", data={})
    kode_asli, isi_asli, _ = _kirim(guru_bintang, token_guru, _tanda_untuk(token_admin, GURU_TERBAIK))
    assert (kode_asli, isi_asli) == acuan[:2]

    monkeypatch.setattr(admin_http, "_principal_admin", lambda penangan: penangan._principal())
    kode_mutan, _, _ = _kirim(guru_bintang, token_guru, _tanda_untuk(token_admin, GURU_TERBAIK))

    assert kode_mutan != 404
    assert _jumlah_penghargaan(guru_bintang) == 0

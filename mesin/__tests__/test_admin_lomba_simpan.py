"""Simpan dan aktifkan (E3) dan penjagaan event arsip lewat HTTP nyata. Data sintetis; tanpa data anak nyata.

Aturan yang diuji: satu POST menyimpan isian dan status bersama; isian salah, token salah, atau tujuan tak dikenal
= 4xx tanpa tulis; event arsip tidak bisa disimpan lewat form (409 tanpa tulis).
"""
from __future__ import annotations

import pytest

import contest_event as CE
from cek_http_kit import server  # noqa: F401
from test_admin_lomba import (  # noqa: F401
    ID_CORE, ID_LAIN, RUTE, TOKEN_RUSAK, _baris, _cookie_admin, _cookie_guru, _get, _isian, _jumlah, _post,
    _tambah_event, _token_form, _token_ubah)

ID_BARU_AKTIF = "uji_lomba_aktif"
PESAN_ARSIP = "tidak bisa diubah"


def _token_baru(server, cookie):
    return _token_form(_get(server, f"%s/baru" % RUTE, cookie)[1], f"{RUTE}/baru")


# --- simpan dan aktifkan event yang ada ----------------------------------------------------------

def test_simpan_dan_aktifkan_event_draf_menyimpan_isian_dan_status_dalam_satu_tulis(server):
    # Arrange
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    token = _token_ubah(server, cookie, ID_LAIN)

    # Act
    kode, _isi, tajuk = _post(server, f"{RUTE}/{ID_LAIN}", cookie,
                              _isian(token=token, tujuan="aktif", nama="Lomba Aktif Uji"))

    # Assert
    assert kode == 303
    assert tajuk["Location"] == f"{RUTE}/{ID_LAIN}?hasil=tersimpan_aktif"
    baris = _baris(server, ID_LAIN)
    assert baris["status"] == "aktif"
    assert baris["nama"] == "Lomba Aktif Uji"
    with server.buka() as kon:
        assert CE.aktif(kon, ID_LAIN) is True


def test_simpan_sebagai_draf_tanpa_tujuan_tidak_mengubah_status(server):
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    token = _token_ubah(server, cookie, ID_LAIN)

    kode, _isi, tajuk = _post(server, f"{RUTE}/{ID_LAIN}", cookie, _isian(token=token, nama="Draf Diubah"))

    assert kode == 303
    assert tajuk["Location"] == f"{RUTE}/{ID_LAIN}?hasil=tersimpan"
    baris = _baris(server, ID_LAIN)
    assert baris["status"] == "draf"
    assert baris["nama"] == "Draf Diubah"


def test_simpan_perubahan_event_aktif_tetap_aktif(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie, _isian(token=token, nama="Aktif Diubah"))

    assert kode == 303
    assert _baris(server, ID_CORE)["status"] == "aktif"


def test_simpan_dan_aktifkan_dengan_isian_salah_tidak_menyimpan_apa_pun(server):
    # Arrange
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    token = _token_ubah(server, cookie, ID_LAIN)
    sebelum = _baris(server, ID_LAIN)

    # Act
    kode, isi, _tajuk = _post(server, f"{RUTE}/{ID_LAIN}", cookie,
                              _isian(token=token, tujuan="aktif", nama="", durasi_latihan_menit="4"))

    # Assert
    assert kode == 400
    assert "Tidak ada yang diubah" in isi
    assert _baris(server, ID_LAIN) == sebelum


def test_simpan_dan_aktifkan_dengan_token_salah_403_tanpa_tulis(server):
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    sebelum = _baris(server, ID_LAIN)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_LAIN}", cookie,
                               _isian(token=TOKEN_RUSAK, tujuan="aktif", nama="Diubah Tanpa Token"))

    assert kode == 403
    assert _baris(server, ID_LAIN) == sebelum


@pytest.mark.parametrize("tujuan", ["arsip", "draf", "hapus", ""])
def test_tujuan_selain_aktif_ditolak_400_tanpa_tulis(server, tujuan):
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    token = _token_ubah(server, cookie, ID_LAIN)
    sebelum = _baris(server, ID_LAIN)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_LAIN}", cookie,
                               _isian(token=token, tujuan=tujuan, nama="Diubah Tujuan"))

    assert kode == 400
    assert _baris(server, ID_LAIN) == sebelum


# --- buat sekaligus diaktifkan -------------------------------------------------------------------

def test_buat_dan_aktifkan_langsung_membuat_event_aktif(server):
    # Arrange
    cookie = _cookie_admin(server)
    token = _token_baru(server, cookie)

    # Act
    kode, _isi, tajuk = _post(server, f"{RUTE}/baru", cookie,
                              _isian(token=token, id=ID_BARU_AKTIF, tujuan="aktif"))

    # Assert
    assert kode == 303
    assert tajuk["Location"] == f"{RUTE}/{ID_BARU_AKTIF}?hasil=dibuat_aktif"
    assert _baris(server, ID_BARU_AKTIF)["status"] == "aktif"
    with server.buka() as kon:
        assert CE.aktif(kon, ID_BARU_AKTIF) is True


def test_buat_dan_aktifkan_dengan_isian_salah_tidak_membuat_baris(server):
    cookie = _cookie_admin(server)
    token = _token_baru(server, cookie)
    sebelum = _jumlah(server)

    kode, isi, _tajuk = _post(server, f"{RUTE}/baru", cookie,
                              _isian(token=token, id="Uji Lomba", tujuan="aktif"))

    assert kode == 400
    assert "Tidak ada yang diubah" in isi
    assert _jumlah(server) == sebelum


def test_buat_dengan_tujuan_tak_dikenal_ditolak_400_tanpa_tulis(server):
    cookie = _cookie_admin(server)
    token = _token_baru(server, cookie)
    sebelum = _jumlah(server)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/baru", cookie,
                               _isian(token=token, id=ID_BARU_AKTIF, tujuan="arsip"))

    assert kode == 400
    assert _jumlah(server) == sebelum


# --- akses -----------------------------------------------------------------------------------------

def test_guru_tidak_bisa_simpan_dan_aktifkan_event(server):
    # Arrange
    cookie_guru = _cookie_guru(server)
    _tambah_event(server, ID_LAIN, "draf")
    sebelum = _baris(server, ID_LAIN)
    _kode_asing, isi_asing, _tajuk = _get(server, "/admin/tidak-ada", cookie_guru)

    # Act
    kode, isi, _tajuk = _post(server, f"{RUTE}/{ID_LAIN}", cookie_guru,
                              _isian(token=TOKEN_RUSAK, tujuan="aktif", nama="Diubah guru"))

    # Assert
    assert kode == 404
    assert isi == isi_asing
    assert _baris(server, ID_LAIN) == sebelum


# --- penjagaan arsip -------------------------------------------------------------------------------

@pytest.mark.parametrize("tujuan", [None, "aktif"])
def test_arsip_tidak_bisa_disimpan_lewat_form_409_tanpa_tulis(server, tujuan):
    """Token diambil saat event masih draf; status lalu diubah ke arsip di DB dan form dikirim (stale form)."""
    # Arrange
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    token = _token_ubah(server, cookie, ID_LAIN)
    with server.buka() as kon:
        kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (ID_LAIN,))
    sebelum = _baris(server, ID_LAIN)
    data = _isian(token=token, nama="Diubah Arsip")
    if tujuan is not None:
        data["tujuan"] = tujuan

    # Act
    kode, isi, _tajuk = _post(server, f"{RUTE}/{ID_LAIN}", cookie, data)

    # Assert
    assert kode == 409
    assert PESAN_ARSIP in isi
    assert _baris(server, ID_LAIN) == sebelum


def test_ubah_event_tidak_menulis_event_yang_diarsip_setelah_dibaca(server):
    """Balapan dua admin: event diarsip setelah baris dibaca handler; UPDATE sendiri menolak arsip (tanpa tulis)."""
    import admin_lomba_store as store

    _tambah_event(server, ID_LAIN, "draf")
    with server.buka() as kon:
        kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (ID_LAIN,))
    sebelum = _baris(server, ID_LAIN)
    nilai = store.periksa_isian(_isian(nama="Balapan Arsip"), dengan_id=False)

    tertulis = store.ubah_event(ID_LAIN, nilai, "admin_uji", 1_800_000_000, "aktif")

    assert tertulis is False
    assert _baris(server, ID_LAIN) == sebelum

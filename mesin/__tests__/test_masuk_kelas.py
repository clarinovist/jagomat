"""Ruang Anak les 1b: tombol Masuk kelas (jendela 10 menit, redirect server) dan ruang tetap guru Private (sintetis)."""
from __future__ import annotations

import contextlib
import re
import sqlite3

import pytest

import admin_http
import admin_security
import admin_store
import auth
import guru_tugas_aturan as aturan
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_putusan
import kelas_store
import masuk_kelas
import ruang_guru
import schema_jadwal
from admin_pesanan_kit import login_admin, minta_admin
from bukti_kit import JPEG, PNG
from cek_http_kit import AKUN_ADMIN
from kelas_http_kit import (ADMIN, AWAL, bukti_terakhir, buat_dan_unggah, buat_murid, jam, kidup,  # noqa: F401
                            kmati, minta_mentah, server)

GURU_A = "pengajar-alfa"
SANDI_GURU = "sandi-guru-masuk-sintetis-123"
TANGGAL = "2026-11-24"                  # 09.00 WIB = 02.00 UTC; AWAL = 23 Nov 03.00 UTC
MAJU_SEBELUM_JENDELA = 22.5             # 01.30 UTC: 30 menit sebelum mulai
MAJU_DALAM_JENDELA = 22.8667            # +-01.52 UTC: 8 menit sebelum mulai
MAJU_LEWAT = 26.0                       # 05.00 UTC: pertemuan pertama selesai, berikutnya belum buka
TAUTAN_MINI = "https://us02web.zoom.us/j/1234567890?pwd=sintetis"
TAUTAN_PRIVAT = "https://meet.google.com/abc-defg-hij"
MASUK = "/murid/kelas/masuk"


@pytest.fixture(autouse=True)
def berkas_private(tmp_path, monkeypatch):
    monkeypatch.setenv(dsr.ENV_BERKAS_DB, str(tmp_path / "jadwal-private.db"))


@pytest.fixture()
def gerbang(monkeypatch):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)


@pytest.fixture()
def siap(kidup):  # noqa: F811
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    kidup.b = buat_murid(kidup, "murid-b", "Anak Beta")
    return kidup


def _guru(pengguna=GURU_A) -> str:
    auth.tambah_akun(pengguna, SANDI_GURU, "guru")
    return auth.cari_akun(pengguna)["id_akun"]


def _aktifkan(server_, murid, kode, isi):
    order_id = buat_dan_unggah(server_, murid, kode, isi)
    with kelas_store.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelas_putusan.setujui(kon, order_id, ADMIN, AWAL, bukti_dilihat=bukti_terakhir(order_id))
    return order_id


def _mini(siap, murid, guru_id, lokasi=TAUTAN_MINI):
    order_id = _aktifkan(siap, murid, "mini", JPEG)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kid = js.buat_kelompok(kon, ADMIN, nama="Mini A", lokasi=lokasi, guru_id=guru_id, kuota=5,
                               tanggal=TANGGAL, jam="09:00", sekarang=AWAL)
        js.tempatkan(kon, ADMIN, order_id, kelompok_id=kid, sekarang=AWAL)
    return order_id


def _privat(siap, murid, guru_id):
    order_id = _aktifkan(siap, murid, "private", PNG)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        js.tempatkan(kon, ADMIN, order_id, guru_id=guru_id, tanggal=TANGGAL, jam="09:00", sekarang=AWAL)
    return order_id


def _minta(siap, murid, jalur):
    return minta_mentah(siap, jalur, murid.akun)


def _lokasi(tajuk) -> str:
    return {k.lower(): v for k, v in tajuk.items()}.get("location", "")


# --- jendela waktu (murni) ---------------------------------------------------------------------

def test_jendela_buka_sepuluh_menit_sebelum_sampai_selesai():
    mulai = "2026-11-24T02:00:00"
    assert masuk_kelas.keadaan(mulai, 90, "2026-11-24T01:49:59").status == masuk_kelas.STATUS_BELUM
    buka = masuk_kelas.keadaan(mulai, 90, "2026-11-24T01:50:00")
    assert buka.status == masuk_kelas.STATUS_BUKA and buka.menit_lagi == 10
    assert masuk_kelas.keadaan(mulai, 90, "2026-11-24T01:52:30").menit_lagi == 8
    berjalan = masuk_kelas.keadaan(mulai, 90, "2026-11-24T03:29:59")
    assert berjalan.status == masuk_kelas.STATUS_BUKA and berjalan.menit_lagi is None
    assert masuk_kelas.keadaan(mulai, 90, "2026-11-24T03:30:00").status == masuk_kelas.STATUS_BELUM
    assert masuk_kelas.keadaan(mulai, 90, "2026-11-24T01:00:00").buka_pada == "2026-11-24T01:50:00"


# --- ruang guru (penyimpanan) ------------------------------------------------------------------

def test_ruang_guru_simpan_baca_kosongkan_dan_tolak_tautan_asing(tmp_path):
    guru = "akun_" + "a" * 32
    assert ruang_guru.tautan_guru(guru) is None and not (tmp_path / "jadwal-private.db").exists()
    ruang_guru.simpan(guru, "  " + TAUTAN_PRIVAT + " ", oleh="admin_sintetis", kini="2026-11-23T03:00:00")
    assert ruang_guru.tautan_guru(guru) == TAUTAN_PRIVAT
    assert ruang_guru.semua([guru, "akun_" + "b" * 32]) == {guru: TAUTAN_PRIVAT, "akun_" + "b" * 32: None}
    with pytest.raises(ValueError):
        ruang_guru.simpan(guru, "https://contoh.com/rapat", oleh="admin_sintetis", kini="2026-11-23T03:00:00")
    with pytest.raises(ValueError):
        ruang_guru.simpan(guru, "javascript:alert(1)", oleh="admin_sintetis", kini="2026-11-23T03:00:00")
    assert ruang_guru.tautan_guru(guru) == TAUTAN_PRIVAT
    ruang_guru.simpan(guru, "", oleh="admin_sintetis", kini="2026-11-23T04:00:00")
    assert ruang_guru.tautan_guru(guru) is None


def test_ruang_guru_append_only(tmp_path):
    guru = "akun_" + "a" * 32
    ruang_guru.simpan(guru, TAUTAN_PRIVAT, oleh="admin_sintetis", kini="2026-11-23T03:00:00")
    with contextlib.closing(sqlite3.connect(tmp_path / "jadwal-private.db")) as kon:
        for sql in ("UPDATE ruang_guru SET tautan='x'", "DELETE FROM ruang_guru"):
            with pytest.raises(sqlite3.DatabaseError):
                kon.execute(sql)


# --- HTTP murid --------------------------------------------------------------------------------

def test_gerbang_mati_masuk_404_identik_dan_kartu_lama(siap, jam, monkeypatch):  # noqa: F811
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", False)
    _mini(siap, siap.a, _guru())
    jam.maju_jam(MAJU_DALAM_JENDELA)
    acuan = _minta(siap, siap.a, "/murid/tidak-ada")
    kode, isi, _ = _minta(siap, siap.a, MASUK)
    assert (kode, isi) == (404, acuan[1])
    beranda = _minta(siap, siap.a, "/murid")[1]
    assert "Sesi berikutnya" in beranda and MASUK not in beranda


def test_sebelum_jendela_tombol_mati_tanpa_tautan_dan_rute_netral(siap, jam, gerbang):  # noqa: F811
    _mini(siap, siap.a, _guru())
    jam.maju_jam(MAJU_SEBELUM_JENDELA)
    beranda = _minta(siap, siap.a, "/murid")[1]
    kode, isi, tajuk = _minta(siap, siap.a, MASUK)
    assert "Les berikutnya" in beranda and 'aria-disabled="true"' in beranda
    assert "Bisa ditekan mulai Selasa 08.50" in beranda
    assert f'href="{MASUK}"' not in beranda and "zoom.us" not in beranda
    assert kode == 200 and "Kelas belum bisa dimasuki" in isi and "zoom.us" not in isi and not _lokasi(tajuk)


def test_dalam_jendela_mini_redirect_ke_tautan_kelompok(siap, jam, gerbang):  # noqa: F811
    _mini(siap, siap.a, _guru())
    jam.maju_jam(MAJU_DALAM_JENDELA)
    beranda = _minta(siap, siap.a, "/murid")[1]
    kode, _isi, tajuk = _minta(siap, siap.a, MASUK)
    assert f'href="{MASUK}"' in beranda and "Mulai 8 menit lagi" in beranda
    assert "zoom.us" not in beranda
    assert kode == 303 and _lokasi(tajuk) == TAUTAN_MINI
    assert {k.lower(): v for k, v in tajuk.items()}.get("cache-control") == "no-store"


def test_setelah_pertemuan_selesai_tidak_redirect(siap, jam, gerbang):  # noqa: F811
    _mini(siap, siap.a, _guru())
    jam.maju_jam(MAJU_LEWAT)
    kode, _isi, tajuk = _minta(siap, siap.a, MASUK)
    assert kode == 200 and not _lokasi(tajuk)


def test_private_memakai_ruang_guru_dan_tanpa_ruang_netral(siap, jam, gerbang):  # noqa: F811
    guru = _guru()
    _privat(siap, siap.a, guru)
    jam.maju_jam(MAJU_DALAM_JENDELA)
    kode, isi, tajuk = _minta(siap, siap.a, MASUK)
    beranda = _minta(siap, siap.a, "/murid")[1]
    assert kode == 200 and not _lokasi(tajuk) and "Tautan kelas belum disiapkan" in beranda
    ruang_guru.simpan(guru, TAUTAN_PRIVAT, oleh="admin_sintetis", kini=AWAL)
    kode, _isi, tajuk = _minta(siap, siap.a, MASUK)
    assert kode == 303 and _lokasi(tajuk) == TAUTAN_PRIVAT
    assert TAUTAN_PRIVAT not in _minta(siap, siap.a, "/murid")[1]


def test_anak_tanpa_paket_tidak_mendapat_tautan_anak_lain(siap, jam, gerbang):  # noqa: F811
    _mini(siap, siap.a, _guru())
    jam.maju_jam(MAJU_DALAM_JENDELA)
    kode, isi, tajuk = _minta(siap, siap.b, MASUK)
    assert kode == 200 and not _lokasi(tajuk) and "zoom.us" not in isi


def test_tautan_kelompok_rusak_tidak_diredirect(siap, jam, gerbang):  # noqa: F811
    order_id = _mini(siap, siap.a, _guru())
    with contextlib.closing(sqlite3.connect(admin_store.BAWAAN)) as kon:
        kon.execute("UPDATE jadwal_kelompok SET lokasi='https://evil.example/j/1' WHERE id IN "
                    "(SELECT kelompok_id FROM jadwal_penempatan WHERE order_id=?)", (order_id,))
        kon.commit()
    jam.maju_jam(MAJU_DALAM_JENDELA)
    kode, _isi, tajuk = _minta(siap, siap.a, MASUK)
    assert kode == 200 and not _lokasi(tajuk)


# --- halaman admin ruang guru ------------------------------------------------------------------

RUTE_ADMIN = "/admin/kelas/ruang-guru"


def _token_admin(cookie, guru_id):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {"csrf": admin_http._csrf(akun, cookie),
            "tinjauan": admin_security.buat_tinjauan(akun, cookie, "ruang_guru_ubah", {"target_id": guru_id})}


def test_admin_mengisi_dan_mengosongkan_ruang_guru(siap):
    guru = _guru()
    cookie = login_admin(siap)
    # P12: daftar ruang kelas pindah ke detail guru; alias GET lama dihapus (P2-F): 404 identik rute tak dikenal.
    acuan = minta_admin(siap, "/admin/tidak-ada-sama-sekali", cookie)
    kode, isi_lama, _ = minta_admin(siap, RUTE_ADMIN, cookie)
    assert kode == 404 and (kode, isi_lama) == (acuan[0], acuan[1])
    kode, isi, _ = minta_admin(siap, "/admin?section=guru&id=" + guru, cookie)
    assert kode == 200 and GURU_A in isi and "Belum diisi" in isi
    assert 'action="%s"' % RUTE_ADMIN in isi
    kode, _isi, tajuk = minta_admin(siap, RUTE_ADMIN, cookie, {**_token_admin(cookie, guru), "tautan": TAUTAN_PRIVAT})
    # Setelah simpan, kembali ke detail guru itu (bukan ke daftar Guru, dan bukan ke alias GET yang sudah dihapus).
    assert kode == 303 and tajuk["Location"] == "/admin?section=guru&id=%s&pesan=ruang" % guru
    assert ruang_guru.tautan_guru(guru) == TAUTAN_PRIVAT
    kode, _isi, _ = minta_admin(siap, RUTE_ADMIN, cookie, {**_token_admin(cookie, guru), "tautan": ""})
    assert kode == 303 and ruang_guru.tautan_guru(guru) is None


def test_admin_tautan_asing_400_dan_field_asing_ditolak_tanpa_tulis(siap):
    guru = _guru()
    cookie = login_admin(siap)
    kode, _isi, _ = minta_admin(siap, RUTE_ADMIN, cookie, {**_token_admin(cookie, guru), "tautan": "https://evil.example"})
    assert kode == 400
    kode, _isi, _ = minta_admin(siap, RUTE_ADMIN, cookie,
                                {**_token_admin(cookie, guru), "tautan": TAUTAN_PRIVAT, "guru_id": "akun_" + "c" * 32})
    assert kode == 400
    assert ruang_guru.tautan_guru(guru) is None


def test_admin_tanpa_csrf_ditolak_dan_bukan_admin_404(siap):
    guru = _guru()
    cookie = login_admin(siap)
    kode, _isi, _ = minta_admin(siap, RUTE_ADMIN, cookie, {"tautan": TAUTAN_PRIVAT})
    assert kode in (400, 403)
    assert ruang_guru.tautan_guru(guru) is None
    acuan = minta_mentah(siap, "/admin/tidak-ada-sama-sekali", siap.a.akun)
    kode, isi, _ = minta_mentah(siap, RUTE_ADMIN, siap.a.akun)
    assert (kode, isi) == (acuan[0], acuan[1])


def test_admin_guru_tidak_aktif_atau_tidak_ada_tanpa_tulis(siap, tmp_path):
    _guru()
    cookie = login_admin(siap)
    asing = "akun_" + "c" * 32
    kode, _isi, _ = minta_admin(siap, RUTE_ADMIN, cookie, {**_token_admin(cookie, asing), "tautan": TAUTAN_PRIVAT})
    assert kode == 404
    assert ruang_guru.tautan_guru(asing) is None and not (tmp_path / "jadwal-private.db").exists()

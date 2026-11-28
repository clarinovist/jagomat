"""B2: layar Terdaftar tersambung ke alur beli kelas (data sintetis lewat HTTP nyata).

- Sesudah pilih jadwal Mini berhasil: 303 ke `/murid/paket/terdaftar?kode=mini` HANYA bila syarat layar Terdaftar
  terpenuhi (order aktif dan berpenempatan); selain itu tetap `/murid/paket`. Pilihan yang sudah tersimpan tidak pernah
  dibatalkan oleh pilihan tujuan redirect.
- Kartu jadwal di `/murid/paket` menaut "Lihat ringkasan pendaftaran" hanya bila syarat yang sama terpenuhi, tirai PIN
  tidak menahan, dan kartu itu milik anak sesi. Galat baca tidak menggagalkan halaman.
"""
from __future__ import annotations

import sqlite3

import pytest

import admin_store
import jadwal_store as js
import kelas_murid_http
import kelas_pages as kp
import tirai_aksi
from bukti_kit import JPEG, PNG
from kelas_alur_kit import buat_guru, buat_kelompok, lunaskan, siapkan_jadwal, tempatkan_mini
from kelas_http_kit import (ADMIN, AWAL, M, baca_admin, buat_dan_unggah, buat_murid, jam, kidup,  # noqa: F401
                            kirim, kmati, minta_mentah, server, token)

TERDAFTAR_MINI = M + "/terdaftar?kode=mini"
TERDAFTAR_PRIVATE = M + "/terdaftar?kode=private"
TAUTAN_RINGKASAN = "Lihat ringkasan pendaftaran"
TANGGAL_PRIVAT, JAM_PRIVAT = "2026-11-24", "09:00"
JADWAL_CONTOH = {"lokasi": "Online",
                 "sesi": [{"ke": 1, "mulai": "2026-12-01T09:00:00", "menit": 60, "dibatalkan": False}]}


@pytest.fixture()
def siap(kidup):  # noqa: F811
    siapkan_jadwal()
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    kidup.b = buat_murid(kidup, "murid-b", "Anak Beta")
    return kidup


def _meledak(*_args, **_kwargs):
    raise sqlite3.OperationalError("uji galat baca")


def _lunas(server_, murid, kode: str, isi: bytes = JPEG) -> str:
    order_id = buat_dan_unggah(server_, murid, kode, isi)
    lunaskan(order_id)
    return order_id


def _mini_terpasang(server_, murid) -> None:
    order_id = _lunas(server_, murid, "mini")
    tempatkan_mini(order_id, buat_kelompok(buat_guru("pengajar-alfa")))


def _private_terpasang(server_, murid) -> None:
    order_id = _lunas(server_, murid, "private")
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        js.tempatkan(kon, ADMIN, order_id, guru_id=buat_guru("pengajar-privat"), tanggal=TANGGAL_PRIVAT,
                     jam=JAM_PRIVAT, sekarang=AWAL)


def _pilih(server_, murid, kelompok_id: str):
    return kirim(server_, M + "/jadwal", murid,
                 {"token": token(murid.akun, "jadwal_pilih:" + kelompok_id), "kelompok": kelompok_id})


def _jumlah_penempatan() -> int:
    return baca_admin("SELECT COUNT(*) AS n FROM jadwal_penempatan")[0]["n"]


def _halaman_paket(server_, murid) -> str:
    kode, isi, _ = minta_mentah(server_, M, murid.akun)
    assert kode == 200, kode
    return isi


def _punya_tautan(isi: str, tujuan: str) -> bool:
    return f'href="{tujuan}"' in isi


# --- redirect sesudah pilih jadwal Mini ----------------------------------------------------------

def test_pilih_mini_berhasil_arahkan_ke_terdaftar(siap):
    _lunas(siap, siap.a, "mini")
    kode, _, tajuk = _pilih(siap, siap.a, buat_kelompok(buat_guru("pengajar-alfa")))
    assert (kode, tajuk["Location"]) == (303, TERDAFTAR_MINI)
    assert _jumlah_penempatan() == 1


def test_pilih_mini_tanpa_syarat_terdaftar_tetap_ke_daftar_paket(siap, monkeypatch):
    _lunas(siap, siap.a, "mini")
    monkeypatch.setattr(kelas_murid_http, "_data_terdaftar", lambda *_a: None)
    kode, _, tajuk = _pilih(siap, siap.a, buat_kelompok(buat_guru("pengajar-alfa")))
    assert (kode, tajuk["Location"]) == (303, M)
    assert _jumlah_penempatan() == 1


def test_pilih_mini_galat_baca_terdaftar_tetap_tersimpan_dan_ke_daftar_paket(siap, monkeypatch):
    _lunas(siap, siap.a, "mini")
    monkeypatch.setattr(kelas_murid_http, "_data_terdaftar", _meledak)
    kode, _, tajuk = _pilih(siap, siap.a, buat_kelompok(buat_guru("pengajar-alfa")))
    assert (kode, tajuk["Location"]) == (303, M)
    assert _jumlah_penempatan() == 1


# --- tautan di kartu jadwal /murid/paket ---------------------------------------------------------

def test_kartu_jadwal_mini_menaut_terdaftar(siap):
    _mini_terpasang(siap, siap.a)
    isi = _halaman_paket(siap, siap.a)
    assert _punya_tautan(isi, TERDAFTAR_MINI) and TAUTAN_RINGKASAN in isi


def test_kartu_jadwal_private_menaut_terdaftar(siap):
    _private_terpasang(siap, siap.a)
    isi = _halaman_paket(siap, siap.a)
    assert _punya_tautan(isi, TERDAFTAR_PRIVATE) and TAUTAN_RINGKASAN in isi


def test_tautan_terdaftar_tidak_tampil_untuk_anak_lain(siap, jam):  # noqa: F811
    _mini_terpasang(siap, siap.a)
    jam.maju_jam(1)
    _lunas(siap, siap.b, "mini", PNG)
    isi = _halaman_paket(siap, siap.b)
    assert TAUTAN_RINGKASAN not in isi and not _punya_tautan(isi, TERDAFTAR_MINI)


def test_tautan_terdaftar_tidak_tampil_saat_tirai_tertutup(siap, monkeypatch):
    _mini_terpasang(siap, siap.a)
    monkeypatch.setattr(tirai_aksi, "tertutup", lambda *_a, **_k: True)
    isi = _halaman_paket(siap, siap.a)
    assert "Jadwal pertemuan" in isi and TAUTAN_RINGKASAN not in isi


def test_tautan_terdaftar_tidak_tampil_bila_syarat_terdaftar_tidak_terpenuhi(siap, monkeypatch):
    _mini_terpasang(siap, siap.a)
    monkeypatch.setattr(kelas_murid_http, "_data_terdaftar", lambda *_a: None)
    isi = _halaman_paket(siap, siap.a)
    assert "Jadwal pertemuan" in isi and TAUTAN_RINGKASAN not in isi


def test_galat_baca_terdaftar_gagal_diam_di_halaman_paket(siap, monkeypatch):
    _mini_terpasang(siap, siap.a)
    monkeypatch.setattr(kelas_murid_http, "_data_terdaftar", _meledak)
    isi = _halaman_paket(siap, siap.a)
    assert "Jadwal pertemuan" in isi and TAUTAN_RINGKASAN not in isi


# --- render murni kartu jadwal -------------------------------------------------------------------

def _render(kode_terdaftar, jadwal=JADWAL_CONTOH) -> str:
    return kp.halaman_pilih_paket([], [], lambda aksi: "t", jadwal=jadwal,
                                  kode_terdaftar=kode_terdaftar).decode()


def test_render_kartu_jadwal_menaut_terdaftar_bila_kode_diberikan():
    isi = _render("mini")
    assert _punya_tautan(isi, TERDAFTAR_MINI) and TAUTAN_RINGKASAN in isi


def test_render_kartu_jadwal_tanpa_kode_tanpa_tautan():
    isi = _render(None)
    assert "Jadwal pertemuan" in isi and TAUTAN_RINGKASAN not in isi


def test_render_kode_terdaftar_tanpa_jadwal_tanpa_tautan():
    isi = _render("mini", jadwal=None)
    assert TAUTAN_RINGKASAN not in isi


def test_render_kode_terdaftar_di_escape():
    isi = _render('"><b>x')
    assert "<b>x" not in isi and "&quot;&gt;&lt;b&gt;x" in isi

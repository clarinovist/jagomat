"""Guru efektif di izin, angka pekan guru, antrean jurnal, dan bintang (follow-up audit P5, G3/G4/G7/G8).

Sesudah ganti guru permanen, pertemuan terdampak izin adalah milik PEMEGANG (guru baru), bukan guru penempatan awal.
Data sepenuhnya sintetis (kit `test_guru_akses`); order "ganti" awalnya milik guru B.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

import admin_antrean_izin
import admin_antrean_jurnal as jurnal
import admin_guru_pekan as pekan
import admin_store
import bintang_guru_baca as bintang
import guru_izin
import guru_izin_aturan
import guru_pengganti
import guru_pengganti_tawar as gpt
import guru_pertemuan_aturan as aturan
import jadwal_store as js
import kelas_kit
import pengganti_cek
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_kit import db_kelas  # noqa: F401
from test_bintang_guru_baca import GURU_A, GURU_B, KINI as KINI_BINTANG, _akses, siap  # noqa: F401
from test_guru_akses import (KINI_AKTIF, LOGIN_C, LOGIN_D, TANGGAL_PRIVAT, _ganti_guru_permanen, _id_akun,
                             _pengganti_izin, _pertemuan_order, berkas_ekstra, dunia)  # noqa: F401

LOGIN_A = AKUN_A[0]
LOGIN_B = AKUN_B[0]
SEKARANG = datetime.strptime(KINI_AKTIF, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
SEKARANG_JURNAL = datetime(2026, 11, 27, tzinfo=timezone.utc).timestamp()
JUDUL_SESI = "Private · Pertemuan 1"


@pytest.fixture()
def izin_hidup(monkeypatch, tmp_path):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(gpt, "aktif", lambda: True)
    monkeypatch.setenv(gpt.ENV_BERKAS_DB, str(tmp_path / "guru-pengganti-uji.db"))


def _izin(login: str) -> int:
    nomor = guru_izin.ajukan(_id_akun(login), TANGGAL_PRIVAT, "alasan sintetis", kini=kelas_kit.KINI, hari_minimal=0)
    guru_izin.putus(nomor, guru_izin.PUTUSAN_SETUJU, oleh=_id_akun(AKUN_ADMIN[0]), kini=kelas_kit.KINI)
    return nomor


def _tetapkan(pertemuan_id: int, izin_id: int, login: str) -> None:
    guru_izin.tetapkan_pengganti(pertemuan_id, izin_id=izin_id, cara=guru_izin.CARA_PENGGANTI,
                                 guru_id=_id_akun(login), oleh=_id_akun(AKUN_ADMIN[0]), kini=KINI_AKTIF)


def _antrean() -> int:
    return admin_antrean_izin.jumlah_izin_tanpa_pengganti(SEKARANG)


def _angka_pekan(login: str) -> tuple:
    ringkas = pekan.baca(_id_akun(login), KINI_AKTIF)
    assert ringkas is not None
    return ringkas.izin_tanpa_pengganti, sum(1 for p in ringkas.pertemuan if p.butuh_pengganti)


def _halaman_pengganti(server) -> str:
    kode, isi, _ = minta_admin(server, "/admin/jadwal/pengganti", login_admin(server))
    assert kode == 200
    return isi.split("Sesi terdampak izin", 1)[1].split("</table>", 1)[0]


def _baris(login: str) -> str:
    return "<td>%s</td><td>%s</td>" % (JUDUL_SESI, login)


def _terdampak(pertemuan_id: int, izin_id: int) -> bool:
    try:
        pengganti_cek.item_terdampak(pertemuan_id, izin_id)
    except LookupError:
        return False
    return True


# --- G3 dan G4: izin guru pemegang -------------------------------------------------------------------------

def test_izin_guru_baru_muncul_di_semua_permukaan_lalu_hilang_sesudah_ada_pengganti(
        server, dunia, izin_hidup):  # noqa: F811
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    izin = _izin(LOGIN_C)
    assert _antrean() == 1
    assert _terdampak(pid, izin)
    assert _baris(LOGIN_C) in _halaman_pengganti(server)
    assert _angka_pekan(LOGIN_C) == (1, 1)

    _tetapkan(pid, izin, LOGIN_D)

    assert _antrean() == 0
    assert JUDUL_SESI not in _halaman_pengganti(server)
    assert _angka_pekan(LOGIN_C) == (0, 0)


@pytest.mark.parametrize("tawar_hidup", [True, False])
def test_halaman_ketersediaan_menyebut_izin_guru_baru_belum_ditangani(
        server, dunia, izin_hidup, monkeypatch, tawar_hidup):  # noqa: F811
    monkeypatch.setattr(gpt, "aktif", lambda: tawar_hidup)
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    izin = _izin(LOGIN_C)
    kode, isi, _ = minta_admin(server, "/admin/jadwal/kapasitas", login_admin(server))
    assert kode == 200 and "1 sesi izin belum ditangani" in isi
    assert "Diganti " + LOGIN_C not in isi and ("<td>Belum ditangani</td>" in isi) is not tawar_hidup

    _tetapkan(pid, izin, LOGIN_D)

    isi = minta_admin(server, "/admin/jadwal/kapasitas", login_admin(server))[1]
    assert "sesi izin belum ditangani" not in isi and "Diganti " + LOGIN_D in isi


def test_tawaran_dibatalkan_memulihkan_ke_guru_baru_dan_perlu_ditangani_lagi(
        server, dunia, izin_hidup):  # noqa: F811
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    izin = _izin(LOGIN_C)
    _tetapkan(pid, izin, LOGIN_C)  # bentuk baris pemulihan `batalkan_admin`: kembali ke guru yang izin
    assert _antrean() == 1
    assert _baris(LOGIN_C) in _halaman_pengganti(server)
    assert _angka_pekan(LOGIN_C) == (1, 1)


def test_izin_guru_lama_tidak_menampilkan_sesi_yang_sudah_dipindah(server, dunia, izin_hidup):  # noqa: F811
    pid = _pertemuan_order(dunia.order_ganti)[0]
    izin = _izin(LOGIN_B)
    assert _antrean() == 1 and _baris(LOGIN_B) in _halaman_pengganti(server)  # kontrol sebelum ganti
    assert _angka_pekan(LOGIN_B) == (1, 1)

    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)

    assert _antrean() == 0
    assert not _terdampak(pid, izin)
    assert JUDUL_SESI not in _halaman_pengganti(server)
    assert _angka_pekan(LOGIN_B) == (0, 0)


def test_pengganti_satu_sesi_yang_izin_tidak_dihitung(server, dunia, izin_hidup):  # noqa: F811
    pid = _pertemuan_order(dunia.order_ganti)[0]
    _pengganti_izin(pid, LOGIN_D)
    _izin(LOGIN_D)
    assert _angka_pekan(LOGIN_D) == (0, 0)
    assert _antrean() == 0


@pytest.mark.parametrize("login,perlu", [(LOGIN_C, True), (LOGIN_D, False)], ids=["guru_izin", "guru_lain"])
def test_baris_ganti_guru_ke_guru_yang_izin_belum_ditangani(server, dunia, login, perlu):  # noqa: F811
    status = {"cara": guru_izin.CARA_GANTI_GURU, "guru_id": _id_akun(login)}
    izin = guru_izin.Izin(1, _id_akun(LOGIN_C), TANGGAL_PRIVAT, "a", kelas_kit.KINI, guru_izin.PUTUSAN_SETUJU)
    assert pengganti_cek.perlu_penanganan(status, izin) is perlu


# --- G7: antrean jurnal -------------------------------------------------------------------------------------

@pytest.fixture()
def jurnal_aktif(monkeypatch):
    monkeypatch.setattr(aturan, "PERTEMUAN_WAJIB_SEJAK", "2026-11-20T00:00:00")


def _guru_jurnal(jenis: str) -> set:
    hasil = jurnal.daftar(admin_store.BAWAAN, SEKARANG_JURNAL)
    return {i["guru_id"] for i in hasil["perlu_diisi"] if i["jenis"] == jenis}


def test_jurnal_menyebut_guru_baru(server, dunia, jurnal_aktif):  # noqa: F811
    assert _guru_jurnal("privat") == {_id_akun(LOGIN_A), _id_akun(LOGIN_B)}  # kontrol
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _guru_jurnal("privat") == {_id_akun(LOGIN_A), _id_akun(LOGIN_C)}


def test_jurnal_mini_menyebut_guru_pengganti(server, dunia, jurnal_aktif, izin_hidup):  # noqa: F811
    with js.buka(admin_store.BAWAAN) as kon:
        mini = [int(b[0]) for b in kon.execute("SELECT id FROM jadwal_pertemuan WHERE kelompok_id IS NOT NULL")]
    assert _guru_jurnal("kelompok") == {_id_akun(LOGIN_A)}  # kontrol
    for pid in mini:
        _pengganti_izin(pid, LOGIN_D)
    assert _guru_jurnal("kelompok") == {_id_akun(LOGIN_D)}


def test_jurnal_tanpa_item_tidak_membaca_peta_guru(server, dunia, monkeypatch):  # noqa: F811
    monkeypatch.setattr(aturan, "PERTEMUAN_WAJIB_SEJAK", "2027-01-01T00:00:00")

    def _jangan():
        raise AssertionError("peta guru tidak boleh dibaca tanpa item")
    monkeypatch.setattr(guru_pengganti, "peta", _jangan)
    assert jurnal.daftar(admin_store.BAWAAN, SEKARANG_JURNAL)["perlu_diisi"] == []


# --- G8: bintang lanjut ---------------------------------------------------------------------------------

def _satu_pertemuan(db, order_id: str) -> int:
    with js.buka(db, tulis_data=True) as kon:
        pid = kon.execute("INSERT INTO jadwal_pertemuan (order_id, ke, mulai, menit, diubah, diubah_oleh) "
                          "VALUES (?,1,'2026-11-11T03:00:00',60,?,'admin_sintetis_a')",
                          (order_id, KINI_BINTANG)).lastrowid
        kon.commit()
    return pid


def _lanjut(db) -> tuple:
    hasil = bintang.baca((GURU_A, GURU_B), KINI_BINTANG, path_admin=db)
    return tuple(hasil.metrik[g].lanjut for g in (GURU_A, GURU_B)), hasil.gagal


def test_lanjut_private_dihitung_untuk_guru_baru(siap):  # noqa: F811
    order = _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-10T03:00:00")
    pid = _satu_pertemuan(siap, order)
    assert _lanjut(siap) == (((0, 1), (0, 0)), ())  # kontrol: guru penempatan

    guru_izin.tetapkan_banyak([pid], cara=guru_izin.CARA_GANTI_GURU, guru_id=GURU_B, oleh="admin_sintetis_a",
                              kini=KINI_BINTANG)

    assert _lanjut(siap) == (((0, 0), (0, 1)), ())


def test_lanjut_tidak_tersedia_bila_riwayat_ganti_guru_tak_terbaca(siap, monkeypatch):  # noqa: F811
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-10T03:00:00")

    def _gagal(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_terbaru", _gagal)
    assert _lanjut(siap) == ((None, None), (bintang.SUMBER_LANJUT,))

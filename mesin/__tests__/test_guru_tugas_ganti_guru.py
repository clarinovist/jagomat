"""Guru yang sudah diganti permanen tidak lagi memegang tugas anak itu (keputusan Pemilik 24 Des 2026).

Aturan pemegang order sama dengan daftar Murid (`guru_murid_baca.murid_saya`): hanya guru hasil ganti guru terakhir,
pengganti izin tidak dihitung, dan riwayat yang tak terbaca menutup semua. Data sepenuhnya sintetis.
"""
from __future__ import annotations

import pytest

import admin_store
import database
import guru_izin
import guru_murid_baca
import guru_tugas_baca as tb
import guru_tugas_buat
import guru_tugas_dasar as tugas_dasar
import jadwal_store as js
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_akses import (AKUN_C, KINI_AKTIF, KINI_GANTI_KEDUA, LOGIN_C, LOGIN_D, _ganti_guru_permanen,
                             _ganti_guru_pertemuan, _id_akun, _pengganti_izin, _pertemuan_order, berkas_ekstra,
                             dunia)  # noqa: F401

JALUR_PERIKSA = "/guru/periksa/{}"
ID_TIDAK_ADA = 999_999


@pytest.fixture(autouse=True)
def berkas_tugas(tmp_path, monkeypatch):
    monkeypatch.setenv(tugas_dasar.ENV_DB, str(tmp_path / "guru-tugas-uji.db"))


def _order(login: str) -> list:
    with js.buka(admin_store.BAWAAN) as kon:
        return [t["order_id"] for t in tb.daftar_tertaut(kon, _id_akun(login), KINI_AKTIF)]


def _anak(login: str, order_id: str):
    with js.buka(admin_store.BAWAAN) as kon:
        return tb.anak_tertaut(kon, _id_akun(login), order_id, KINI_AKTIF)


def test_guru_asal_tidak_lagi_tertaut_dan_guru_baru_tertaut(server, dunia):  # noqa: F811
    assert _anak(AKUN_B[0], dunia.order_ganti) == dunia.ganti  # kontrol: guru penempatan sebelum diganti
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _anak(AKUN_B[0], dunia.order_ganti) is None and dunia.order_ganti not in _order(AKUN_B[0])
    assert _anak(LOGIN_C, dunia.order_ganti) == dunia.ganti and _order(LOGIN_C) == [dunia.order_ganti]


def test_hanya_guru_hasil_ganti_terakhir_yang_tertaut(server, dunia):  # noqa: F811
    pertemuan = _pertemuan_order(dunia.order_ganti)
    _ganti_guru_pertemuan(pertemuan, LOGIN_C)
    _ganti_guru_pertemuan(pertemuan[1:2], LOGIN_D, kini=KINI_GANTI_KEDUA)
    assert [_anak(g, dunia.order_ganti) for g in (AKUN_B[0], LOGIN_C, LOGIN_D)] == [None, None, dunia.ganti]


def test_kembali_ke_guru_asal_memulihkan_tautannya(server, dunia):  # noqa: F811
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    _ganti_guru_permanen(dunia.order_ganti, AKUN_B[0], kini=KINI_GANTI_KEDUA)
    assert _order(AKUN_B[0]) == [dunia.order_ganti] and _order(LOGIN_C) == []


def test_pengganti_izin_tidak_memindahkan_tautan(server, dunia):  # noqa: F811
    for pid in _pertemuan_order(dunia.order_ganti):
        _pengganti_izin(pid, LOGIN_C)
    assert _anak(AKUN_B[0], dunia.order_ganti) == dunia.ganti and _anak(LOGIN_C, dunia.order_ganti) is None


def test_riwayat_tak_terbaca_menutup_semua(server, dunia, monkeypatch):  # noqa: F811
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)

    def _gagal(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_terbaru", _gagal)
    assert [_order(g) for g in (AKUN_A[0], AKUN_B[0], LOGIN_C)] == [[], [], []]


def test_tautan_sama_dengan_daftar_murid(server, dunia):  # noqa: F811
    """Satu aturan pemegang order: tugas dan daftar Murid tidak boleh berbeda, juga untuk kelompok Mini."""
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    for login in (AKUN_A[0], AKUN_B[0], LOGIN_C, LOGIN_D):
        with js.buka(admin_store.BAWAAN) as kon:
            murid = {m["order_id"] for m in guru_murid_baca.murid_saya(kon, _id_akun(login), KINI_AKTIF)}
        assert set(_order(login)) == murid
    assert len(_order(AKUN_A[0])) == 2  # kontrol: Private dan Mini guru A tidak terganggu


def test_http_periksa_tugas_404_identik_untuk_guru_asal(server, dunia, monkeypatch):  # noqa: F811
    # Order sintetis `kelas_kit` tidak punya akun login murid; invarian "anak masih ada" diuji di test_guru_tugas_http.
    monkeypatch.setattr(guru_tugas_buat, "anak_aktif", lambda _akun, _siswa: True)
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, dunia.ganti, seed=11)
        kon.execute("UPDATE sesi SET selesai='2026-11-24' WHERE id=?", (sesi,))
        kon.commit()
    tugas_dasar.catat(sesi, dunia.ganti, _id_akun(AKUN_B[0]), "pola-bilangan", "2026-11-27", KINI_AKTIF)
    assert server.minta(JALUR_PERIKSA.format(sesi), auth=AKUN_B)[0] == 200  # kontrol
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    acuan = server.minta(JALUR_PERIKSA.format(ID_TIDAK_ADA), auth=AKUN_B)
    kode, isi, _ = server.minta(JALUR_PERIKSA.format(sesi), auth=AKUN_B)
    assert kode == 404 == acuan[0] and isi == acuan[1]
    assert server.minta("/guru/tugas/" + dunia.order_ganti, auth=AKUN_B)[0] == 404
    assert server.minta("/guru/tugas/" + dunia.order_ganti, auth=AKUN_C)[0] != 404
    sebelum = tugas_dasar.daftar_siswa(dunia.ganti)
    for jalur in (JALUR_PERIKSA.format(sesi), "/guru/tugas/" + dunia.order_ganti):
        assert server.minta(jalur, auth=AKUN_B, data={"topik": "pola-bilangan", "aksi": "selesai"})[0] == 404
    assert tugas_dasar.daftar_siswa(dunia.ganti) == sebelum

"""Momen WhatsApp `tenggat:<sesi>:<siswa>`: tugas Mini lewat tenggat dan belum dikirim (data sintetis)."""
from __future__ import annotations

import pytest

import database
import guru_catatan_dasar as catatan
import guru_tugas_pertemuan as gtp
import wa_antrean
import wa_tanda

KINI = "2026-12-20T03:00:00"
TENGGAT = "2026-12-10T08:00:00"
MULAI = "2026-12-08T09:00:00"
DIBUAT = "2026-12-01T09:00:00"
MINI = "klp_" + "e" * 32
PRIVAT = "kor_" + "a" * 32


@pytest.fixture(autouse=True)
def berkas_catatan(tmp_path, monkeypatch):
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def _sesi(kon, nama="Anak Alfa", seed=11):
    siswa = database.tambah_siswa(kon, nama, tingkat="P4", pemilik="guru")
    sesi = database.buat_sesi(kon, siswa, seed=seed, level="P4", jumlah_soal=4)
    return siswa, sesi


def _tautkan(sesi, siswa, *, ref, tenggat=TENGGAT, ke=3):
    gtp.tautkan(sesi_id=sesi, pertemuan_ref=f"{ref}:{ke}", mulai=MULAI, pertemuan_ke=ke,
                siswa_id=siswa, tenggat=tenggat, dibuat=DIBUAT)


def test_tenggat_mini_lewat_dan_belum_dikirim_menjadi_momen(db):
    with database.buka(db) as kon:
        siswa, sesi = _sesi(kon)
        _tautkan(sesi, siswa, ref=MINI)
        hasil = wa_antrean._momen_tenggat(kon, KINI)
    assert hasil == [{"kunci": f"tenggat:{sesi}:{siswa}", "momen": "tenggat", "siswa_id": siswa,
                      "akun": None, "waktu": TENGGAT, "ke": 3}]
    assert wa_tanda.kunci_sah(f"tenggat:{sesi}:{siswa}")


def test_tenggat_lewat_tetapi_sudah_dikirim_bukan_momen(db):
    with database.buka(db) as kon:
        siswa, sesi = _sesi(kon)
        _tautkan(sesi, siswa, ref=MINI)
        kon.execute("UPDATE sesi SET selesai='2026-12-11 10:00:00' WHERE id=?", (sesi,))
        assert wa_antrean._momen_tenggat(kon, KINI) == []


def test_tenggat_privat_juga_momen_dan_belum_lewat_bukan_momen(db):
    with database.buka(db) as kon:
        siswa, sesi_privat = _sesi(kon, "Anak Privat", seed=12)
        _tautkan(sesi_privat, siswa, ref=PRIVAT)
        siswa2, sesi_nanti = _sesi(kon, "Anak Nanti", seed=13)
        _tautkan(sesi_nanti, siswa2, ref=MINI, tenggat="2026-12-25T08:00:00", ke=4)
        hasil = wa_antrean._momen_tenggat(kon, KINI)
    assert hasil == [{"kunci": f"tenggat:{sesi_privat}:{siswa}", "momen": "tenggat", "siswa_id": siswa,
                      "akun": None, "waktu": TENGGAT, "ke": 3}]

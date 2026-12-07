"""Nama kelompok Mini di pesan WA (keputusan Pemilik 7 Des 2026): sufiks hanya untuk pertemuan Mini; Private tanpa nama.

Data sintetis: DB kelas/admin, DB belajar sementara, DB Private dan DB catatan guru lewat env sementara.
"""
from __future__ import annotations

import pytest

import database
import guru_catatan_dasar as catatan
import guru_izin
import guru_izin_aturan
import guru_tugas_pertemuan as gtp
import jadwal_pilih as jp
import jadwal_store as js
import jadwal_tunggu_mini as jt
import kelas_kit
import schema_jadwal
import wa_antrean
import test_admin_guru_serah as T
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from pesanan_kit import AKUN_A, AKUN_B
from test_admin_guru_serah import admin, siap  # noqa: F401

KINI = kelas_kit.KINI
ADMIN_DOMAIN = "admin_sintetis"
GURU = "akun_" + "9" * 32
OLEH = "akun_" + "8" * 32
LOKASI = "https://meet.google.com/abc-defg-hij"
URL = "https://jagomat.id/ortu/tok-sintetis"
PRIVAT = "kor_" + "a" * 32
MULAI = "2026-12-08T09:00:00"
DIBUAT = "2026-12-01T09:00:00"
TENGGAT = "2026-12-10T08:00:00"
TANDA_KELOMPOK = "Nama kelompok"
KINI_TENGGAT = "2026-12-20T03:00:00"  # sesudah TENGGAT, supaya tenggat sudah lewat


@pytest.fixture(autouse=True)
def _izin_hidup(monkeypatch):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    return path


@pytest.fixture()
def kon(db):
    with js.buka(db, tulis_data=True) as koneksi:
        yield koneksi


@pytest.fixture()
def kb(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as koneksi:
        yield koneksi


@pytest.fixture()
def url_stub(monkeypatch):
    monkeypatch.setattr(wa_antrean, "_url_tautan", lambda siswa_id: URL)


def _kelompok(kon, kuota: int) -> str:
    return js.buat_kelompok(kon, ADMIN_DOMAIN, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=kuota,
                            tanggal="2026-11-26", jam="09:00", sekarang=KINI)


def _siswa(kb, nama: str) -> int:
    return database.tambah_siswa(kb, nama, tingkat="P4", pemilik="guru")


def _isi_penuh(kon, kid: str, siswa: int) -> None:
    kelas_kit.lunas(kon, siswa=siswa, n=siswa, akun=AKUN_A)
    jp.pilih_kelompok(kon, AKUN_A, siswa, kid, KINI)


def _antre(kon, kid: str, siswa: int) -> None:
    kelas_kit.lunas(kon, siswa=siswa, n=siswa, akun=AKUN_B)
    jt.masuk(kon, AKUN_B, siswa, kid, KINI)


def _pertemuan_pertama(kon, kid: str) -> int:
    return kon.execute("SELECT id FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY ke LIMIT 1", (kid,)).fetchone()[0]


def test_momen_ulang_mini_menyebut_nama_kelompok(db, kon, kb):
    # Arrange
    kid = _kelompok(kon, kuota=2)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    pid = _pertemuan_pertama(kon, kid)
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None, oleh=OLEH, kini=KINI)
    # Act
    momen = wa_antrean._momen_izin(kon, KINI)
    # Assert
    assert [m["momen"] for m in momen] == [wa_antrean.ULANG]
    assert momen[0]["tambahan"] == " Nama kelompok: Mini A."


def test_momen_ulang_private_tanpa_nama_kelompok(siap, admin):
    oid = T._tempatkan(siap, admin, siswa=1)
    pid = [p[0] for p in T._item(oid=oid).pertemuan][0]
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None,
                                 oleh=T._id(T.AKUN_ADMIN[0]), kini=KINI)
    with T.admin_store_buka() as kon:
        momen = wa_antrean._momen_izin(kon, KINI)
    assert [m["momen"] for m in momen] == [wa_antrean.ULANG]
    assert "tambahan" not in momen[0]


def test_tenggat_mini_menyebut_nama_kelompok(db, kon, kb):
    kid = _kelompok(kon, kuota=2)
    siswa = _siswa(kb, "Anak Mini")
    sesi = database.buat_sesi(kb, siswa, seed=11, level="P4", jumlah_soal=4)
    gtp.tautkan(sesi_id=sesi, pertemuan_ref=f"{kid}:3", mulai=MULAI, pertemuan_ke=3, siswa_id=siswa,
                tenggat=TENGGAT, dibuat=DIBUAT)
    hasil = wa_antrean._momen_tenggat(kb, KINI_TENGGAT, kon)
    assert len(hasil) == 1
    assert hasil[0]["tambahan"] == " Nama kelompok: Mini A."


def test_tenggat_private_tanpa_nama_kelompok(db, kon, kb):
    siswa = _siswa(kb, "Anak Privat")
    sesi = database.buat_sesi(kb, siswa, seed=12, level="P4", jumlah_soal=4)
    gtp.tautkan(sesi_id=sesi, pertemuan_ref=f"{PRIVAT}:3", mulai=MULAI, pertemuan_ke=3, siswa_id=siswa,
                tenggat=TENGGAT, dibuat=DIBUAT)
    hasil = wa_antrean._momen_tenggat(kb, KINI_TENGGAT, kon)
    assert len(hasil) == 1
    assert "tambahan" not in hasil[0]


def test_kursi_menyebut_nama_kelompok_sekali(db, kon, kb, url_stub):
    kid = _kelompok(kon, kuota=1)
    _isi_penuh(kon, kid, _siswa(kb, "Anak A"))
    _antre(kon, kid, _siswa(kb, "Anak B"))
    js.ubah_kelompok(kon, ADMIN_DOMAIN, kid, nama="Mini A", lokasi=LOKASI, guru_id=GURU, kuota=2, sekarang=KINI)
    kursi = [m for m in wa_antrean.antrean(kb, kon, KINI) if m["momen"] == wa_antrean.KURSI]
    assert len(kursi) == 1
    assert kursi[0]["tambahan"].count(TANDA_KELOMPOK) == 1
    teks = wa_antrean._lengkapi(kb, kursi[0], wa_antrean.TEMPLAT)["teks"]
    assert teks.count(TANDA_KELOMPOK) == 1

"""Jalur pembuatan tugas guru tanpa HTTP (D2a): sesi, tugas, dan tautan pertemuan.

Dipakai bersama oleh rute tugas (`guru_tugas_http`) dan form Setelah sesi. Diuji langsung di sini: urutan tulis,
kompensasi bila langkah terakhir gagal, idempoten untuk (pertemuan, anak) yang sama, dan kode galat yang dipetakan
pemanggil. Data sepenuhnya sintetis; tiga berkas (latihan, guru-tugas, guru-catatan) hidup di tmp_path lewat
fixture `tugas` dari tes tugas HTTP.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import database
import guru_catatan_dasar as catatan_dasar
import guru_pertemuan_aturan as aturan
import guru_tugas_buat as gtb
import guru_tugas_dasar as gtd
import guru_tugas_pertemuan as gtp
from cek_http_kit import AKUN_A, id_akun, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_tugas_http import (  # noqa: F401  (fixture dan helper dari tes tugas HTTP)
    KINI_AWAL,
    berkas_tugas,
    tugas,
    _topik,
)

MULAI = "2026-11-25T09:30:00"          # Private ke-1: 25 Nov 16.30 WIB
TENGGAT_UTC = "2026-12-01T08:00:00"    # 1 Des 15.00 WIB (sehari sebelum pertemuan berikutnya)
TENGGAT_TANGGAL = "2026-12-01"


@pytest.fixture()
def berkas_catatan_tugas(tmp_path, monkeypatch):
    """guru-catatan.db sementara; belum ada sampai tulis pertama."""
    berkas = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(catatan_dasar.ENV_DB, str(berkas))
    return berkas


def _pertemuan(tugas_contoh, ke: int = 1) -> dict:
    return {"pertemuan_ref": aturan.kunci_pertemuan(tugas_contoh["ord_beta"], ke), "mulai": MULAI,
            "pertemuan_ke": ke, "tenggat": TENGGAT_UTC}


def _guru() -> str:
    return id_akun(AKUN_A)


def _geser(kini: str, detik: int) -> str:
    return (datetime.strptime(kini, aturan.FORMAT_WAKTU) + timedelta(seconds=detik)).strftime(aturan.FORMAT_WAKTU)


def _sesi_aktif(siswa_id) -> list:
    kon = sqlite3.connect(Path(database.BAWAAN).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return [b[0] for b in kon.execute(
            "SELECT id FROM sesi WHERE siswa_id=? AND dibatalkan IS NULL ORDER BY id", (siswa_id,)).fetchall()]
    finally:
        kon.close()


def _sesi_semua(siswa_id) -> list:
    kon = sqlite3.connect(Path(database.BAWAAN).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return [b[0] for b in kon.execute("SELECT id FROM sesi WHERE siswa_id=? ORDER BY id", (siswa_id,)).fetchall()]
    finally:
        kon.close()


def _tautan_ada(berkas_catatan: Path) -> int:
    """Jumlah baris tugas_pertemuan dibaca mode ro; 0 bila berkas belum ada."""
    if not berkas_catatan.exists():
        return 0
    kon = sqlite3.connect(berkas_catatan.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return kon.execute("SELECT COUNT(*) FROM tugas_pertemuan").fetchone()[0]
    finally:
        kon.close()


def _kejadian_batal(sesi_id: int) -> int:
    kon = sqlite3.connect(Path(database.BAWAAN).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return kon.execute("SELECT COUNT(*) FROM kejadian_belajar WHERE sesi_id=? AND jenis='sesi_dibatalkan'",
                           (sesi_id,)).fetchone()[0]
    finally:
        kon.close()


# --- tanpa pertemuan: perilaku rute tugas lama ------------------------------------------------

def test_buat_sesi_tanpa_pertemuan_menulis_sesi_dan_tugas_saja(server, tugas, berkas_tugas, berkas_catatan_tugas):
    sesi = gtb.buat_sesi_dan_catat(_guru(), tugas["beta"], _topik(), None, KINI_AWAL)

    assert sesi in _sesi_aktif(tugas["beta"])
    assert [t["sesi_id"] for t in gtd.daftar_siswa(tugas["beta"])] == [sesi]
    assert not berkas_catatan_tugas.exists()   # rute lama tidak menyentuh guru-catatan.db


# --- dengan pertemuan: tiga toko dan idempoten -----------------------------------------------

def test_buat_untuk_pertemuan_menulis_sesi_tugas_dan_tautan(server, tugas, berkas_tugas, berkas_catatan_tugas):
    sesi = gtb.buat_untuk_pertemuan(_guru(), tugas["beta"], _topik(), _pertemuan(tugas), KINI_AWAL)

    tautan = gtb.tautan_pertemuan(aturan.kunci_pertemuan(tugas["ord_beta"], 1), MULAI, tugas["beta"])
    assert tautan["sesi_id"] == sesi
    assert tautan["tenggat"] == TENGGAT_UTC
    tugas_siswa = gtd.daftar_siswa(tugas["beta"])
    assert [(t["sesi_id"], t["tenggat"]) for t in tugas_siswa] == [(sesi, TENGGAT_TANGGAL)]


def test_buat_untuk_pertemuan_idempoten_tanpa_tulis_baru(server, tugas, berkas_tugas, berkas_catatan_tugas):
    pertama = gtb.buat_untuk_pertemuan(_guru(), tugas["beta"], _topik(), _pertemuan(tugas), KINI_AWAL)
    sesi_sebelum = _sesi_semua(tugas["beta"])
    tugas_sebelum = gtd.daftar_siswa(tugas["beta"])
    tautan_sebelum = _tautan_ada(berkas_catatan_tugas)

    kedua = gtb.buat_untuk_pertemuan(_guru(), tugas["beta"], _topik(), _pertemuan(tugas), _geser(KINI_AWAL, 5))

    assert kedua == pertama
    assert _sesi_semua(tugas["beta"]) == sesi_sebelum
    assert gtd.daftar_siswa(tugas["beta"]) == tugas_sebelum
    assert _tautan_ada(berkas_catatan_tugas) == tautan_sebelum


def test_tautan_gagal_membatalkan_sesi_dan_tanpa_tautan(server, tugas, berkas_tugas, berkas_catatan_tugas,
                                                       monkeypatch):
    """Tautan adalah langkah terakhir. Gagal = sesi dibatalkan dan tidak ada tautan; baris tugas tertinggal."""
    def _gagal(*_args, **_kwargs):
        raise catatan_dasar.GalatCatatanSesi("Catatan sesi guru tidak bisa ditulis.")
    monkeypatch.setattr(gtp, "tautkan", _gagal)

    with pytest.raises(gtb.GalatBuat) as galat:
        gtb.buat_untuk_pertemuan(_guru(), tugas["beta"], _topik(), _pertemuan(tugas), KINI_AWAL)

    assert galat.value.kode == gtb.KODE_SIMPAN
    sesi = _sesi_semua(tugas["beta"])
    assert len(sesi) == 1 and sesi[0] not in _sesi_aktif(tugas["beta"])
    assert _kejadian_batal(sesi[0]) == 1
    assert gtb.tautan_pertemuan(aturan.kunci_pertemuan(tugas["ord_beta"], 1), MULAI, tugas["beta"]) is None
    assert _tautan_ada(berkas_catatan_tugas) == 0


def test_catat_tugas_gagal_membatalkan_sesi_dan_tanpa_tautan(server, tugas, berkas_tugas, berkas_catatan_tugas,
                                                            monkeypatch):
    def _gagal(*_args, **_kwargs):
        raise gtd.GalatTugas("Tugas guru tidak bisa ditulis.")
    monkeypatch.setattr(gtd, "catat", _gagal)

    with pytest.raises(gtb.GalatBuat) as galat:
        gtb.buat_untuk_pertemuan(_guru(), tugas["beta"], _topik(), _pertemuan(tugas), KINI_AWAL)

    assert galat.value.kode == gtb.KODE_SIMPAN
    sesi = _sesi_semua(tugas["beta"])
    assert sesi and _kejadian_batal(sesi[0]) == 1
    assert _tautan_ada(berkas_catatan_tugas) == 0


# --- batas, duplikat, dan baca -----------------------------------------------------------------

def test_duplikat_dalam_enam_puluh_detik_ditolak_tanpa_sesi_baru(server, tugas, berkas_tugas):
    gtb.buat_sesi_dan_catat(_guru(), tugas["beta"], _topik(), None, KINI_AWAL)
    sesi_sebelum = _sesi_semua(tugas["beta"])

    with pytest.raises(gtb.GalatBuat) as galat:
        gtb.cek_batas(_guru(), tugas["beta"], _topik(), None, _geser(KINI_AWAL, 30), cek_duplikat=True)

    assert galat.value.kode == gtb.KODE_DUPLIKAT
    assert _sesi_semua(tugas["beta"]) == sesi_sebelum


def test_baca_tugas_gagal_menjadi_kode_baca(server, tugas, berkas_tugas, monkeypatch):
    def _gagal(*_args, **_kwargs):
        raise gtd.GalatTugas("Tugas guru tidak bisa dibaca.")
    monkeypatch.setattr(gtd, "daftar_siswa", _gagal)

    with pytest.raises(gtb.GalatBuat) as galat:
        gtb.cek_batas(_guru(), tugas["beta"], _topik(), None, KINI_AWAL, cek_duplikat=True)

    assert galat.value.kode == gtb.KODE_BACA


def test_tautan_yang_sudah_ada_dikenali_tanpa_membaca_jadwal_lagi(server, tugas, berkas_tugas,
                                                                 berkas_catatan_tugas):
    gtb.buat_untuk_pertemuan(_guru(), tugas["beta"], _topik(), _pertemuan(tugas), KINI_AWAL)

    tautan = gtb.tautan_pertemuan(aturan.kunci_pertemuan(tugas["ord_beta"], 1), MULAI, tugas["beta"])

    assert set(tautan) == {"sesi_id", "pertemuan_ke", "tenggat", "dibuat"}


def test_kalah_balapan_tautan_mengembalikan_sesi_pemenang(server, tugas, berkas_tugas, berkas_catatan_tugas,
                                                         monkeypatch):
    """Permintaan lain menautkan (pertemuan, anak) lebih dulu: sesi kita dibatalkan dan sesi pemenang dikembalikan."""
    sesi_pemenang = 9_001
    asli = gtp.tautkan

    def _kalah(**kwargs):
        asli(**{**kwargs, "sesi_id": sesi_pemenang})
        raise catatan_dasar.GalatCatatanSesi("tautan sudah terisi")
    monkeypatch.setattr(gtp, "tautkan", _kalah)

    sesi = gtb.buat_untuk_pertemuan(_guru(), tugas["beta"], _topik(), _pertemuan(tugas), KINI_AWAL)

    assert sesi == sesi_pemenang
    tautan = gtb.tautan_pertemuan(aturan.kunci_pertemuan(tugas["ord_beta"], 1), MULAI, tugas["beta"])
    assert tautan["sesi_id"] == sesi_pemenang
    sesi_kita = _sesi_semua(tugas["beta"])
    assert len(sesi_kita) == 1 and _kejadian_batal(sesi_kita[0]) == 1

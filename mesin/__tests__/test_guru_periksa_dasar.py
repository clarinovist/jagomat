"""Antrean periksa guru (D2a): penyimpanan tinjauan per soal, penanda selesai, dan pembaca sisi anak.

Tabel `tinjauan_tugas` dibuat lazy di `guru-catatan.db` tanpa menaikkan versi skema dan tanpa mengubah TABEL_SKEMA
backup. Versi terbaru per (sesi, nomor) yang menang; baris tidak pernah diubah atau dihapus. Pembaca sisi anak hanya
mengembalikan soal yang ditandai bahas dan hanya setelah guru menandai selesai. Data sintetis di tmp_path.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

import guru_catatan_bentuk as bentuk
import guru_catatan_dasar as catatan_dasar
import guru_periksa_aturan as aturan
import guru_periksa_baca as baca
import guru_periksa_dasar as dasar
import guru_tugas_dasar as gtd

GURU = "akun_" + "a" * 32
GURU_LAIN = "akun_" + "b" * 32
TOPIK = "geometri-datar"
DIBUAT = "2026-11-26T05:00:00"
SESI = 11
SISWA = 7
SISWA_LAIN = 8
KOMENTAR = "Nilai tempat puluhan tertukar dengan satuan."


@pytest.fixture()
def db_periksa(tmp_path, monkeypatch):
    """Guru-catatan dan guru-tugas sementara; belum ada sampai tulis pertama."""
    monkeypatch.setenv(catatan_dasar.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setenv(gtd.ENV_DB, str(tmp_path / "guru-tugas.db"))
    return tmp_path / "guru-catatan.db"


def _tabel(berkas: Path) -> set:
    kon = sqlite3.connect(berkas.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return {b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    finally:
        kon.close()


def _versi(berkas: Path) -> int:
    kon = sqlite3.connect(berkas.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return kon.execute("PRAGMA user_version").fetchone()[0]
    finally:
        kon.close()


def _jumlah_tinjauan(berkas: Path) -> int:
    kon = sqlite3.connect(berkas.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return kon.execute("SELECT COUNT(*) FROM tinjauan_tugas").fetchone()[0]
    finally:
        kon.close()


def _soal(nomor: int, bahas: bool = False, komentar: str = "") -> dict:
    return {"nomor": nomor, "bahas": bahas, "komentar": komentar}


def _simpan(soal, *, selesai=False, sesi=SESI, siswa=SISWA, guru=GURU):
    return dasar.simpan(sesi_id=sesi, siswa_id=siswa, guru_akun=guru, soal=soal, selesai=selesai, dibuat=DIBUAT)


def _tugas_untuk_anak(sesi=SESI, siswa=SISWA):
    gtd.catat(sesi, siswa, GURU, TOPIK, None, DIBUAT)


# --- skema dan berkas ----------------------------------------------------------------------------

def test_tabel_tinjauan_dibuat_lazy_tanpa_menaikkan_versi_dan_tanpa_mengubah_tabel_backup(db_periksa):
    _simpan([_soal(1, True, KOMENTAR)])

    assert "tinjauan_tugas" in _tabel(db_periksa)
    assert _versi(db_periksa) == bentuk.VERSI_SKEMA == 1
    assert bentuk.TABEL_SKEMA == ("catatan_sesi", "tugas_pertemuan")


def test_berkas_lama_tanpa_tabel_tinjauan_tetap_terbaca_kosong(tmp_path, monkeypatch):
    berkas = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(catatan_dasar.ENV_DB, str(berkas))
    kon = sqlite3.connect(str(berkas))
    for ddl in catatan_dasar.DDL_SKEMA:
        kon.execute(ddl)
    kon.execute("PRAGMA user_version = 1")
    kon.commit()
    kon.close()

    assert dasar.terkini(SESI) == {}
    assert dasar.sudah_selesai(SESI) is False
    assert "tinjauan_tugas" not in _tabel(berkas)


def test_baca_tidak_membuat_berkas(db_periksa):
    assert dasar.terkini(SESI) == {}
    assert dasar.sudah_selesai_bulk([SESI]) == set()
    assert not db_periksa.exists()


def test_tinjauan_append_only_menolak_ubah_dan_hapus(db_periksa):
    _simpan([_soal(1, True, KOMENTAR)])
    kon = sqlite3.connect(str(db_periksa))
    try:
        with pytest.raises(sqlite3.Error):
            kon.execute("UPDATE tinjauan_tugas SET komentar='x'")
        with pytest.raises(sqlite3.Error):
            kon.execute("DELETE FROM tinjauan_tugas")
    finally:
        kon.close()


# --- simpan dan baca -----------------------------------------------------------------------------

def test_versi_terbaru_per_nomor_yang_menang(db_periksa):
    _simpan([_soal(1, True, "pertama")])
    _simpan([_soal(1, False, "kedua")])

    assert dasar.terkini(SESI)[1] == {"bahas": False, "komentar": "kedua"}


def test_tulis_identik_tidak_menambah_baris(db_periksa):
    _simpan([_soal(1, True, KOMENTAR), _soal(2)])
    jumlah = _jumlah_tinjauan(db_periksa)

    tertulis = _simpan([_soal(1, True, KOMENTAR), _soal(2)])

    assert tertulis == 0
    assert _jumlah_tinjauan(db_periksa) == jumlah


def test_penanda_selesai_bertahan_walau_simpan_berikutnya_tanpa_selesai(db_periksa):
    _simpan([_soal(1, True, KOMENTAR)], selesai=True)
    assert dasar.sudah_selesai(SESI) is True

    _simpan([_soal(1, False, "")], selesai=False)

    assert dasar.sudah_selesai(SESI) is True
    assert dasar.sudah_selesai_bulk([SESI, SESI + 1]) == {SESI}
    assert set(dasar.terkini(SESI)) == {1}           # penanda selesai tidak muncul sebagai soal


def test_selesai_tanpa_tanda_tetap_menandai_selesai(db_periksa):
    _simpan([_soal(1)], selesai=True)

    assert dasar.sudah_selesai(SESI) is True
    assert dasar.terkini(SESI) == {1: {"bahas": False, "komentar": ""}}


def test_nomor_soal_di_luar_rentang_atau_ganda_ditolak_tanpa_tulis(db_periksa):
    with pytest.raises(ValueError):
        _simpan([_soal(0, True)])
    with pytest.raises(ValueError):
        _simpan([_soal(aturan.MAKS_NOMOR + 1)])
    with pytest.raises(ValueError):
        _simpan([_soal(2), _soal(2)])
    assert not db_periksa.exists()


def test_komentar_melebihi_batas_atau_berkendali_ditolak(db_periksa):
    with pytest.raises(ValueError):
        _simpan([_soal(1, True, "a" * (aturan.MAKS_KOMENTAR + 1))])
    with pytest.raises(ValueError):
        _simpan([_soal(1, True, "ada\x00nol")])
    assert not db_periksa.exists()


def test_komentar_tepat_batas_diterima(db_periksa):
    _simpan([_soal(1, True, "a" * aturan.MAKS_KOMENTAR)])

    assert len(dasar.terkini(SESI)[1]["komentar"]) == aturan.MAKS_KOMENTAR


def test_sesi_dan_anak_tidak_sah_ditolak_tanpa_tulis(db_periksa):
    with pytest.raises(ValueError):
        dasar.simpan(sesi_id=0, siswa_id=SISWA, guru_akun=GURU, soal=[_soal(1)], selesai=False, dibuat=DIBUAT)
    with pytest.raises(ValueError):
        dasar.simpan(sesi_id=SESI, siswa_id=True, guru_akun=GURU, soal=[_soal(1)], selesai=False, dibuat=DIBUAT)
    assert not db_periksa.exists()


# --- pembaca sisi anak ---------------------------------------------------------------------------

def test_tinjauan_anak_kosong_sebelum_guru_menandai_selesai(db_periksa):
    _tugas_untuk_anak()
    _simpan([_soal(1, True, KOMENTAR)], selesai=False)

    assert baca.tinjauan_untuk_anak(SISWA, SESI) == []


def test_tinjauan_anak_hanya_soal_dibahas_dan_hanya_setelah_selesai(db_periksa):
    _tugas_untuk_anak()
    _simpan([_soal(1, True, KOMENTAR), _soal(2, False, "tidak dibahas"), _soal(3, True, "")], selesai=True)

    tinjauan = baca.tinjauan_untuk_anak(SISWA, SESI)

    assert tinjauan == [{"nomor": 1, "komentar": KOMENTAR}, {"nomor": 3, "komentar": ""}]


def test_tinjauan_anak_tanpa_kunci_atau_benar_salah(db_periksa):
    _tugas_untuk_anak()
    _simpan([_soal(1, True, KOMENTAR)], selesai=True)

    for item in baca.tinjauan_untuk_anak(SISWA, SESI):
        assert set(item) == {"nomor", "komentar"}


def test_tinjauan_anak_lain_atau_sesi_bukan_miliknya_kosong(db_periksa):
    _tugas_untuk_anak()
    _simpan([_soal(1, True, KOMENTAR)], selesai=True)

    assert baca.tinjauan_untuk_anak(SISWA_LAIN, SESI) == []
    assert baca.tinjauan_untuk_anak(SISWA, SESI + 1) == []


def test_tautan_per_sesi_kosong_bila_belum_ada_tautan(db_periksa):
    assert dasar.tautan_per_sesi([SESI]) == {}

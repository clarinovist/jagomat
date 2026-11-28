"""Tautan tugas guru ke pertemuan ke-N dan tenggat otomatis (D1): aturan WIB, tetangga jadwal, tautan append-only.

Tenggat: sehari sebelum pertemuan berikutnya pukul 15.00 WIB. Waktu di DB UTC naif; 15.00 WIB = 08.00 UTC.
Kalender uji: Kamis 10 Des 2026, Senin 14 Des, Selasa 15 Des, 31 Des dan 1 Jan 2027.
"""
from __future__ import annotations

import sqlite3

import pytest

import guru_catatan_dasar as dasar
import guru_tugas_pertemuan as tp

KUNCI = "klp_" + "e" * 32 + ":4"
MULAI_PERTEMUAN = "2026-12-10T09:00:00"
KINI = "2026-12-10T10:00:00"


@pytest.fixture()
def berkas(tmp_path, monkeypatch):
    tujuan = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(dasar.ENV_DB, str(tujuan))
    return tujuan


def _jadwal_memori(baris):
    """Tabel jadwal_pertemuan minimal (kolom yang dibaca modul tugas) dengan baris (kelompok_id, order_id, ke, mulai, dibatalkan)."""
    kon = sqlite3.connect(":memory:")
    kon.execute("CREATE TABLE jadwal_pertemuan (id INTEGER PRIMARY KEY, kelompok_id TEXT, order_id TEXT, ke INTEGER, "
                "mulai TEXT, menit INTEGER, dibatalkan INTEGER)")
    for nomor, (kelompok_id, order_id, ke, mulai, dibatalkan) in enumerate(baris, start=1):
        kon.execute("INSERT INTO jadwal_pertemuan VALUES (?, ?, ?, ?, ?, 60, ?)",
                    (nomor, kelompok_id, order_id, ke, mulai, dibatalkan))
    return kon


# --- tenggat otomatis -------------------------------------------------------------------------

def test_tenggat_kamis_ke_selasa_jatuh_senin_pukul_lima_sore_wib():
    # Pertemuan 5 Selasa 15 Des 16.00 WIB (09.00 UTC) -> Senin 14 Des 15.00 WIB (08.00 UTC)
    assert tp.tenggat_otomatis("2026-12-15T09:00:00", KINI) == "2026-12-14T08:00:00"


def test_tenggat_memakai_tanggal_wib_bukan_utc_saat_pertemuan_pagi_buta():
    # 15 Des 06.00 WIB = 14 Des 23.00 UTC: tanggal WIB 15 Des, jadi tenggat tetap 14 Des 15.00 WIB
    assert tp.tenggat_otomatis("2026-12-14T23:00:00", KINI) == "2026-12-14T08:00:00"


def test_tenggat_lintas_bulan_jatuh_di_31_desember():
    # Pertemuan 1 Jan 2027 09.00 WIB (02.00 UTC) -> 31 Des 2026 15.00 WIB
    assert tp.tenggat_otomatis("2027-01-01T02:00:00", KINI) == "2026-12-31T08:00:00"


def test_tenggat_dan_kini_yang_sudah_lewat_ditolak():
    with pytest.raises(ValueError):
        tp.tenggat_otomatis("2026-12-11T09:00:00", "2026-12-10T10:00:00")


def test_tenggat_tepat_sama_dengan_kini_dianggap_sudah_lewat():
    with pytest.raises(ValueError):
        tp.tenggat_otomatis("2026-12-15T09:00:00", "2026-12-14T08:00:00")


@pytest.mark.parametrize("nilai", ["2026-12-15", "bukan-waktu", None, 12])
def test_tenggat_menolak_format_waktu_tidak_sah(nilai):
    with pytest.raises(ValueError):
        tp.tenggat_otomatis(nilai, KINI)


def test_tanggal_tenggat_wib_mengambil_tanggal_kalender_wib():
    assert tp.tanggal_tenggat_wib("2026-12-14T08:00:00") == "2026-12-14"
    assert tp.tanggal_tenggat_wib("2026-12-31T08:00:00") == "2026-12-31"


# --- pertemuan berikutnya dari jadwal ---------------------------------------------------------

def test_pertemuan_berikutnya_mini_mengambil_ke_berikutnya_pada_kelompok_itu():
    kon = _jadwal_memori([
        ("klp_a", None, 4, "2026-12-10T09:00:00", 0),
        ("klp_a", None, 5, "2026-12-15T09:00:00", 0),
        ("klp_b", None, 5, "2026-12-20T09:00:00", 0),
    ])

    assert tp.mulai_berikutnya(kon, "kelompok", "klp_a", 4) == "2026-12-15T09:00:00"


def test_pertemuan_berikutnya_privat_memakai_kolom_order():
    kon = _jadwal_memori([
        (None, "kor_a", 4, "2026-12-10T09:00:00", 0),
        (None, "kor_a", 5, "2026-12-15T09:00:00", 0),
    ])

    assert tp.mulai_berikutnya(kon, "privat", "kor_a", 4) == "2026-12-15T09:00:00"


def test_pertemuan_berikutnya_melewati_yang_dibatalkan():
    kon = _jadwal_memori([
        (None, "kor_a", 4, "2026-12-10T09:00:00", 0),
        (None, "kor_a", 5, "2026-12-15T09:00:00", 1),
        (None, "kor_a", 6, "2026-12-17T09:00:00", 0),
    ])

    assert tp.mulai_berikutnya(kon, "privat", "kor_a", 4) == "2026-12-17T09:00:00"


def test_pertemuan_terakhir_tanpa_tetangga_menghasilkan_none():
    kon = _jadwal_memori([(None, "kor_a", 8, "2027-02-01T09:00:00", 0)])

    assert tp.mulai_berikutnya(kon, "privat", "kor_a", 8) is None
    assert tp.tenggat_pertemuan(kon, "privat", "kor_a", 8, KINI) is None


def test_tenggat_pertemuan_menghitung_dari_tetangga_yang_ada():
    kon = _jadwal_memori([
        (None, "kor_a", 4, "2026-12-10T09:00:00", 0),
        (None, "kor_a", 5, "2026-12-15T09:00:00", 0),
    ])

    assert tp.tenggat_pertemuan(kon, "privat", "kor_a", 4, KINI) == "2026-12-14T08:00:00"


# --- tautan tugas -----------------------------------------------------------------------------

def _tautkan(berkas_path, sesi_id=7, siswa_id=1, tenggat="2026-12-14T08:00:00", ref=KUNCI, mulai=MULAI_PERTEMUAN):
    return tp.tautkan(sesi_id=sesi_id, pertemuan_ref=ref, mulai=mulai, pertemuan_ke=4, siswa_id=siswa_id,
                      tenggat=tenggat, dibuat=KINI, path=berkas_path)


def test_tautan_tugas_dibaca_kembali_dengan_tenggat_dan_nomor_pertemuan(berkas):
    _tautkan(berkas)

    hasil = tp.tugas_untuk_pertemuan(KUNCI, MULAI_PERTEMUAN, 1, path=berkas)

    assert hasil["sesi_id"] == 7
    assert hasil["pertemuan_ke"] == 4
    assert hasil["tenggat"] == "2026-12-14T08:00:00"


def test_tautan_tanpa_tenggat_disimpan_sebagai_kosong_untuk_pertemuan_terakhir(berkas):
    _tautkan(berkas, tenggat=None)

    assert tp.tugas_untuk_pertemuan(KUNCI, MULAI_PERTEMUAN, 1, path=berkas)["tenggat"] is None


def test_satu_pertemuan_satu_anak_hanya_boleh_satu_tugas(berkas):
    _tautkan(berkas, sesi_id=7)

    with pytest.raises(dasar.GalatCatatanSesi):
        _tautkan(berkas, sesi_id=8)


def test_sesi_yang_sama_tidak_boleh_ditautkan_dua_kali(berkas):
    _tautkan(berkas, sesi_id=7, siswa_id=1)

    with pytest.raises(dasar.GalatCatatanSesi):
        _tautkan(berkas, sesi_id=7, siswa_id=2)


def test_tautan_pertemuan_digeser_boleh_punya_tugas_baru(berkas):
    _tautkan(berkas, sesi_id=7, mulai=MULAI_PERTEMUAN)
    _tautkan(berkas, sesi_id=8, mulai="2026-12-11T09:00:00")

    assert tp.tugas_untuk_pertemuan(KUNCI, "2026-12-11T09:00:00", 1, path=berkas)["sesi_id"] == 8


def test_update_dan_delete_tautan_ditolak(berkas):
    _tautkan(berkas)
    kon = sqlite3.connect(str(berkas))
    try:
        with pytest.raises(sqlite3.IntegrityError, match="hanya boleh ditambah"):
            kon.execute("UPDATE tugas_pertemuan SET tenggat = NULL")
        with pytest.raises(sqlite3.IntegrityError, match="hanya boleh ditambah"):
            kon.execute("DELETE FROM tugas_pertemuan")
    finally:
        kon.close()


def test_baca_tautan_tanpa_berkas_tidak_membuat_berkas(berkas):
    assert tp.tugas_untuk_pertemuan(KUNCI, MULAI_PERTEMUAN, 1, path=berkas) is None
    assert not berkas.exists()

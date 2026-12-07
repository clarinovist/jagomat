"""Aturan les: jam menjawab dan sesi mendadak (pengganti guru) dibaca dari pengaturan admin, bukan konstanta.

Bawaan sama dengan perilaku lama (3 jam dan 24 jam). Data sintetis dan DB sementara. Guard penetapan langsung
memakai skenario tawar pengganti dari test_pengganti_tawar_p93.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

import admin_antrean_izin
import admin_kapasitas_keputusan as keputusan
import database
import guru_pengganti
import pengaturan_les as pl
import pengganti_cek
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_pengganti_tawar_p93 import _halaman, _langsung, _tak_berubah, skenario, tawar_hidup  # noqa: F401
from test_sisa_mockup_admin_http import guru_a_luas, jam_tetap, siap  # noqa: F401

MULAI = "2026-12-20T08:00:00"
KINI_TULIS = "2026-11-01T00:00:00"


@pytest.fixture()
def db(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _atur(**isian):
    with database.buka() as kon:
        pl.simpan(kon, isian, "akun_admin", KINI_TULIS)


def _waktu_sebelum(jam_sebelum: float, mulai: str = MULAI) -> str:
    """Waktu baku `jam_sebelum` jam sebelum `mulai` (UTC naif, format baku)."""
    awal = datetime.strptime(mulai[:19], pengganti_cek.FORMAT_BAKU)
    return (awal - timedelta(hours=jam_sebelum)).strftime(pengganti_cek.FORMAT_BAKU)


def test_bawaan_jam_sama_dengan_perilaku_lama(db):
    assert pengganti_cek.jam_ingat() == pengganti_cek.JAM_INGAT == 3
    assert pengganti_cek.jam_mendadak() == pengganti_cek.JAM_MENDADAK == 24
    assert pengganti_cek.mendadak(MULAI, _waktu_sebelum(23.5)) is True
    assert pengganti_cek.mendadak(MULAI, _waktu_sebelum(24)) is False  # tepat 24 jam belum mendadak


def test_jam_ingat_dan_menit_ingat_mengikuti_isian_admin(db):
    _atur(jam_jawab_pengganti="1")
    assert pengganti_cek.jam_ingat() == 1 and pengganti_cek.menit_ingat() == 60


@pytest.mark.parametrize("jam_mendadak, jam_sebelum, hasil", [
    ("6", 10, False),   # diperkecil: 10 jam lagi tidak lagi mendadak (bawaan 24 akan menyebutnya mendadak)
    ("48", 30, True),   # diperbesar: 30 jam lagi sudah mendadak (bawaan 24 tidak)
    ("24", 30, False),  # sama dengan bawaan
])
def test_mendadak_mengikuti_jam_mendadak_yang_berlaku(db, jam_mendadak, jam_sebelum, hasil):
    _atur(jam_mendadak_pengganti=jam_mendadak)
    assert pengganti_cek.jam_mendadak() == int(jam_mendadak)
    assert pengganti_cek.mendadak(MULAI, _waktu_sebelum(jam_sebelum)) is hasil


def test_jam_ingat_mengubah_hitungan_tawaran_yang_lewat(db, monkeypatch):
    monkeypatch.setattr(admin_antrean_izin, "_tawaran_menunggu", lambda: [{"ditawarkan_pada": "2026-12-20T01:00:00"}])
    sekarang = datetime(2026, 12, 20, 3, 0, tzinfo=timezone.utc).timestamp()  # tawaran ini 2 jam lalu
    assert admin_antrean_izin._hitung_tawaran_lewat_ingat(sekarang) == 0  # bawaan 3 jam
    _atur(jam_jawab_pengganti="1")
    assert admin_antrean_izin._hitung_tawaran_lewat_ingat(sekarang) == 1


def _sesi_tawaran(menit: int, *, mendadak: bool = False) -> dict:
    """View satu sesi terdampak dengan satu tawaran belum dijawab; token kosong = form tidak dirender."""
    return {
        "id": 1, "guru_izin": "Guru A", "waktu": "08:00", "jenis": "Private", "perlu": True, "status_teks": "",
        "tawaran": {"diterima": False, "guru_nama": "Guru B", "menit": menit,
                    "token_konfirmasi": None, "token_batal": None},
        "ditolak": [], "calon": [("guru-c", "Guru C")], "mendadak": mendadak,
        "token_ganti": None, "token_tawar": None, "token_ulang": None,
    }


def _kartu(sesi: dict) -> str:
    return keputusan.kartu({"menunggu": [], "ubah": [], "sesi": [sesi], "jumlah": 1})


def test_kartu_menandai_tawaran_lewat_sesuai_jam_ingat_yang_berlaku(db):
    lama = _kartu(_sesi_tawaran(menit=120))  # 2 jam belum dijawab
    assert "tawarkan ke guru lain" not in lama and "kap-tinjau" in lama  # bawaan 3 jam
    _atur(jam_jawab_pengganti="1")
    baru = _kartu(_sesi_tawaran(menit=120))
    assert "· lewat 1 jam, tawarkan ke guru lain" in baru and "kap-izin" in baru
    assert "setelah 1 jam diingatkan di Hari ini" in baru


def test_kartu_sesi_mendadak_menyebut_jam_mendadak_yang_berlaku(db):
    assert "Sesi kurang dari 24 jam lagi" in _kartu(_sesi_tawaran(menit=0, mendadak=True))
    _atur(jam_mendadak_pengganti="6")
    isi = _kartu(_sesi_tawaran(menit=0, mendadak=True))
    assert "Sesi kurang dari 6 jam lagi" in isi and "24 jam" not in isi


@pytest.mark.parametrize("kunci, salah", [
    ("jam_jawab_pengganti", "0"), ("jam_jawab_pengganti", "25"),
    ("jam_mendadak_pengganti", "0"), ("jam_mendadak_pengganti", "73"),
])
def test_jam_pengganti_di_luar_batas_ditolak(kunci, salah):
    with pytest.raises(pl.PengaturanTidakSah):
        pl.ubah_nilai(kunci, salah)


@pytest.mark.parametrize("kunci, batas", [("jam_jawab_pengganti", "24"), ("jam_mendadak_pengganti", "72")])
def test_jam_pengganti_batas_atas_diterima(kunci, batas):
    assert pl.ubah_nilai(kunci, batas) == int(batas)


def test_tetapkan_langsung_ikut_jam_mendadak_yang_diperkecil(skenario):
    s = skenario
    _atur(jam_mendadak_pengganti="6")
    s["jam"].nilai = _waktu_sebelum(10, s["mulai"])
    assert _langsung(s, s["guru_a"], guru_setuju="1") == 409  # 10 jam lagi: sudah tidak mendadak
    _tak_berubah(s)


def test_tetapkan_langsung_ikut_jam_mendadak_yang_diperbesar(skenario):
    s = skenario
    _atur(jam_mendadak_pengganti="48")
    s["jam"].nilai = _waktu_sebelum(30, s["mulai"])
    assert _langsung(s, s["guru_a"], guru_setuju="1") == 303  # 30 jam lagi: mendadak
    assert guru_pengganti.peta()[s["pid"]] == s["guru_a"]


def test_tetapkan_langsung_bawaan_menolak_30_jam_lagi(skenario):
    s = skenario
    s["jam"].nilai = _waktu_sebelum(30, s["mulai"])
    assert _langsung(s, s["guru_a"], guru_setuju="1") == 409
    _tak_berubah(s)


def test_kartu_keputusan_ikut_jam_mendadak_yang_diperbesar(skenario):
    s = skenario
    _atur(jam_mendadak_pengganti="48")
    s["jam"].nilai = _waktu_sebelum(30, s["mulai"])
    isi = _halaman(s)
    assert 'name="guru_setuju"' in isi and "Sesi kurang dari 48 jam lagi" in isi

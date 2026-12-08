"""Riwayat guru: jadwal tetap yang disetujui dan tanggal masuk lembaga (baca saja), digabung dengan jurnal."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_guru_baca as ab  # noqa: E402
import admin_guru_rumah_pages as rumah  # noqa: E402
import guru_jadwal_tetap_dasar as tetap  # noqa: E402

BLOK_SENIN_1500_1800 = "1@900-1080"  # Senin 15.00–18.00 (kanonik)


def _usulan(**ubah):
    baris = {"usulan_id": 7, "blok": BLOK_SENIN_1500_1800, "asal": "guru", "oleh": "guru-contoh",
             "dibuat": "2026-11-28 08:00:00", "putusan": "setuju", "diputus_oleh": "admin-contoh",
             "diputus": "2026-11-29 10:05:00"}
    return {**baris, **ubah}


def _data(jurnal=(), tambahan=(), gagal=False):
    return SimpleNamespace(gagal_jurnal=gagal, jurnal=jurnal, riwayat_tambahan=tuple(tambahan))


def test_usulan_disetujui_jadi_entri_jadwal_tetap_dengan_jam_kanonik():
    # Arrange
    baris = _usulan()

    # Act
    entri = ab._entri_tetap(baris)

    # Assert
    assert entri == {"pada": "2026-11-29 10:05:00", "judul": "Jadwal tetap disetujui",
                     "isi": "Senin 15.00–18.00", "oleh": "admin-contoh"}


def test_usulan_ditolak_atau_belum_diputus_tidak_masuk_riwayat():
    # Arrange
    ditolak = _usulan(putusan="tolak")
    menunggu = _usulan(putusan=None, diputus=None)

    # Act and Assert
    assert ab._entri_tetap(ditolak) is None
    assert ab._entri_tetap(menunggu) is None


def test_jadwal_tak_sah_tidak_membuat_entri_riwayat():
    # Arrange
    rusak = _usulan(blok="bukan-jadwal")

    # Act and Assert
    assert ab._entri_tetap(rusak) is None


def test_galat_baca_jadwal_tetap_berarti_tanpa_entri(monkeypatch):
    # Arrange
    def _rusak(*args, **kwargs):
        raise tetap.GalatTetap(tetap.KIND_UMUM, "Jadwal tetap guru tidak bisa dibaca.")

    monkeypatch.setattr(ab.tetap, "riwayat", _rusak)

    # Act
    hasil = ab._riwayat_tetap("guru-id-1")

    # Assert
    assert hasil == []


def test_masuk_lembaga_dibaca_dari_tabel_anggota_tanpa_menulis():
    # Arrange
    kon = sqlite3.connect(":memory:")
    kon.execute("CREATE TABLE anggota_lembaga (guru TEXT, dibuat TEXT)")
    kon.execute("INSERT INTO anggota_lembaga VALUES ('Guru Ani', '2026-11-14 09:00:00')")

    # Act
    hasil = ab._riwayat_lembaga(kon, "Guru Ani", {"Guru Ani": ("Jagomat", "anggota")})

    # Assert
    assert hasil == [{"pada": "2026-11-14 09:00:00", "judul": "Masuk lembaga Jagomat", "isi": "", "oleh": ""}]


def test_tabel_anggota_belum_ada_berarti_tanpa_entri_masuk_lembaga():
    # Arrange
    kon = sqlite3.connect(":memory:")

    # Act
    hasil = ab._riwayat_lembaga(kon, "Guru Ani", {})

    # Assert
    assert hasil == []


def test_riwayat_urut_terbaru_dahulu_dan_memuat_entri_tambahan():
    # Arrange
    tetap_entri = ab._entri_tetap(_usulan())
    lembaga_entri = {"pada": "2026-11-14 09:00:00", "judul": "Masuk lembaga Jagomat", "isi": "", "oleh": ""}

    # Act
    html = rumah._riwayat(_data(tambahan=[lembaga_entri, tetap_entri]), {})

    # Assert
    assert "Jadwal tetap disetujui · Senin 15.00–18.00" in html and "Masuk lembaga Jagomat" in html
    assert html.index("Jadwal tetap disetujui") < html.index("Masuk lembaga Jagomat")
    assert "29 Nov 2026" in html and "Belum ada riwayat" not in html


def test_riwayat_kosong_tanpa_jurnal_dan_tanpa_entri_tambahan():
    # Act
    html = rumah._riwayat(_data(), {})

    # Assert
    assert "Belum ada riwayat" in html

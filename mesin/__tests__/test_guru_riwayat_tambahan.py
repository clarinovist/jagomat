"""Riwayat guru: jadwal tetap yang disetujui dan tanggal masuk lembaga (baca saja), digabung dengan jurnal.

Waktu dinormalkan ke epoch: jadwal tetap = baku UTC naif, anggota lembaga = WIB naif, jurnal = epoch detik.
"""
from __future__ import annotations

import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_guru_baca as ab  # noqa: E402
import admin_guru_rumah_pages as rumah  # noqa: E402
import guru_jadwal_tetap_dasar as tetap  # noqa: E402

BLOK_SENIN_1500_1800 = "1@900-1080"  # Senin 15.00–18.00 (kanonik)
WIB = timezone(timedelta(hours=7))


def _epoch(*args, zona=timezone.utc):
    return int(datetime(*args, tzinfo=zona).timestamp())


def _usulan(**ubah):
    baris = {"usulan_id": 7, "blok": BLOK_SENIN_1500_1800, "asal": "guru", "oleh": "guru-contoh",
             "dibuat": "2026-11-28T08:00:00", "putusan": "setuju", "diputus_oleh": "admin-contoh",
             "diputus": "2026-11-29T10:05:00"}
    return {**baris, **ubah}


def _data(jurnal=(), tambahan=(), gagal=False):
    return SimpleNamespace(gagal_jurnal=gagal, jurnal=jurnal, riwayat_tambahan=tuple(tambahan))


def test_usulan_disetujui_jadi_entri_jadwal_tetap_dengan_epoch_dari_utc():
    # Arrange
    baris = _usulan()

    # Act
    entri = ab._entri_tetap(baris)

    # Assert
    assert entri == {"pada": _epoch(2026, 11, 29, 10, 5), "judul": "Jadwal tetap disetujui",
                     "isi": "Senin 15.00–18.00", "oleh": "admin-contoh"}


def test_entri_tetap_tampil_dalam_wib_dan_menyebut_jam_jadwal():
    # Arrange
    entri = ab._entri_tetap(_usulan())

    # Act
    html = rumah._li_tambahan(entri, {})

    # Assert
    assert "Jadwal tetap disetujui · Senin 15.00–18.00" in html
    assert "29 Nov 2026, 17.05 WIB" in html and "oleh" in html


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


def test_masuk_lembaga_dibaca_dari_tabel_anggota_sebagai_wib():
    # Arrange
    kon = sqlite3.connect(":memory:")
    kon.execute("CREATE TABLE anggota_lembaga (guru TEXT, dibuat TEXT)")
    kon.execute("INSERT INTO anggota_lembaga VALUES ('Guru Ani', '2026-11-14 09:00:00')")

    # Act
    hasil = ab._riwayat_lembaga(kon, "Guru Ani", {"Guru Ani": ("Jagomat", "anggota")})

    # Assert
    assert hasil == [{"pada": _epoch(2026, 11, 14, 9, 0, zona=WIB), "judul": "Masuk lembaga Jagomat",
                      "isi": "", "oleh": ""}]
    assert "14 Nov 2026, 09.00 WIB" in rumah._li_tambahan(hasil[0], {})


def test_tabel_anggota_belum_ada_berarti_tanpa_entri_masuk_lembaga():
    # Arrange
    kon = sqlite3.connect(":memory:")

    # Act
    hasil = ab._riwayat_lembaga(kon, "Guru Ani", {})

    # Assert
    assert hasil == []


def test_riwayat_urut_terbaru_dahulu_termasuk_jurnal_dan_entri_tambahan():
    # Arrange
    tetap_entri = ab._entri_tetap(_usulan())
    lembaga_entri = {"pada": _epoch(2026, 11, 14, 9, 0, zona=WIB), "judul": "Masuk lembaga Jagomat",
                     "isi": "", "oleh": ""}
    jurnal = (SimpleNamespace(pada=_epoch(2026, 12, 1, 3, 0), aksi="nonaktifkan", oleh="admin-contoh", revisi=2),)

    # Act
    html = rumah._riwayat(_data(jurnal=jurnal, tambahan=[lembaga_entri, tetap_entri]), {})

    # Assert
    posisi = [html.index("Nonaktifkan"), html.index("Jadwal tetap disetujui"), html.index("Masuk lembaga Jagomat")]
    assert posisi == sorted(posisi)
    assert "Belum ada riwayat" not in html


def test_riwayat_kosong_tanpa_jurnal_dan_tanpa_entri_tambahan():
    # Act
    html = rumah._riwayat(_data(), {})

    # Assert
    assert "Belum ada riwayat" in html

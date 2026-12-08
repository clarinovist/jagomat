"""Ringkasan pekan ini di detail guru: hitungan pertemuan, laporan belum terkirim, dan izin tanpa pengganti.

Data SINTETIS dan waktu baku UTC. Store dipalsukan di tes; bagian murni dihitung langsung.
"""

import sqlite3
import sys
from pathlib import Path
from datetime import datetime
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

import admin_guru_pekan as P  # noqa: E402
import admin_guru_rumah_pages as rumah  # noqa: E402
import admin_store  # noqa: E402
import guru_catatan_dasar  # noqa: E402
import jadwal_private_dasar  # noqa: E402
import schema_jadwal  # noqa: E402
import schema_tagihan_catatan  # noqa: E402
from cek_http_kit import AKUN_A, id_akun, server  # noqa: E402,F401
from harian_kit import jam  # noqa: E402,F401
from kelas_http_kit import pasang_skema  # noqa: E402
from test_guru_jadwal_http import _isi_contoh  # noqa: E402

KELAS_A = "klp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
AWAL_PEKAN = "2026-12-06T17:00:00"
AKHIR_PEKAN = "2026-12-13T17:00:00"
AWAL_LAPOR = "2026-11-22T17:00:00"
KINI_SENIN = "2026-12-07T01:00:00"


def _sesi(id_, mulai, status="mendatang", *, pengganti=False, kelompok_id=KELAS_A, order_id=None, ke=1):
    return {"id": id_, "mulai": mulai, "status": status, "pengganti": pengganti,
            "kelompok_id": kelompok_id, "order_id": order_id, "ke": ke, "judul": "Private: Anak %d" % id_}


def _izin(guru_id, tanggal):
    return SimpleNamespace(guru_id=guru_id, tanggal=tanggal)


def test_pertemuan_pekan_ini_menghitung_sesi_tidak_dibatalkan_dalam_pekan():
    # Arrange
    sesi = [
        _sesi(1, "2026-12-07T01:00:00"),
        _sesi(2, "2026-12-08T01:00:00", "dibatalkan"),
        _sesi(3, "2026-12-14T01:00:00"),
        _sesi(4, "2026-12-06T10:00:00", "selesai"),
    ]

    # Act
    hasil = P.hitung_pertemuan_pekan(sesi, AWAL_PEKAN, AKHIR_PEKAN)

    # Assert
    assert hasil == 1


def test_laporan_belum_dikirim_hanya_sesi_selesai_tanpa_catatan_terkirim():
    # Arrange
    sesi = [
        _sesi(1, "2026-12-01T03:00:00", "selesai", ke=3),
        _sesi(2, "2026-12-02T03:00:00", "selesai", ke=4),
        _sesi(3, "2026-12-03T03:00:00", "dibatalkan"),
        _sesi(4, "2026-12-04T03:00:00", "mendatang"),
        _sesi(5, "2026-11-01T03:00:00", "selesai", ke=1),
        _sesi(6, "2026-12-05T03:00:00", "selesai", kelompok_id=None, order_id=None),
    ]
    terkirim = {("klp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa:4", "2026-12-02T03:00:00")}

    # Act
    hasil = P.hitung_laporan_belum(sesi, AWAL_LAPOR, terkirim)

    # Assert
    assert hasil == 1


def test_izin_tanpa_pengganti_menghitung_sesi_izin_disetujui_tanpa_penanganan():
    # Arrange
    izin = {"2026-12-09": _izin("guru-a", "2026-12-09")}
    sesi = [
        _sesi(1, "2026-12-09T01:00:00"),
        _sesi(2, "2026-12-09T05:00:00"),
        _sesi(3, "2026-12-09T06:00:00"),
        _sesi(4, "2026-12-10T01:00:00"),
        _sesi(5, "2026-12-09T07:00:00", "dibatalkan"),
        _sesi(6, "2026-12-09T08:00:00", pengganti=True),
    ]
    penanganan = {
        2: {"cara": "pengganti", "guru_id": "guru-b"},
        3: {"cara": "jadwal_ulang", "guru_id": "guru-a"},
    }

    # Act
    hasil = P.hitung_izin_tanpa_pengganti(sesi, izin, penanganan)

    # Assert
    assert hasil == 1


def test_baca_mengembalikan_none_saat_store_pekan_gagal_dibaca(monkeypatch):
    # Arrange
    def _gagal(*_args):
        raise sqlite3.Error("berkas tidak terbaca")

    monkeypatch.setattr(P, "_ambil_sesi", _gagal)

    # Act
    hasil = P.baca("guru-a", KINI_SENIN)

    # Assert
    assert hasil is None


def test_baca_menggabungkan_hitungan_pekan_laporan_dan_izin(monkeypatch):
    # Arrange
    sesi = [
        _sesi(1, "2026-12-07T01:00:00"),
        _sesi(2, "2026-12-05T03:00:00", "selesai", ke=2),
    ]
    monkeypatch.setattr(P, "_ambil_sesi", lambda guru_id, awal, akhir, kini: sesi)
    monkeypatch.setattr(P, "_izin_setuju_sejak", lambda guru_id, awal: {})
    monkeypatch.setattr(P, "_pertemuan_terkirim", lambda awal: set())
    monkeypatch.setattr(P.guru_izin, "penanganan", lambda: {})

    # Act
    hasil = P.baca("guru-a", KINI_SENIN)

    # Assert
    assert (hasil.pertemuan_pekan_ini, hasil.laporan_belum_dikirim, hasil.izin_tanpa_pengganti) == (1, 1, 0)
    assert len(hasil.pertemuan) == 1  # sesi 5 Des berada di pekan sebelumnya


def test_baca_memuat_baris_pertemuan_dengan_status_dan_tanda_izin(monkeypatch):
    # Arrange
    sesi = [_sesi(1, "2026-12-07T01:00:00"), _sesi(2, "2026-12-08T01:00:00", "dibatalkan")]
    monkeypatch.setattr(P, "_ambil_sesi", lambda guru_id, awal, akhir, kini: sesi)
    monkeypatch.setattr(P, "_izin_setuju_sejak", lambda guru_id, awal: {"2026-12-08": _izin(guru_id, "2026-12-08")})
    monkeypatch.setattr(P, "_pertemuan_terkirim", lambda awal: set())
    monkeypatch.setattr(P.guru_izin, "penanganan", lambda: {})

    # Act
    hasil = P.baca("guru-a", KINI_SENIN)

    # Assert
    assert [p.status for p in hasil.pertemuan] == ["mendatang", "dibatalkan"]
    assert [p.izin for p in hasil.pertemuan] == [False, True]
    assert hasil.izin_pekan_ini == 1
    assert hasil.pertemuan[0].wib.hour == 8  # 01.00 UTC = 08.00 WIB


def test_kartu_pekan_menampilkan_waktu_kelas_status_dan_tombol_ketersediaan():
    # Arrange
    baris = (
        P.PertemuanPekan(wib=datetime(2026, 12, 7, 8, 0), judul="Private: Anak Uji", status="mendatang",
                         izin=False, butuh_pengganti=False),
        P.PertemuanPekan(wib=datetime(2026, 12, 10, 16, 0), judul="Mini Class: Kelas Pagi", status="mendatang",
                         izin=True, butuh_pengganti=True),
    )
    data = SimpleNamespace(pekan=P.RingkasPekan(2, 0, 0, pertemuan=baris, izin_pekan_ini=1))

    # Act
    isi = rumah._kartu_pekan(data)

    # Assert
    assert "Sen 7 Des, 08.00" in isi and "Private · Anak Uji" in isi and ">terjadwal<" in isi
    assert "Kamis 10 Des" not in isi and "Kam 10 Des, 16.00" in isi and "izin · cari pengganti" in isi
    assert "Buka Ketersediaan guru" in isi


def test_stat_pekan_menampilkan_belum_terbaca_saat_ringkasan_tidak_ada():
    # Act
    isi = rumah._stat_pekan(None)

    # Assert
    assert "Pertemuan pekan ini" in isi and "belum terbaca" in isi


def test_butir_pekan_memuat_laporan_saat_ada_sesi_belum_terkirim():
    # Arrange
    ringkas = P.RingkasPekan(pertemuan_pekan_ini=3, laporan_belum_dikirim=2, izin_tanpa_pengganti=0)

    # Act
    butir = rumah._butir_pekan(ringkas)

    # Assert
    assert [judul for judul, _ in butir] == ["Laporan belum dikirim"]
    assert "2 sesi selesai" in butir[0][1]


def test_butir_pekan_memuat_izin_tanpa_pengganti_saat_ada_pertemuan():
    # Arrange
    ringkas = P.RingkasPekan(pertemuan_pekan_ini=0, laporan_belum_dikirim=0, izin_tanpa_pengganti=1)

    # Act
    butir = rumah._butir_pekan(ringkas)

    # Assert
    assert [judul for judul, _ in butir] == ["Izin tanpa pengganti"]


def test_butir_pekan_kosong_saat_belum_terbaca_atau_tidak_ada_masalah():
    # Act / Assert
    assert rumah._butir_pekan(None) == []
    assert rumah._butir_pekan(P.RingkasPekan(3, 0, 0)) == []


def test_laporan_belum_dikirim_melewati_sesi_dengan_kunci_tidak_sah():
    # Arrange
    sesi = [
        _sesi(1, "2026-12-01T03:00:00", "selesai", ke=3),
        _sesi(2, "2026-12-02T03:00:00", "selesai", kelompok_id="bukan-id", ke=3),
        _sesi(3, "2026-12-03T03:00:00", "selesai", ke=9),
    ]

    # Act
    hasil = P.hitung_laporan_belum(sesi, AWAL_LAPOR, set())

    # Assert
    assert hasil == 1


@pytest.fixture()
def jadwal_siap(server, jam, tmp_path, monkeypatch):
    monkeypatch.setenv(guru_catatan_dasar.ENV_DB, str(tmp_path / "catatan-uji.db"))
    monkeypatch.setenv(jadwal_private_dasar.ENV_BERKAS_DB, str(tmp_path / "jadwal-private-uji.db"))
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


def test_baca_dengan_jadwal_sungguhan_menghitung_pertemuan_pekan_ini(server, jadwal_siap, jam):
    # Arrange
    kini = "2026-11-24T01:55:00"
    jam.nilai = kini

    # Act
    hasil = P.baca(id_akun(AKUN_A), kini)

    # Assert
    assert hasil is not None and hasil.pertemuan_pekan_ini >= 1


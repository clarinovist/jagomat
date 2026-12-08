"""Kartu Laporan (P9-6): "Pemasukan per bulan" dan "Honor guru per bulan", baca-saja, data sintetis.

Tiap kartu dibaca terpisah. Galat baca menjadi pesan di kartu (halaman tetap 200). Tanpa tulis, nama guru, atau kontak.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import re

import pytest

import admin_laporan_baca as laporan
import admin_laporan_pages as ui
import admin_pemasukan as pemasukan
import admin_store
import database
import harian_langganan_putusan as hp
import harian_langganan_store as hs
import kelas_kit as kk
from admin_transfer_kit import login_admin, minta_admin
from kelas_kit import db_kelas, kon_kelas  # noqa: F401
from pesanan_http_kit import jam, keluarga, server, tertutup  # noqa: F401
from pesanan_kit import buat as peta_buat, terapkan as peta_terapkan
from pesanan_transfer_http_kit import transfer  # noqa: F401

UTC = timezone.utc
SEKARANG = datetime(2026, 12, 2, 5, 0, tzinfo=UTC).timestamp()  # 2 Des 2026 12.00 WIB
ADMIN = "admin_sintetis"


@pytest.fixture
def belajar(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    with database.buka(jalur) as kon:
        yield kon


def _anak(kon, nama="Anak Uji"):
    siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", (nama,)).lastrowid
    kon.commit()
    return siswa


def _baku(epoch) -> str:
    return datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%dT%H:%M:%S")


def _harian_lunas(kon, dibuat, unggah, putus, nama="Anak Uji"):
    siswa = _anak(kon, nama)
    tagihan = hs.buat_tagihan(kon, siswa, "bulanan", dibuat)
    bukti = hs.catat_bukti(kon, siswa, "image/png", 100, "%064x" % (siswa + 1), "%032x" % (siswa + 1), unggah)
    hp.setujui(kon, tagihan["order_id"], ADMIN, putus, bukti_dilihat=bukti["bukti_id"])
    return tagihan


def _harian_belum_disetujui(kon, dibuat, unggah, nama="Anak Uji"):
    """Tagihan belum dibayar (tanpa bukti) bila `unggah` None; dengan bukti tetapi belum disetujui bila ada."""
    siswa = _anak(kon, nama)
    tagihan = hs.buat_tagihan(kon, siswa, "bulanan", dibuat)
    if unggah is not None:
        hs.catat_bukti(kon, siswa, "image/png", 100, "%064x" % (siswa + 1), "%032x" % (siswa + 1), unggah)
    return tagihan


# --- fungsi murni: bulan WIB dan jendela enam bulan -------------------------------------------


def test_bulan_wib_memakai_batas_wib_bukan_utc():
    assert pemasukan.bulan_wib("2026-11-30T17:30:00") == (2026, 12)  # 1 Des 00.30 WIB
    assert pemasukan.bulan_wib("2026-11-30T16:30:00") == (2026, 11)  # 30 Nov 23.30 WIB
    assert pemasukan.bulan_wib(None) is None
    assert pemasukan.bulan_wib("tidak-sah") is None


def test_bulan_mundur_enam_bulan_terbaru_dulu_dan_melintasi_tahun():
    awal_tahun = datetime(2026, 2, 3, 5, 0, tzinfo=UTC).timestamp()
    assert pemasukan.bulan_mundur(SEKARANG, 6) == (
        (2026, 12), (2026, 11), (2026, 10), (2026, 9), (2026, 8), (2026, 7))
    assert pemasukan.bulan_mundur(awal_tahun, 6) == (
        (2026, 2), (2026, 1), (2025, 12), (2025, 11), (2025, 10), (2025, 9))


def test_hitung_per_bulan_menjumlah_lunas_per_bulan_wib_dan_abaikan_sisanya():
    pasangan = (
        (49_000, "2026-11-30T17:30:00"),   # 1 Des 00.30 WIB: Des
        (39_000, "2026-12-01T18:00:00"),   # 2 Des 01.00 WIB: Des
        (640_000, "2026-11-30T16:30:00"),  # 30 Nov 23.30 WIB: Nov
        (100_000, "2026-06-15T03:00:00"),  # di luar enam bulan
        (None, "2026-12-01T10:00:00"),     # nominal hilang tidak dihitung
        (55_000, "tidak-sah"),             # waktu tidak sah tidak dihitung
    )

    hasil = pemasukan.hitung_per_bulan(pasangan, SEKARANG, 6)

    assert [(b.tahun, b.bulan, b.total, b.jumlah) for b in hasil] == [
        (2026, 12, 88_000, 2), (2026, 11, 640_000, 1), (2026, 10, 0, 0),
        (2026, 9, 0, 0), (2026, 8, 0, 0), (2026, 7, 0, 0)]


# --- pemasukan dengan ledger sintetis (tiga jenis, batas bulan WIB, belum disetujui) ----------


def test_pemasukan_per_bulan_menjumlah_tiga_jenis_dan_abaikan_belum_disetujui(db_kelas, kon_kelas, belajar):
    # Peta: lunas 1 Des 00.30 WIB (Des); belum dibayar (tidak ikut).
    masuk = peta_buat(kon_kelas, 1, siswa=1, sekarang="2026-11-30T17:30:00")
    peta_terapkan(kon_kelas, masuk, 1, sekarang="2026-11-30T17:30:00", transaction_id="trx-masuk")
    peta_buat(kon_kelas, 2, siswa=2, sekarang="2026-11-30T16:30:00")
    # Latihan Harian: lunas 2 Des 01.00 WIB (Des) dan 10 Agu 2026 (Agu); belum bayar dan menunggu bukti (tidak ikut).
    harian_des = _harian_lunas(belajar, "2026-12-01T17:50:00", "2026-12-01T17:55:00", "2026-12-01T18:00:00")
    harian_agu = _harian_lunas(belajar, "2026-08-10T02:00:00", "2026-08-10T02:05:00", "2026-08-10T03:00:00",
                               nama="Anak Dua")
    _harian_belum_disetujui(belajar, "2026-12-01T10:00:00", None, nama="Anak Tiga")
    _harian_belum_disetujui(belajar, "2026-12-01T11:00:00", "2026-12-01T11:05:00", nama="Anak Empat")
    # Paket Belajar: lunas 2 Des 08.00 WIB (Des), 30 Nov 23.30 WIB (Nov), dan 30 Jun 2026 (di luar enam bulan).
    kelas_des = kk.lunas(kon_kelas, siswa=3, paket="private", n=3,
                         sekarang="2026-12-02T00:00:00", putus="2026-12-02T01:00:00")
    kelas_nov = kk.lunas(kon_kelas, siswa=4, paket="mini", n=4,
                         sekarang="2026-11-30T16:00:00", putus="2026-11-30T16:30:00")
    # Bukti Juni diunggah pada Juni: tagihan lama sudah kedaluwarsa pada tanggal unggah bawaan kit.
    tagihan_jun, bukti_jun = kk.menunggu(kon_kelas, siswa=5, paket="mini", n=5,
                                         sekarang="2026-06-30T16:00:00", unggah_pada="2026-06-30T16:10:00")
    kk.setuju(kon_kelas, tagihan_jun, bukti_jun, sekarang="2026-06-30T16:30:00")

    hasil = laporan.kartu_pemasukan(db_kelas, SEKARANG)

    assert hasil.galat == ""
    assert [(b.label, b.total, b.jumlah) for b in hasil.baris] == [
        ("Des 2026", 49_000 + harian_des["nominal_transfer"] + kelas_des.total, 3),
        ("Nov 2026", kelas_nov.total, 1),
        ("Okt 2026", 0, 0),
        ("Sep 2026", 0, 0),
        ("Agu 2026", harian_agu["nominal_transfer"], 1),
        ("Jul 2026", 0, 0),
    ]


def test_baca_lunas_menandai_terpotong_bila_satu_jenis_mencapai_batas(db_kelas, kon_kelas, belajar):
    for n, jam_putus in ((1, "2026-11-30T16:30:00"), (2, "2026-11-29T16:30:00")):
        kk.lunas(kon_kelas, siswa=n, paket="mini", n=n, sekarang=jam_putus, putus=jam_putus)

    terpotong = pemasukan.baca_lunas(db_kelas, SEKARANG, batas=1)
    utuh = pemasukan.baca_lunas(db_kelas, SEKARANG, batas=5)

    assert terpotong.terpotong is True
    assert utuh.terpotong is False
    assert len(utuh.pasangan) == 2


def test_kartu_pemasukan_galat_baca_menjadi_pesan_dan_tidak_nol(db_kelas, monkeypatch):
    def gagal(*_a, **_k):
        raise admin_store.StoreBelumSiap("pembayaran sibuk")

    monkeypatch.setattr(pemasukan, "baca_lunas", gagal)
    hasil = laporan.kartu_pemasukan(db_kelas, SEKARANG)
    assert hasil.baris == () and hasil.galat != ""


def test_kartu_pemasukan_terpotong_menjadi_pesan_bukan_angka_parsial(db_kelas, kon_kelas, belajar, monkeypatch):
    kk.lunas(kon_kelas, siswa=1, paket="mini", n=1, sekarang="2026-11-30T16:30:00", putus="2026-11-30T16:30:00")
    kk.lunas(kon_kelas, siswa=2, paket="mini", n=2, sekarang="2026-11-29T16:30:00", putus="2026-11-29T16:30:00")
    monkeypatch.setattr(laporan, "BATAS_PEMASUKAN", 1)

    hasil = laporan.kartu_pemasukan(db_kelas, SEKARANG)

    assert hasil.baris == () and hasil.galat != ""


# --- honor per bulan dengan sumber sintetis --------------------------------------------------


@contextmanager
def _buka_kosong(_path):
    yield None, None


@pytest.fixture
def honor_sintetis(monkeypatch):
    monkeypatch.setattr(laporan, "_buka_jadwal_kelas", _buka_kosong)
    monkeypatch.setattr(laporan.hd, "aktif", lambda: True)

    def pasang(per_periode):
        def hitung_semua(_kon_j, _kon_k, periode, **_k):
            return per_periode.get(periode, {})
        monkeypatch.setattr(laporan.hitung, "hitung_semua", hitung_semua)

    return pasang


def test_honor_per_bulan_menjumlah_semua_guru_tanpa_nama(honor_sintetis):
    honor_sintetis({
        "2026-12": {"g1": {"nama_guru": "Guru Sintetis A", "total_rupiah": 300_000},
                    "g2": {"nama_guru": "Guru Sintetis B", "total_rupiah": 200_000}},
        "2026-11": {"g1": {"nama_guru": "Guru Sintetis A", "total_rupiah": 150_000}},
    })

    kartu = laporan.kartu_honor(None, SEKARANG)

    assert kartu.galat == "" and kartu.nonaktif is False
    assert [(b.label, b.total) for b in kartu.baris] == [
        ("Des 2026", 500_000), ("Nov 2026", 150_000), ("Okt 2026", 0),
        ("Sep 2026", 0), ("Agu 2026", 0), ("Jul 2026", 0)]
    assert "Guru Sintetis" not in repr(kartu)
    assert [b.guru for b in kartu.baris] == [2, 1, 0, 0, 0, 0]


def test_honor_galat_baca_menjadi_pesan_bukan_nol(monkeypatch):
    monkeypatch.setattr(laporan.hd, "aktif", lambda: True)
    monkeypatch.setattr(laporan, "_buka_jadwal_kelas", _buka_kosong)

    def gagal(*_a, **_k):
        raise admin_store.StoreBelumSiap("jadwal sibuk")

    monkeypatch.setattr(laporan.hitung, "hitung_semua", gagal)
    kartu = laporan.kartu_honor(None, SEKARANG)
    assert kartu.baris == () and kartu.galat != ""


def test_honor_saat_modul_mati_tidak_membaca_sumber(monkeypatch):
    monkeypatch.setattr(laporan.hd, "aktif", lambda: False)

    def tidak_boleh(*_a, **_k):
        raise AssertionError("sumber honor tidak boleh dibaca saat modul mati")

    monkeypatch.setattr(laporan, "_buka_jadwal_kelas", tidak_boleh)
    kartu = laporan.kartu_honor(None, SEKARANG)
    assert kartu.nonaktif is True and kartu.baris == () and kartu.galat == ""


# --- render kartu ----------------------------------------------------------------------------


def test_tabel_pemasukan_memakai_rupiah_dan_label_kolom_untuk_kartu_hp():
    pemasukan_kartu = laporan.Kartu(baris=(laporan.BarisBulan("Des 2026", 88_000, 2),))

    isi = ui.halaman(pemasukan_kartu, laporan.Kartu(nonaktif=True))

    assert "Rp88.000" in isi
    assert 'class="admin-tabel admin-tabel-kartu"' in isi
    assert 'data-l="Pemasukan"' in isi and 'data-l="Pembayaran"' in isi
    assert "Modul honor sedang mati" in isi and 'href="/admin/sakelar"' in isi


def test_kartu_galat_memakai_pesan_alert_bukan_tabel_kosong():
    isi = ui.halaman(laporan.Kartu(galat=laporan.PESAN_GALAT), laporan.Kartu(galat=laporan.PESAN_GALAT_HONOR))

    assert isi.count('role="alert"') == 2
    assert "<table" not in isi
    assert laporan.PESAN_GALAT in isi and laporan.PESAN_GALAT_HONOR in isi
    assert "Laporan tidak bisa dimuat" in isi and "Honor tidak bisa dimuat" in isi
    assert ">Coba lagi</a>" in isi and 'href="/admin/laporan"' in isi


def test_tabel_honor_menampilkan_kolom_guru_tanpa_nama():
    honor = laporan.Kartu(baris=(laporan.BarisBulan("Des 2026", 500_000, guru=2,
                                                    nama_penuh="Desember 2026", berjalan=True),))

    isi = ui.halaman(_pemasukan_enam_bulan(), honor)

    assert 'data-l="Guru"' in isi and "Desember 2026 (berjalan)" in isi
    assert '<td data-angka data-l="Guru">2</td>' in isi
    assert "Guru Sintetis" not in isi


def test_tata_letak_dua_kartu_berdampingan_dan_subjudul_enam_bulan():
    isi = ui.halaman(_pemasukan_enam_bulan(), laporan.Kartu(nonaktif=True))

    assert 'grid-template-columns:repeat(auto-fit' in isi
    assert "enam bulan terakhir (WIB)" in ui.SUBJUDUL


# --- HTTP ------------------------------------------------------------------------------------


def test_halaman_laporan_menampilkan_dua_kartu_dan_bukan_kartu_kosong_lama(transfer):
    admin = login_admin(transfer)
    kode, isi, _header = minta_admin(transfer, "/admin/laporan", admin)
    assert kode == 200
    assert "Laporan tidak bisa dimuat" in isi and "Honor guru per bulan" in isi
    assert "Belum ada laporan" not in isi
    assert "Modul honor sedang mati" in isi  # sakelar honor bawaan mati


def test_http_galat_pemasukan_menjadi_pesan_di_kartu_dan_halaman_200(transfer, monkeypatch):
    def gagal(*_a, **_k):
        raise admin_store.StoreBelumSiap("pembayaran sibuk")

    monkeypatch.setattr(pemasukan, "baca_lunas", gagal)
    admin = login_admin(transfer)
    kode, isi, _header = minta_admin(transfer, "/admin/laporan", admin)
    assert kode == 200
    assert laporan.PESAN_GALAT in isi and 'role="alert"' in isi
    assert "Honor guru per bulan" in isi


# --- grafik batang pemasukan (angka sama dengan tabel) -----------------------------------------


def _pemasukan_enam_bulan():
    return laporan.Kartu(baris=(
        laporan.BarisBulan("Des 2026", 160_000, 2),
        laporan.BarisBulan("Nov 2026", 640_000, 1),
        laporan.BarisBulan("Okt 2026", 0, 0),
        laporan.BarisBulan("Sep 2026", 0, 0),
        laporan.BarisBulan("Agu 2026", 0, 0),
        laporan.BarisBulan("Jul 2026", 0, 0),
    ))


def _tinggi_batang(isi, label):
    cocok = re.search(r'aria-label="%s: [^"]*" style="height:([0-9.]+)%%"' % re.escape(label), isi)
    assert cocok, label
    return cocok.group(1)


def test_grafik_pemasukan_memakai_angka_yang_sama_dengan_tabel():
    kartu = _pemasukan_enam_bulan()

    isi = ui.halaman(kartu, laporan.Kartu(nonaktif=True))

    assert 'aria-label="Des 2026: Rp160.000"' in isi and 'aria-label="Nov 2026: Rp640.000"' in isi
    assert ">Rp160.000</td>" in isi and ">Rp640.000</td>" in isi
    assert 'role="group" aria-label="Grafik pemasukan per bulan"' in isi


def test_tinggi_batang_sebanding_dengan_bulan_terbesar_dan_nol_tetap_nol():
    isi = ui.halaman(_pemasukan_enam_bulan(), laporan.Kartu(nonaktif=True))

    assert _tinggi_batang(isi, "Nov 2026") == "100.0"
    assert _tinggi_batang(isi, "Des 2026") == "25.0"
    assert _tinggi_batang(isi, "Okt 2026") == "0.0"


def test_bulan_nol_tetap_tampil_sebagai_batang_dan_label():
    isi = ui.halaman(_pemasukan_enam_bulan(), laporan.Kartu(nonaktif=True))

    assert isi.count('class="admin-grafik-batang"') == 6
    assert 'aria-label="Jul 2026: Rp0"' in isi
    assert '<span class="admin-grafik-label" aria-hidden="true">Jul</span>' in isi


def test_grafik_semua_bulan_nol_tidak_membagi_nol():
    kosong = laporan.Kartu(baris=tuple(
        laporan.BarisBulan(label, 0, 0)
        for label in ("Des 2026", "Nov 2026", "Okt 2026", "Sep 2026", "Agu 2026", "Jul 2026")))

    grafik = ui._grafik(kosong)

    assert grafik.count('class="admin-grafik-batang"') == 6
    assert _tinggi_batang(grafik, "Des 2026") == "0.0"


def test_pemasukan_semua_nol_tampil_keadaan_kosong_bukan_grafik():
    kosong = laporan.Kartu(baris=tuple(laporan.BarisBulan(label, 0, 0) for label in ("Des 2026", "Nov 2026")))

    isi = ui.halaman(kosong, laporan.Kartu(nonaktif=True))

    assert "Belum ada pemasukan" in isi and 'class="admin-grafik"' not in isi


def test_bulan_bernilai_kecil_mendapat_tinggi_minimum():
    assert ui.tinggi_batang_persen(1, 10_000_000) == ui.TINGGI_BATANG_MIN_PERSEN
    assert ui.tinggi_batang_persen(0, 5) == 0.0
    assert ui.tinggi_batang_persen(5, 0) == 0.0
    assert ui.tinggi_batang_persen(640_000, 640_000) == 100.0


def test_grafik_hanya_di_kartu_pemasukan_dan_hilang_saat_galat():
    honor = laporan.Kartu(baris=(laporan.BarisBulan("Des 2026", 500_000),))

    isi = ui.halaman(_pemasukan_enam_bulan(), honor)
    galat = ui.halaman(laporan.Kartu(galat=laporan.PESAN_GALAT), honor)

    assert isi.count('class="admin-grafik"') == 1
    assert 'class="admin-grafik"' not in galat


def test_css_grafik_terpasang_di_gaya_admin():
    from admin_style import GAYA_ADMIN

    assert ".admin-grafik-batang {" in GAYA_ADMIN

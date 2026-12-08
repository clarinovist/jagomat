"""Ikut mockup Hari ini (G1, 9 Des 2026): umur "N jam" di bawah 24 jam dan angka "—" selama antrean galat.

Data SINTETIS. Murni render dan hitungan waktu; tanpa DB dan tanpa I/O.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_antrean as A  # noqa: E402
import admin_antrean_pages as AP  # noqa: E402
import admin_hari_ini as H  # noqa: E402

UTC = timezone.utc
RUTE = "/admin/pesanan/verifikasi?order=ord_" + "a" * 32


def _item(umur_hari, umur_jam=None):
    return AP.ItemAntrean(tingkat="mendesak", judul="Bukti transfer", deskripsi="Rp4.280.000", jalur=RUTE,
                          cta="Periksa", ref_awalan="Order", ref="ORD-1", umur_hari=umur_hari, umur_jam=umur_jam)


def _ringkas_berangka():
    return H.RingkasHariIni(
        pemasukan=H.Kartu(nilai=4_280_000, uang=True, keterangan="9 pembayaran lunas"),
        paket_aktif=H.Kartu(nilai=23),
        paket_habis=H.Kartu(nilai=4),
    )


def test_umur_di_bawah_24_jam_menampilkan_jumlah_jam():
    assert "5 jam" in H._umur(_item(0, 5), False)


def test_umur_di_bawah_1_jam_tetap_hari_ini():
    isi = H._umur(_item(0, 0), False)
    assert "Hari ini" in isi and "jam" not in isi


def test_umur_satu_hari_atau_lebih_tetap_hitungan_hari():
    assert "2 hari" in H._umur(_item(2, 50), False)


def test_bukti_lewat_24_jam_di_bawah_48_jam_ditulis_dalam_jam_seperti_mockup():
    assert "lewat 24 jam · 26 jam" in H._umur(_item(1, 26), True)
    isi = H._umur(_item(1, 30), False)
    assert "30 jam" in isi and "hari" not in isi


def test_umur_jam_dihitung_dari_waktu_unggah_utc():
    sekarang = datetime(2026, 12, 8, 13, 30, tzinfo=UTC).timestamp()
    assert A._umur_jam("2026-12-08T10:00:00Z", sekarang) == 3


def test_galat_antrean_menampilkan_angka_strip_tanpa_nilai_terakhir():
    isi = H.render(_ringkas_berangka(), antrean=None, galat_antrean=True)
    assert "4.280.000" not in isi and ">23<" not in isi
    assert "<strong>—</strong>" in isi and "Antrean tidak bisa dimuat" in isi


def test_tanpa_galat_angka_tetap_tampil():
    isi = H.render(_ringkas_berangka(), antrean=AP.AntreanAdmin())
    assert "4.280.000" in isi

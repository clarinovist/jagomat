"""T4c-4 (KP-35): kartu "Yang terjadi otomatis" + tanggal terakhir mengajar di konfirmasi Nonaktifkan guru.

Data sintetis. Setiap baris kartu harus sama dengan perilaku kode (login langsung dicabut, draf serah terima ditinjau admin,
orang tua belum dikabari otomatis). Hanya membaca: halaman tidak menulis jadwal maupun berkas akun.
"""
from __future__ import annotations

import admin_guru_serah as sr
import admin_guru_serah_pages as srui
import admin_guru_status_http as st
import auth
import guru_honor_dasar
import guru_notifikasi_dasar
import guru_status
from admin_pesanan_kit import minta_admin
from cek_http_kit import AKUN_ADMIN
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_admin_guru_serah import (  # noqa: F401
    KINI, NONAKTIFKAN, _baris_ganti, _id, _item, _jadwal_tetap, _mini_di, _tempatkan, admin, siap,
)
from test_sisa_mockup_admin_http import admin_store_buka


def _terakhir(guru="guru-b", kini=KINI):
    with admin_store_buka() as kon:
        return sr.terakhir_mengajar(kon, _id(guru), kini)


def test_terakhir_mengajar_hanya_pertemuan_yang_sudah_mulai(siap, admin):
    _tempatkan(siap, admin)
    pertemuan = _item().pertemuan
    assert _terakhir() is None                                     # belum ada yang mulai
    assert _terakhir(kini=pertemuan[2][1]) == pertemuan[2][1]       # tiga sudah mulai -> yang ke-3
    assert _terakhir(kini="2027-12-31T00:00:00") == pertemuan[-1][1]
    assert _terakhir("guru-x", kini="2027-12-31T00:00:00") is None   # guru lain tidak ikut


def test_terakhir_mengajar_mengikuti_guru_efektif_setelah_pindah(siap, admin):
    from test_admin_guru_serah import _pindah
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    pertemuan = _item().pertemuan
    kini = pertemuan[1][1]                                          # dua sudah diajar guru-b
    assert _pindah(oid, _id("guru-x"), kini=kini) == 6
    akhir = "2027-12-31T00:00:00"
    assert _terakhir(kini=akhir) == pertemuan[1][1]                  # guru-b berhenti di pertemuan ke-2
    assert _terakhir("guru-x", kini=akhir) == pertemuan[-1][1]


def test_terakhir_mengajar_mini_ikut_guru_kelompok(siap, admin):
    mulai = "2026-11-26T08:00:00"
    _mini_di("guru-b", mulai)
    assert _terakhir(kini=mulai) == mulai                           # pertemuan pertama kelompok tepat saat kini
    assert _terakhir(kini="2027-12-31T00:00:00") > mulai            # pertemuan kelompok berikutnya ikut


def test_kartu_otomatis_baris_jujur_dan_ikut_sakelar():
    penuh = srui.kartu_otomatis("Kam 26 Nov 15.00", terbaca=True, tanggal_bayar=5, serah_aktif=True)
    assert srui.COPY_JUDUL_OTOMATIS in penuh
    assert "Tanggal terakhir mengajar: Kam 26 Nov 15.00 WIB." in penuh
    assert srui.COPY_LOGIN in penuh and srui.COPY_WA in penuh
    assert "dibayar tanggal 5 bulan berikutnya" in penuh and "Draf serah terima" in penuh
    hemat = srui.kartu_otomatis(None, terbaca=True, tanggal_bayar=None, serah_aktif=False)
    assert srui.COPY_BELUM_MENGAJAR in hemat and "Honor" not in hemat and "serah terima" not in hemat
    gagal = srui.kartu_otomatis(None, terbaca=False, tanggal_bayar=None, serah_aktif=False)
    assert srui.COPY_TERAKHIR_GALAT in gagal
    assert "<b>" not in srui.kartu_otomatis("<b>", terbaca=True, tanggal_bayar=None, serah_aktif=False)


def test_konfirmasi_memuat_kartu_dan_tautan_draf_tanpa_tulis(siap, admin, monkeypatch):
    monkeypatch.setattr(guru_notifikasi_dasar, "aktif", lambda: True)
    monkeypatch.setattr(guru_honor_dasar, "aktif", lambda: True)
    oid = _tempatkan(siap, admin)
    _jadwal_tetap("guru-x")
    sebelum = (_baris_ganti(), auth.BERKAS_SANDI.read_bytes())

    kode, isi, _ = minta_admin(siap, "%s?id=%s" % (NONAKTIFKAN, _id("guru-b")), admin)

    assert kode == 200
    assert srui.COPY_JUDUL_OTOMATIS in isi and srui.COPY_BELUM_MENGAJAR in isi
    assert "dibayar tanggal" in isi
    assert 'href="/admin/kelas/serah-terima?order_id=%s"' % oid in isi
    assert (_baris_ganti(), auth.BERKAS_SANDI.read_bytes()) == sebelum


def test_konfirmasi_sakelar_mati_tanpa_baris_honor_dan_draf(siap, admin, monkeypatch):
    monkeypatch.setattr(guru_notifikasi_dasar, "aktif", lambda: False)
    monkeypatch.setattr(guru_honor_dasar, "aktif", lambda: False)
    _tempatkan(siap, admin)

    _kode, isi, _ = minta_admin(siap, "%s?id=%s" % (NONAKTIFKAN, _id("guru-b")), admin)

    assert srui.COPY_JUDUL_OTOMATIS in isi
    assert "dibayar tanggal" not in isi and "/admin/kelas/serah-terima" not in isi


def test_riwayat_tak_terbaca_kartu_netral_halaman_tetap_tampil(siap, admin, monkeypatch, caplog):
    import sqlite3

    def gagal(*_a, **_k):
        raise sqlite3.OperationalError("rusak guru-b")
    monkeypatch.setattr(sr, "terakhir_mengajar", gagal)

    kode, isi, _ = minta_admin(siap, "%s?id=%s" % (NONAKTIFKAN, _id("guru-b")), admin)

    assert kode == 200 and srui.COPY_TERAKHIR_GALAT in isi
    assert "OperationalError" in caplog.text and "rusak guru-b" not in caplog.text


def test_aktifkan_kembali_tanpa_kartu_otomatis(siap, admin):
    akun = auth.cari_akun("guru-x")
    guru_status.nonaktifkan(akun["id_akun"], auth.revisi_auth(akun), _id(AKUN_ADMIN[0]), 1_800_000_000)
    kode, isi, _ = minta_admin(siap, "/admin/guru/aktifkan?id=%s" % _id("guru-x"), admin)
    assert kode == 200 and srui.COPY_JUDUL_OTOMATIS not in isi
    assert st  # modul rute dimuat

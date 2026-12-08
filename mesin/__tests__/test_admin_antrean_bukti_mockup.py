"""Baris bukti menunggu di Hari ini: judul "<jenis> · <anak> (#sid)" dan sub "Rp… · diunggah ulang · PDF" (mockup)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

import admin_antrean as A
import admin_antrean_nama
import admin_pembayaran_semua as semua
import admin_transfer_menunggu as TM
from pesanan_transfer_pages import rupiah

ORDER_ID = "kor_" + "a" * 32
SEKARANG = datetime(2026, 12, 1, 10, tzinfo=timezone.utc).timestamp()


def _baris(**ganti):
    dasar = dict(jenis=semua.JENIS_HARIAN, order_id=ORDER_ID, nominal=39100, status=semua.S_MENUNGGU,
                 dibuat="2026-11-30T02:00:00", siswa_id=7, nama_anak="Anak Contoh Tujuh", jumlah_bukti=1,
                 diunggah="2026-11-30T03:00:00", mime_bukti="image/jpeg")
    return semua.BarisBayar(**{**dasar, **ganti})


def _transfer():
    return TM.TransferMenunggu(ORDER_ID, 39100, "2026-11-30T03:00:00")


def test_judul_dan_sub_bukti_ulang_pdf_mengikuti_mockup():
    # Arrange
    baris = _baris(jumlah_bukti=2, mime_bukti="application/pdf")

    # Act
    item = A._item_transfer_satu(_transfer(), SEKARANG, baris=baris)

    # Assert
    assert item.judul == "Latihan Harian · Anak Contoh Tujuh (#7)"
    assert item.deskripsi == "%s · diunggah ulang · PDF" % rupiah(39100)
    assert "Cocokkan dengan mutasi" not in item.deskripsi


def test_sub_bukti_pertama_berkas_gambar_hanya_nominal():
    item = A._item_transfer_satu(_transfer(), SEKARANG, baris=_baris(jumlah_bukti=1))

    assert item.deskripsi == rupiah(39100)


def test_tanpa_baris_pembayaran_judul_dan_sub_lama_dipakai():
    # Arrange: order di luar batas baca tidak punya nama anak; copy lama tetap berlaku sebagai cadangan.
    judul = "Transfer menunggu verifikasi"

    # Act
    item = A._item_transfer_satu(_transfer(), SEKARANG, baris=None)

    # Assert
    assert item.judul == judul
    assert "Cocokkan dengan mutasi rekening sebelum menyetujui." in item.deskripsi


def test_pengayaan_hanya_order_menunggu_dan_membawa_nama_anak(monkeypatch):
    # Arrange
    lunas = _baris(order_id="kor_" + "b" * 32, status=semua.S_LUNAS)
    monkeypatch.setattr(semua, "baca", lambda path, sekarang_iso, **k: ((_baris(), lunas), ()))
    monkeypatch.setattr(admin_antrean_nama, "nama_siswa", lambda ids: {7: "Anak Contoh Tujuh"} if list(ids) == [7] else {})

    # Act
    hasil = A._pengayaan_bukti("/tmp/tanpa-berkas", SEKARANG)

    # Assert
    assert list(hasil) == [ORDER_ID]
    assert hasil[ORDER_ID].nama_anak == "Anak Contoh Tujuh"


def test_galat_baca_pembayaran_tidak_menjatuhkan_antrean_dan_memakai_judul_lama(monkeypatch):
    def gagal(path, sekarang_iso, **k):
        raise sqlite3.OperationalError("basis data sibuk")

    monkeypatch.setattr(semua, "baca", gagal)

    assert A._pengayaan_bukti("/tmp/tanpa-berkas", SEKARANG) == {}

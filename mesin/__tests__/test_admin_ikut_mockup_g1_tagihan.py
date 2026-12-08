"""Ikut mockup Detail tagihan (G1, 8 Des 2026): riwayat putusan bernomor, keterangan langkah, dan tautan Buka.

Data SINTETIS. Tanpa I/O dan tanpa DB; pasangan putusan dibangun langsung dari pembaca murni.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pembayaran_semua as semua  # noqa: E402
import admin_tagihan_baca as tagihan_baca  # noqa: E402
import admin_tagihan_pages as tagihan_ui  # noqa: E402
from pesanan_transfer_pages import rupiah  # noqa: E402

KODE = "ord_" + "a" * 32
DIBUAT = "2026-11-25T08:00:00"
NOMINAL = 640_000
PDF = "application/pdf"
JPEG = "image/jpeg"


def _daftar_dua_bukti():
    return [
        {"id": 1, "keadaan": "diputuskan", "diunggah": "2026-11-25T09:00:00", "mime": JPEG},
        {"id": 2, "keadaan": "menunggu", "diunggah": "2026-11-26T09:00:00", "mime": PDF},
    ]


def _keputusan_tolak(alasan="Nominal tidak sesuai"):
    return [{"keputusan": "tolak", "alasan": alasan, "dibuat": "2026-11-25T10:00:00"}]


def _langkah_dengan(daftar, keputusan, nominal=NOMINAL):
    bukti = tagihan_baca._bukti(daftar, semua.JENIS_PETA, KODE, keputusan)
    return tagihan_baca._langkah(DIBUAT, bukti, keputusan, None, semua.S_MENUNGGU, nominal=nominal)


def _baris(langkah, judul):
    return next(x for x in langkah if x["judul"] == judul)


def test_bukti_ditolak_memakai_nomor_bukti_yang_sama_dengan_daftar_bukti():
    # Arrange / Act
    langkah = _langkah_dengan(_daftar_dua_bukti(), _keputusan_tolak())

    # Assert
    ditolak = _baris(langkah, "Bukti 1 ditolak")
    assert ditolak["keterangan"] == "Nominal tidak sesuai"
    assert ditolak["nada"] == "merah"
    assert not any(x["judul"] == "Bukti ditolak" for x in langkah)


def test_bukti_ditolak_tanpa_pasangan_putusan_tetap_tanpa_nomor():
    # Arrange: dua bukti berputusan tetapi satu riwayat putusan, jadi tidak ada pasangan yang ditebak
    daftar = [dict(b, keadaan="diputuskan") for b in _daftar_dua_bukti()]
    bukti = tagihan_baca._bukti(daftar, semua.JENIS_PETA, KODE, _keputusan_tolak())

    # Act
    langkah = tagihan_baca._langkah(DIBUAT, bukti, _keputusan_tolak(), None, semua.S_MENUNGGU)

    # Assert
    assert any(x["judul"] == "Bukti ditolak" for x in langkah)


def test_tagihan_dibuat_menyebut_nominal_dan_batas_bayar_72_jam():
    langkah = _langkah_dengan(_daftar_dua_bukti(), _keputusan_tolak())

    assert _baris(langkah, "Tagihan dibuat")["keterangan"] == "%s · batas bayar 72 jam" % rupiah(NOMINAL)


def test_tagihan_dibuat_tanpa_nominal_hanya_menyebut_batas_bayar():
    langkah = _langkah_dengan(_daftar_dua_bukti(), _keputusan_tolak(), nominal=None)

    assert _baris(langkah, "Tagihan dibuat")["keterangan"] == "batas bayar 72 jam"


def test_bukti_diunggah_menyebut_jenis_berkasnya():
    langkah = _langkah_dengan(_daftar_dua_bukti(), _keputusan_tolak())

    assert _baris(langkah, "Bukti 1 diunggah")["keterangan"] == "JPEG"
    assert _baris(langkah, "Bukti 2 diunggah")["keterangan"] == "PDF"


def test_bukti_sudah_diputuskan_buka_ke_halaman_verifikasi_tanpa_kb_atau_unduh():
    # Arrange
    jalur_verifikasi = semua.jalur_verifikasi(semua.JENIS_PETA, KODE)
    bukti = ({"nomor": 1, "waktu": DIBUAT, "mime": PDF, "ukuran": 4096, "keadaan": "disetujui",
              "jalur": "/admin/pesanan/bukti?id=1", "jalur_verifikasi": jalur_verifikasi},)

    # Act
    isi = tagihan_ui.bukti(bukti)

    # Assert
    assert 'href="%s"' % jalur_verifikasi in isi and ">Buka</a>" in isi
    assert "Unduh PDF" not in isi and "KB" not in isi and "<h2>Bukti</h2>" not in isi

"""Bukti di Detail tagihan: keadaan Disetujui/Ditolak dari riwayat putusan, tautan Buka, dan nada status nyata."""
from __future__ import annotations

import admin_pembayaran_semua as semua
import admin_tagihan_baca as baca
import admin_tagihan_pages as pages


def _bukti(nomor_id: int, keadaan: str, **lain) -> dict:
    return {"id": nomor_id, "keadaan": keadaan, "mime": "image/jpeg", "ukuran": 2048, "diunggah": "2026-12-01T02:00:00",
            **lain}


def test_bukti_diputuskan_dipasangkan_putusan_terlama_dulu():
    # Arrange
    daftar = [_bukti(1, "diputuskan"), _bukti(2, "diputuskan"), _bukti(3, "menunggu")]
    keputusan = [{"keputusan": "tolak", "alasan": "Nominal tidak sesuai"}, {"keputusan": "setuju", "alasan": ""}]

    # Act
    hasil = baca._pasangkan_putusan(daftar, keputusan)

    # Assert
    assert [(b["id"], b["keadaan"]) for b in hasil] == [(1, "ditolak"), (2, "disetujui"), (3, "menunggu")]
    assert hasil[0]["alasan"] == "Nominal tidak sesuai" and hasil[1]["alasan"] == ""


def test_jumlah_putusan_tidak_cocok_tidak_menebak_keadaan():
    # Arrange
    daftar = [_bukti(1, "diputuskan"), _bukti(2, "diputuskan")]
    keputusan = [{"keputusan": "setuju", "alasan": ""}]

    # Act
    hasil = baca._pasangkan_putusan(daftar, keputusan)

    # Assert
    assert [b["keadaan"] for b in hasil] == ["diputuskan", "diputuskan"]


def test_chip_ditolak_menampilkan_alasan_dan_nada_bahaya_dengan_escape():
    # Arrange
    bukti = {"keadaan": "ditolak", "alasan": "<b>salah</b>"}

    # Act
    chip = pages._chip_bukti(bukti)

    # Assert
    assert "admin-chip-bahaya" in chip and "Ditolak: &lt;b&gt;salah&lt;/b&gt;" in chip


def test_chip_menunggu_dan_disetujui_memakai_nada_perhatian_dan_baik():
    assert "admin-chip-perhatian" in pages._chip_bukti({"keadaan": "menunggu"})
    chip_setuju = pages._chip_bukti({"keadaan": "disetujui"})
    assert "admin-chip-baik" in chip_setuju and ">Disetujui<" in chip_setuju


def test_buka_bukti_menunggu_menuju_halaman_verifikasi():
    # Arrange
    bukti = {"keadaan": "menunggu", "jalur": "/admin/bukti?id=2", "jalur_verifikasi": "/admin/pesanan/verifikasi?order=x"}

    # Act
    tautan = pages._tautan_bukti(bukti)

    # Assert
    assert 'href="/admin/pesanan/verifikasi?order=x"' in tautan and "target=" not in tautan


def test_buka_bukti_diputuskan_menuju_halaman_verifikasi_seperti_mockup():
    # Arrange
    bukti = {"keadaan": "disetujui", "jalur": "/admin/bukti?id=2", "jalur_verifikasi": "/admin/pesanan/verifikasi?order=x",
             "mime": "image/jpeg"}

    # Act
    tautan = pages._tautan_bukti(bukti)

    # Assert
    assert 'href="/admin/pesanan/verifikasi?order=x"' in tautan and ">Buka</a>" in tautan
    assert 'target="_blank"' not in tautan and "/admin/bukti?id=2" not in tautan


def test_nada_status_memakai_nilai_status_nyata():
    # Regresi: kunci lama ("menunggu", "dibayar") tidak pernah cocok dengan status yang dikirim halaman.
    assert pages.NADA_STATUS[semua.S_MENUNGGU] == "perhatian"
    assert pages.NADA_STATUS[semua.S_LUNAS] == "baik"
    assert pages.NADA_STATUS[semua.S_DIREFUND] == "biru"
    assert pages.NADA_STATUS[semua.S_KEDALUWARSA] == "netral"

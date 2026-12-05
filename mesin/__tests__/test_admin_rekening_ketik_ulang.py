"""Follow-up F6b: isian "Ketik ulang nomor rekening" wajib sama dengan nomor rekening (5 Des 2026).

Yang dibuktikan: tidak sama (atau kosong/hilang) = 400 tanpa tulis (revisi dan nomor tetap, nomor tidak dipantulkan
di galat); sama = tersimpan. Data sintetis dengan nomor rekening contoh fiktif.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_store  # noqa: E402
import pesanan_rekening  # noqa: E402
from admin_transfer_kit import kirim_rekening, login_admin  # noqa: E402
from pesanan_transfer_http_kit import bayar, jam, keluarga, server, tertutup, transfer  # noqa: E402,F401

NOMOR_BARU = "9876543210"
NOMOR_SALAH_KETIK = "9876543211"


@pytest.fixture()
def admin(transfer):
    return login_admin(transfer)


def _snapshot():
    cfg = pesanan_rekening.baca(admin_store.BAWAAN)
    return cfg.revisi, pesanan_rekening.sidik_konfigurasi(cfg)


def _nomor_tersimpan():
    return pesanan_rekening.baca(admin_store.BAWAAN).nomor_rekening


def test_ketik_ulang_tidak_sama_ditolak_400_tanpa_tulis_dan_nomor_tak_dipantulkan(transfer, admin):
    # Arrange
    awal = _snapshot()
    nomor_awal = _nomor_tersimpan()

    # Act
    kode, isi, _t = kirim_rekening(transfer, admin, *awal, ganti={
        "nomor_rekening": NOMOR_BARU, "nomor_rekening_ulang": NOMOR_SALAH_KETIK})

    # Assert
    assert kode == 400
    assert NOMOR_BARU not in isi and NOMOR_SALAH_KETIK not in isi
    assert _snapshot() == awal and _nomor_tersimpan() == nomor_awal


def test_ketik_ulang_sama_menyimpan_nomor_baru(transfer, admin):
    # Arrange
    awal = _snapshot()

    # Act
    kode, _isi, _t = kirim_rekening(transfer, admin, *awal, ganti={
        "nomor_rekening": NOMOR_BARU, "nomor_rekening_ulang": NOMOR_BARU})

    # Assert
    assert kode == 303
    cfg = pesanan_rekening.baca(admin_store.BAWAAN)
    assert cfg.nomor_rekening == NOMOR_BARU and cfg.revisi == awal[0] + 1


@pytest.mark.parametrize("ulang", ["", " " + NOMOR_BARU])
def test_ketik_ulang_kosong_atau_beda_spasi_ditolak_400_tanpa_tulis(transfer, admin, ulang):
    # Arrange
    awal = _snapshot()

    # Act
    kode, _isi, _t = kirim_rekening(transfer, admin, *awal, ganti={
        "nomor_rekening": NOMOR_BARU, "nomor_rekening_ulang": ulang})

    # Assert
    assert kode == 400 and _snapshot() == awal


def test_ketik_ulang_hilang_dari_form_ditolak_400_tanpa_tulis(transfer, admin):
    # Arrange
    awal = _snapshot()

    # Act
    kode, _isi, _t = kirim_rekening(transfer, admin, *awal, ganti={"nomor_rekening": NOMOR_BARU},
                                    hapus=("nomor_rekening_ulang",))

    # Assert
    assert kode == 400 and _snapshot() == awal

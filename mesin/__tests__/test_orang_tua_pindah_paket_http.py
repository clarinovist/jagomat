"""Banner "pindah paket" di halaman orang tua lewat HTTP nyata (4e-4, 3 Des 2026; data sintetis).

Paket terbaru yang beda jenis dari paket sebelumnya memunculkan "<nama> pindah ke <paket> mulai paket N.". Paket sebelumnya
boleh sudah lunas, dan paket terbaru boleh tagihan yang belum dibayar. Paket pertama atau jenis yang sama tidak memunculkan.
"""
from __future__ import annotations

import admin_store
import kelas_putusan
import kelas_store
import pytest
from kelas_http_kit import (ADMIN, AWAL, baca_admin, bukti_terakhir, buat, buat_dan_unggah, buat_murid,  # noqa: F401
                            jam, kidup, kmati, minta_mentah, server)

JALUR = "/murid/orang-tua"
ANAK = "Anak Sintetis"


@pytest.fixture()
def murid(kidup, monkeypatch):
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    return buat_murid(kidup, "murid-pindah", ANAK)


def _halaman(server_uji, pembeli):
    kode, isi, _ = minta_mentah(server_uji, JALUR, pembeli.akun)
    return kode, isi


def _setujui(order_id: str) -> None:
    """Setujui bukti terakhir lewat domain admin (data sintetis), sehingga order menjadi lunas."""
    with kelas_store.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelas_putusan.setujui(kon, order_id, ADMIN, AWAL, bukti_dilihat=bukti_terakhir(order_id))


def test_paket_lunas_private_lalu_mini_belum_bayar_memunculkan_banner_pindah(kidup, murid):
    # Arrange: paket 1 Private sudah lunas, paket 2 Mini menunggu pembayaran
    _setujui(buat_dan_unggah(kidup, murid, "private"))
    buat(kidup, murid, "mini")
    # Act
    kode, isi = _halaman(kidup, murid)
    # Assert
    assert kode == 200
    assert f"{ANAK} pindah ke Mini Class mulai paket 2." in isi


def test_paket_pertama_belum_dibayar_tanpa_banner_pindah(kidup, murid):
    # Arrange: hanya satu paket
    buat(kidup, murid, "mini")
    # Act
    kode, isi = _halaman(kidup, murid)
    # Assert
    assert kode == 200 and f"{ANAK} pindah ke" not in isi


def test_paket_lunas_mini_lalu_mini_belum_bayar_tanpa_banner_pindah(kidup, murid):
    # Arrange: jenis paket sama dengan paket sebelumnya
    _setujui(buat_dan_unggah(kidup, murid, "mini"))
    buat(kidup, murid, "mini")
    # Act
    kode, isi = _halaman(kidup, murid)
    # Assert
    assert kode == 200 and f"{ANAK} pindah ke" not in isi

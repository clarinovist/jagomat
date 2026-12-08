"""Kartu "Halaman orang tua" terpisah dari Kontak orang tua: Putar tautan dan Hapus PIN tirai sebagai lipatan.

Data SINTETIS (tanpa nomor asli). Tanpa tombol Salin tautan: tautan baru hanya tampil sekali di respons privat.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_pages as P  # noqa: E402

WA = "6281234567890"
FORM_PUTAR = "<form>putar-uji</form>"
FORM_PIN = "<details>hapus-pin-uji</details>"


def _data(**ubah):
    dasar = dict(wa=WA, nama_ortu="Bu Uji", tautan_dibuat="2026-11-23T10:00:00", pin_terpasang=True,
                 pin_dihapus_terakhir=None)
    return SimpleNamespace(**{**dasar, **ubah})


def test_halaman_orang_tua_kartu_sendiri_memuat_putar_dan_hapus_pin_untuk_admin():
    # Arrange
    data = _data()

    # Act
    isi = P._orang_tua(data, FORM_PUTAR, True, form_pin=FORM_PIN)

    # Assert
    kepala = isi.index("<h2>Halaman orang tua</h2>")
    assert kepala < isi.index("Putar tautan…") < isi.index(FORM_PUTAR)
    assert isi.index(FORM_PUTAR) < isi.index(FORM_PIN)
    assert "<dt>Halaman orang tua</dt>" not in isi  # tidak lagi di dalam kartu Kontak


def test_hapus_pin_hanya_tampil_bila_pin_terpasang():
    isi = P._orang_tua(_data(pin_terpasang=False), FORM_PUTAR, True, form_pin=FORM_PIN)

    assert FORM_PIN not in isi
    assert FORM_PUTAR in isi


def test_baca_saja_tanpa_tombol_putar_atau_hapus_pin():
    isi = P._orang_tua(_data(), FORM_PUTAR, False, form_pin=FORM_PIN)

    assert "Putar tautan…" not in isi and FORM_PUTAR not in isi and FORM_PIN not in isi
    assert P.COPY_BACA_SAJA in isi


def test_tanpa_tombol_salin_tautan_sesuai_penyimpangan_sengaja():
    assert "Salin tautan" not in P._orang_tua(_data(), FORM_PUTAR, True, form_pin=FORM_PIN)


def test_tautan_belum_dibuat_tampil_redup_di_kartu_halaman_orang_tua():
    isi = P._orang_tua(_data(tautan_dibuat=None), FORM_PUTAR, True)

    assert P.COPY_TAUTAN_BELUM in isi

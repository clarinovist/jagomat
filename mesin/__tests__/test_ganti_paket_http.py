"""Ganti paket K-E lewat HTTP nyata: permintaan terbuka = buat tagihan dan unggah bukti DITOLAK server tanpa efek."""
from __future__ import annotations

import pytest

import ganti_paket
from kelas_http_kit import (KOSONG, buat, buat_murid, hitung, jam, kidup, kmati, semua_berkas, server,  # noqa: F401
                            unggah)

KINI = "2026-11-20T09:00:00"


@pytest.fixture()
def dua(kidup, tmp_path, monkeypatch):
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    kidup.b = buat_murid(kidup, "murid-b", "Anak Beta")
    return kidup


def _minta(server, murid):
    ganti_paket.catat(murid.id_akun, murid.siswa_id, "mini", None, KINI)


def test_ditahan_buat_tagihan_409_tanpa_order(dua, monkeypatch):
    monkeypatch.setattr(ganti_paket, "aktif", lambda: True)
    _minta(dua, dua.a)
    kode, isi, _ = buat(dua, dua.a, "mini")
    assert kode == 409 and "ditahan" in isi
    assert hitung() == KOSONG
    assert buat(dua, dua.b, "mini")[0] == 303       # anak lain tidak ditahan


def test_ditahan_unggah_bukti_409_tanpa_berkas(dua, monkeypatch):
    assert buat(dua, dua.a, "mini")[0] == 303
    monkeypatch.setattr(ganti_paket, "aktif", lambda: True)
    _minta(dua, dua.a)
    sebelum = semua_berkas(dua)
    assert unggah(dua, dua.a)[0] == 409
    assert semua_berkas(dua) == sebelum


def test_sakelar_mati_permintaan_lama_tidak_menahan(dua):
    _minta(dua, dua.a)
    assert buat(dua, dua.a, "mini")[0] == 303

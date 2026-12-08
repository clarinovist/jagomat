"""Calon guru penempatan ikut mockup: guru belum masuk lembaga jadi radio mati; kalimat kelompok penuh.

Baca lembaga gagal = tidak ada entri belum-lembaga (tidak pernah menganggap semua guru di luar lembaga).
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_penempatan_http as ph  # noqa: E402
import admin_penempatan_pages as pages  # noqa: E402

GURU = {"g1": "Guru Ani", "g2": "Guru Budi", "g3": "Guru Citra"}
TOKEN = {"csrf": "csrf-sintetis", "tinjauan": "tinjauan-sintetis"}


def _ctx(terikat):
    return {"kon": None, "kini": "2026-12-08T10:00", "guru": GURU, "rentang": {}, "terikat": terikat}


def _pakai_calon_sintetis(monkeypatch, manual):
    monkeypatch.setattr(ph, "_pilihan_order", lambda kon, oid, kini: [])
    monkeypatch.setattr(ph.calon_jam, "jam_per_calon", lambda kon, oid, kini, pilihan: {})
    monkeypatch.setattr(ph.oto, "calon_manual", lambda kon, oid, kini: manual)


def test_guru_belum_lembaga_di_luar_calon_jadi_radio_mati(monkeypatch):
    # Arrange
    _pakai_calon_sintetis(monkeypatch, [("g1", 60)])
    ctx = _ctx(frozenset({"Guru Ani"}))

    # Act
    calon = ph._calon_kunci(ctx, {"order_id": "o1"}, TOKEN)
    html = pages._pilih_guru_kunci(calon)

    # Assert
    assert [c["nama"] for c in calon] == ["Guru Ani", "Guru Budi", "Guru Citra"]
    assert html.count('name="guru_id" disabled') == 2
    assert "<b>Guru Budi</b> · belum masuk lembaga" in html
    assert 'value="g1"' in html and 'value="g2"' not in html


def test_guru_sudah_di_lembaga_tidak_ditandai_belum_lembaga(monkeypatch):
    # Arrange
    _pakai_calon_sintetis(monkeypatch, [])
    ctx = _ctx(frozenset({"Guru Ani", "Guru Budi", "Guru Citra"}))

    # Act
    calon = ph._calon_kunci(ctx, {"order_id": "o1"}, TOKEN)

    # Assert
    assert calon == []


def test_baca_lembaga_gagal_tidak_menambah_entri_belum_lembaga(monkeypatch):
    # Arrange
    _pakai_calon_sintetis(monkeypatch, [("g1", 60)])
    ctx = _ctx(None)

    # Act
    calon = ph._calon_kunci(ctx, {"order_id": "o1"}, TOKEN)

    # Assert
    assert [c["nama"] for c in calon] == ["Guru Ani"]
    assert "belum masuk lembaga" not in pages._pilih_guru_kunci(calon)


def test_galat_baca_lembaga_menjadi_none_tanpa_menggagalkan_halaman(monkeypatch):
    # Arrange
    def _rusak():
        raise sqlite3.OperationalError("tabel lembaga tidak ada")

    monkeypatch.setattr(ph.database, "buka", _rusak)

    # Act
    terikat = ph._nama_terikat()

    # Assert
    assert terikat is None


def test_kalimat_kelompok_penuh_menyebut_kelas_anak_dan_tombol_kecil():
    # Arrange
    k = {"href_kelompok": "/admin/verifikasi?order=1", "kelas_angka": 4, "wa_pilihan": "",
         "tawar_minta": None, "token_tutup": TOKEN}

    # Act
    html = pages._aksi_kasus(k)

    # Assert
    assert "Semua kelompok kelas 4 penuh:" in html
    assert 'class="admin-tombol admin-tombol-sekunder admin-tombol-kecil"' in html
    assert ">Tandai selesai</button>" in html


def test_kalimat_kelompok_penuh_tanpa_kelas_memakai_kata_ini():
    # Arrange
    k = {"href_kelompok": "/admin/verifikasi?order=1", "kelas_angka": None, "wa_pilihan": "",
         "tawar_minta": None, "token_tutup": None}

    # Act
    html = pages._aksi_kasus(k)

    # Assert
    assert "Semua kelompok kelas ini penuh:" in html


def test_legenda_dan_pilih_otomatis_ikut_mockup():
    # Act
    html = pages._pilih_guru_kunci([])

    # Assert
    assert "Calon guru yang cocok kelasnya, diurutkan dari jam kosong terbanyak:" in html
    assert "bila lebih dari satu, guru dengan jam kosong paling sedikit didahulukan" in html

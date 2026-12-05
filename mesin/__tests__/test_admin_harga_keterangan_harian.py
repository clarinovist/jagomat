"""Follow-up F6c: keterangan baris Latihan Harian di halaman Harga ikut mockup (5 Des 2026).

Bulanan: "tanpa batas latihan". Tahunan: "setara ±Rp<harga tahunan / 12 dalam ribu, satu desimal> rb/bulan", dihitung
dari harga yang tersimpan (299.000 -> 24,9). Cabang baca-saja dan cabang form memakai aturan yang sama.
Murni fungsi render; tanpa DB dan tanpa server.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_harga_baca as baca  # noqa: E402
import admin_harga_pages as ui  # noqa: E402

ISIAN = baca.IsianHarian({"harga_harian_bulanan": "39000", "harga_harian_tahunan": "299000"}, 7)
TOKEN = ("csrf-sintetis", "tinjauan-sintetis")


def _baris(kode: str, rupiah: int) -> baca.BarisHarian:
    return baca.BarisHarian(kode, "Latihan Harian · " + kode, rupiah, "", "harga_harian_" + kode)


def test_baris_bulanan_baca_saja_memuat_tanpa_batas_latihan():
    isi = ui._sel_harian(_baris("bulanan", 39000), ISIAN, None)

    assert "tanpa batas latihan" in isi


def test_baris_bulanan_dengan_form_memuat_tanpa_batas_latihan():
    isi = ui._sel_harian(_baris("bulanan", 39000), ISIAN, TOKEN)

    assert "tanpa batas latihan" in isi


def test_baris_tahunan_baca_saja_memuat_setara_per_bulan_dari_harga_tersimpan():
    isi = ui._sel_harian(_baris("tahunan", 299000), ISIAN, None)

    assert "setara ±Rp24,9 rb/bulan" in isi
    assert "tanpa batas latihan" not in isi


def test_baris_tahunan_dengan_form_memuat_setara_yang_sama():
    isi = ui._sel_harian(_baris("tahunan", 299000), ISIAN, TOKEN)

    assert "setara ±Rp24,9 rb/bulan" in isi


def test_setara_per_bulan_mengikuti_harga_tersimpan_bukan_angka_tetap():
    isi = ui._sel_harian(_baris("tahunan", 240000), ISIAN, None)

    assert "setara ±Rp20,0 rb/bulan" in isi

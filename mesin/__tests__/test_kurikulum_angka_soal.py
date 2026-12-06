"""Angka soal di papan Kurikulum (keputusan Pemilik 6 Des): Variasi dan Dipakai jadi kolom, total kelas di kepala
kartu, dan kartu "Soal sudah dibuat" di atas. Renderer murni, data sintetis."""
from __future__ import annotations

import admin_kurikulum_merdeka_pages as ui
import kurikulum_kelas_hitung as hitung


def _v(total, banyak=False, kira=False):
    return hitung.VariasiBab(total, banyak, kira, (), ())


def _bab(nomor, variasi, terpakai, status=hitung.STATUS_ADA):
    return hitung.RingkasanBab(nomor, "Bab %d" % nomor, ("sub",), (), status, (), variasi, terpakai)


def test_teks_variasi_titik_ribuan_dan_tanda():
    assert ui.teks_variasi(_v(15179)) == "15.179"
    assert ui.teks_variasi(_v(80, banyak=True)) == "≥80"
    assert ui.teks_variasi(_v(1234, kira=True)) == "±1.234"
    assert ui.teks_variasi(_v(5, banyak=True, kira=True)) == "≥5"


def test_kolom_variasi_dan_dipakai_tampil_di_baris_bukan_di_rincian():
    isi = ui.halaman(((1, (_bab(1, _v(1200), 7), _bab(2, _v(40, banyak=True), 3))),), True, kelas_aktif=1)
    assert '<td data-l="Variasi" data-angka>1.200</td><td data-l="Dipakai" data-angka>7</td>' in isi
    assert '<td data-l="Variasi" data-angka>≥40</td><td data-l="Dipakai" data-angka>3</td>' in isi
    assert "Variasi: " not in isi and "Dipakai: " not in isi
    assert "2 bab · 2 sudah ada soal · 0 perlu disempurnakan · 0 belum ada soal · ≥1.240 variasi · 10 sudah dipakai" in isi


def test_kartu_soal_sudah_dibuat_dan_strip_bila_tak_terbaca():
    isi = ui.halaman(((1, (_bab(1, _v(3), 2),)),), True, kelas_aktif=1, total_soal=2732)
    assert "Soal sudah dibuat</span><strong>2.732</strong>" in isi
    kosong = ui.halaman(((1, (_bab(1, _v(3), None),)),), False, kelas_aktif=1, total_soal=None)
    assert "Soal sudah dibuat</span><strong>–</strong>" in kosong
    assert '<td data-l="Dipakai" data-angka>–</td>' in kosong and "– sudah dipakai" in kosong

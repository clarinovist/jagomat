"""Aturan les ikut mockup: input sempit dengan satuan di kanan, urutan kartu, dan satu tombol simpan di kaki.

Honor guru tetap formulir terpisah (handler sendiri): ia tampil sesudah formulir aturan, bukan digabung.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pengaturan_les as pl  # noqa: E402
import pengaturan_les_admin_http as pla  # noqa: E402

TOKEN = {"csrf": "csrf-sintetis", "tinjauan": "tinjauan-sintetis"}
TOKEN_HONOR = {"csrf": "csrf-honor", "tinjauan": "tinjauan-honor"}
ATURAN_HONOR = {"id": 0, "persen_private": 50, "persen_mini": 25, "tanggal_bayar": 5}
ATUR_BAWAAN = {kunci: data[1] for kunci, data in pl.DEFINISI.items()}
URUTAN_AREA = ("aturan-ruang-anak", "aturan-guru", "aturan-bintang-guru", "aturan-pesan", "aturan-lencana")


def _halaman(honor_aktif=True, atur=ATUR_BAWAAN):
    return pla.halaman(atur, TOKEN, aturan_honor=ATURAN_HONOR, token_honor=TOKEN_HONOR,
                       honor_aktif=honor_aktif)


def test_input_angka_memakai_satuan_di_kanan_dan_label_tanpa_kurung():
    html = _halaman()
    assert 'value="85" required><span class="aturan-satuan">%</span></span></label>' in html
    assert 'value="10" required><span class="aturan-satuan">menit</span></span></label>' in html
    assert "Tiga bintang bila benar minimal (%)" not in html


def test_urutan_kartu_ikut_mockup_dan_honor_sesudah_formulir():
    html = _halaman()
    posisi = [html.index('id="%s"' % id_area) for id_area in URUTAN_AREA]
    assert posisi == sorted(posisi)
    assert posisi[-1] < html.index('class="aturan-kaki"') < html.index('id="aturan-honor-guru"')
    assert html.index('id="aturan-honor-guru"') < html.index('id="aturan-pindah"')


def test_kartu_intro_ganda_dihapus_dan_subjudul_mockup():
    html = _halaman()
    assert "<h2>Aturan les</h2>" not in html
    assert pla.SUBJUDUL == "Angka yang mengatur les, honor, dan laporan. Berlaku di permintaan berikutnya, tanpa rilis."


def test_tombol_simpan_aturan_sekali_di_kaki_formulir_dan_honor_punya_simpan_sendiri():
    html = _halaman()
    assert html.count(">Simpan aturan</button>") == 1
    assert html.count("<form ") == 2
    assert html.count(">Simpan honor</button>") == 1


def test_tautan_honor_hanya_sekali_dan_hanya_saat_modul_hidup():
    hidup = _halaman(True, {**ATUR_BAWAAN, "honor_guru_aktif": True})
    mati = _halaman(False, {**ATUR_BAWAAN, "honor_guru_aktif": False})
    assert hidup.count('href="/admin/honor"') == 1
    assert mati.count('href="/admin/honor"') == 0

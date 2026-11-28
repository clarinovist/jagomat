"""Warna meter dan aturan cetak laporan Peta versi 4 (K8): ambang modifier, cetak terkunci pada v4, dan mutasi.

Data sintetis saja (memakai isi dari `test_peta_laporan_ortu_v4`). Mutasi lewat `harian_mutasi_kit.uji_mutasi` pada
salinan tmp; berkas repo tidak diubah.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_gratis_skor as skor  # noqa: E402
import design_tokens as T  # noqa: E402
import peta_style_laporan_v4 as gaya4  # noqa: E402
import peta_v4_meter as meter  # noqa: E402
import test_peta_laporan_ortu_v4 as t4  # noqa: E402
from harian_mutasi_kit import uji_mutasi  # noqa: E402

TES_CETAK = "test_peta_v4_cetak_meter.py"
SALIN_TES = ("harian_mutasi_kit.py", TES_CETAK, "test_peta_laporan_ortu_v4.py", "test_peta_laporan_ortu_v3.py")
BERKAS_METER = "peta_v4_meter.py"
BERKAS_GAYA = "peta_style_laporan_v4.py"
MODIFIER = (meter.KELAS_METER_RENDAH, meter.KELAS_METER_SEDANG, meter.KELAS_METER_TINGGI)
WARNA_PER_MODIFIER = (
    (meter.KELAS_METER_RENDAH, T.AKSEN_MURID_KORAL),
    (meter.KELAS_METER_SEDANG, T.AKSEN_MURID_AMBER),
    (meter.KELAS_METER_TINGGI, T.LAPORAN_V3_HIJAU),
)
KASUS_AMBANG = (
    (0, 5, "rendah"),  # tanpa jawaban benar
    (2, 4, "rendah"),  # 1/2 tepat di batas Belum dikuasai (rasio <= AMBANG_PERLU)
    (1, 3, "rendah"),
    (3, 4, "sedang"),  # 3/4 di bawah AMBANG_KUAT 4/5
    (7, 10, "sedang"),
    (4, 5, "tinggi"),  # 4/5 tepat di batas Dikuasai (rasio >= AMBANG_KUAT)
    (5, 5, "tinggi"),
)
KARTU_UTUH_CETAK = (".ortu-peta-v3-kartu-st", ".ortu-peta-v3-pulau-st", ".ortu-peta-v4-tingkat-st",
                    ".ortu-peta-v4-salah-item-st")


def _meter_dalam(html: str) -> list:
    return re.findall(r'<meter class="([^"]+)"', html)


@pytest.mark.parametrize("benar,total,modifier", KASUS_AMBANG)
def test_kelas_meter_mengikuti_ambang_aturan(benar, total, modifier):
    # Arrange: pasangan benar/total dari tabel ambang
    # Act
    kelas = meter.kelas_meter(benar, total)
    # Assert
    assert kelas == f"ortu-peta-v4-meter-{modifier}-st"


def test_ambang_meter_memakai_konstanta_aturan_tanpa_float():
    tinggi = meter.kelas_meter(skor.AMBANG_KUAT.numerator, skor.AMBANG_KUAT.denominator)
    rendah = meter.kelas_meter(skor.AMBANG_PERLU.numerator, skor.AMBANG_PERLU.denominator)
    assert tinggi == meter.KELAS_METER_TINGGI
    assert rendah == meter.KELAS_METER_RENDAH


def test_aspek_dan_materi_punya_tepat_satu_modifier_warna():
    html = t4._html(t4._isi())
    daftar = _meter_dalam(html)
    assert len(daftar) == 4 + 3  # empat tingkat aspek dan tiga materi di isi sintetis
    for kelas in daftar:
        assert sum(modifier in kelas for modifier in MODIFIER) == 1, kelas


def test_tingkat_tanpa_soal_tidak_punya_meter_dan_tidak_berwarna():
    tingkat = tuple(3 if t == 4 else t for t in t4.TINGKAT_UTAMA)
    aspek = t4._bagian_berpikir(t4._html(t4._isi(tingkat=tingkat)))
    assert aspek.count("<meter ") == 3
    assert len(re.findall(r'<meter class="[^"]*ortu-peta-v4-meter-(rendah|sedang|tinggi)-st', aspek)) == 3


def test_laporan_v3_tanpa_modifier_warna_v4():
    html = t4.halaman.blok_peta(t4.t3._peta(t4.t3._isi_v3()))
    assert "ortu-peta-v4-meter-" not in html


def test_warna_meter_per_modifier_sesuai_mockup_dan_ada_di_gaya():
    css = gaya4.GAYA_PETA_V4
    for kelas, warna in WARNA_PER_MODIFIER:
        assert f".{kelas}" in css
        assert f".{kelas}::-webkit-meter-optimum-value {{ background: {warna}" in css
        assert f".{kelas}::-moz-meter-bar {{ background: {warna}" in css


def test_cetak_v4_halaman_dua_mulai_baru_dan_ukuran_a4():
    css = gaya4.GAYA_PETA_V4
    assert "@page laporan-v4 { size: A4 portrait; margin: 10mm; }" in css
    assert f"{gaya4.KUNCI_LEMBAR} {{ page: laporan-v4; }}" in css
    assert f"{gaya4.KUNCI_ISI} .ortu-peta-v3-halaman2-st {{ break-before: page; page-break-before: always; }}" in css


def test_cetak_v4_kartu_tidak_terpotong():
    cetak = gaya4.GAYA_PETA_V4[gaya4.GAYA_PETA_V4.index("@media print"):]
    blok = re.search(re.escape(gaya4.KUNCI_ISI) + r" :is\(([^)]*)\) \{ break-inside: avoid;", cetak)
    assert blok, "aturan break-inside untuk kartu tidak ada di cetak"
    for kelas in KARTU_UTUH_CETAK:
        assert kelas in blok.group(1), kelas


def test_aturan_cetak_v4_tidak_bocor_ke_layar():
    layar = gaya4.GAYA_PETA_V4.split("@page")[0]
    assert gaya4.KUNCI_ISI not in layar
    assert "@media print" not in layar


def test_mutasi_ambang_warna_meter_tertangkap(tmp_path):
    uji_mutasi(tmp_path, BERKAS_METER,
               [("aturan.STATUS_BELUM: KELAS_METER_RENDAH", "aturan.STATUS_BELUM: KELAS_METER_TINGGI")],
               TES_CETAK, "test_kelas_meter_mengikuti_ambang_aturan", SALIN_TES)


def test_mutasi_warna_rendah_tertangkap(tmp_path):
    uji_mutasi(tmp_path, BERKAS_GAYA,
               [('("rendah", T.AKSEN_MURID_KORAL),', '("rendah", T.AKSEN_MURID_AMBER),')],
               TES_CETAK, "test_warna_meter_per_modifier_sesuai_mockup_dan_ada_di_gaya", SALIN_TES)


def test_mutasi_break_inside_kartu_tertangkap(tmp_path):
    uji_mutasi(tmp_path, BERKAS_GAYA,
               [(":is({KARTU_UTUH_TEKS}) {{ break-inside: avoid; page-break-inside: avoid; }}",
                 ":is({KARTU_UTUH_TEKS}) {{ color: inherit; }}")],
               TES_CETAK, "test_cetak_v4_kartu_tidak_terpotong", SALIN_TES)


def test_mutasi_halaman_dua_mulai_baru_tertangkap(tmp_path):
    uji_mutasi(tmp_path, BERKAS_GAYA,
               [("{KUNCI_ISI} .ortu-peta-v3-halaman2-st {{ break-before: page; page-break-before: always; }}",
                 "{KUNCI_ISI} .ortu-peta-v3-halaman2-st {{ break-before: auto; page-break-before: auto; }}")],
               TES_CETAK, "test_cetak_v4_halaman_dua_mulai_baru_dan_ukuran_a4", SALIN_TES)

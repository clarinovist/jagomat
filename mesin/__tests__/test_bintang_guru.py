"""Reducer bintang guru (KP-32): rumus mockup, normalisasi hal yang tidak tersedia, ambang minimal, peringkat."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bintang_guru as B  # noqa: E402


def _mockup(m):
    """Salinan rumus JS mockup (bintang): tiga hal tanpa sumber diisi nilai uji eksplisit."""
    v = (0.25 * m["hadir"] + 0.15 * max(0, 100 - m["izin"] * 15 - m["ubah"] * 10)
         + 0.15 * (70 if m["keluh"] else 100)
         + 0.1 * (100 * m["pengganti"][0] / m["pengganti"][1] if m["pengganti"][1] else 100)
         + 0.15 * m["lapor"] + 0.2 * m["lanjut"])
    return v / 20


LENGKAP = B.Metrik(izin=0, ubah=0, pengganti=(2, 2), lanjut=(5, 6), hadir=100, lapor=97, keluhan=0)


def test_enam_hal_lengkap_sama_dengan_rumus_mockup():
    hasil = B.hitung(LENGKAP)
    ref = _mockup({"hadir": 100, "izin": 0, "ubah": 0, "keluh": 0, "pengganti": (2, 2), "lapor": 97,
                   "lanjut": 100 * 5 / 6})
    assert hasil.tampil and hasil.belum == ()
    assert abs(hasil.nilai - round(ref * 10) / 10) < 1e-9


def test_data_mockup_budi():
    budi = B.Metrik(izin=1, ubah=1, pengganti=(0, 1), lanjut=(3, 5), hadir=96, lapor=82, keluhan=1)
    ref = _mockup({"hadir": 96, "izin": 1, "ubah": 1, "keluh": 1, "pengganti": (0, 1), "lapor": 82, "lanjut": 60})
    assert B.hitung(budi).nilai == round(ref * 10) / 10


def test_empat_hal_tersedia_bobot_dinormalkan_ulang():
    m = B.Metrik(izin=0, ubah=0, pengganti=(1, 1), lanjut=(1, 1))
    hasil = B.hitung(m)
    assert hasil.nilai == 5.0
    assert hasil.tersedia == (B.IZIN, B.PENGGANTI, B.LANJUT)
    assert hasil.belum == (B.HADIR, B.KELUHAN, B.LAPOR)


def test_normalisasi_memakai_hanya_bobot_hal_yang_ada():
    # izin 100 (bobot 15), pengganti 0 (10), lanjut 50 (20): (1500 + 0 + 1000) / 45 / 20 = 2.777...
    m = B.Metrik(izin=0, ubah=0, pengganti=(0, 2), lanjut=(1, 2))
    assert B.hitung(m).nilai == 2.8


def test_kurang_dari_tiga_hal_tidak_tampil():
    assert B.hitung(B.Metrik(izin=0, ubah=0, pengganti=(1, 1))).nilai is None
    assert not B.hitung(B.Metrik(izin=0, ubah=0)).tampil
    assert B.hitung(B.Metrik()).tersedia == ()


def test_tepat_tiga_hal_tampil():
    assert B.hitung(B.Metrik(izin=0, ubah=0, pengganti=(1, 1), lanjut=(1, 1))).tampil


def test_pengganti_tak_pernah_ditawari_dianggap_penuh_tapi_tersedia():
    hasil = B.hitung(B.Metrik(izin=0, ubah=0, pengganti=(0, 0), lanjut=(1, 1)))
    assert hasil.nilai == 5.0 and B.PENGGANTI in hasil.tersedia


def test_lanjut_tanpa_kohort_tidak_tersedia():
    hasil = B.hitung(B.Metrik(izin=0, ubah=0, pengganti=(1, 1), lanjut=(0, 0)))
    assert B.LANJUT in hasil.belum and not hasil.tampil


def test_hukuman_izin_dan_ubah_tidak_di_bawah_nol():
    assert B.skor_komponen(B.Metrik(izin=9, ubah=9))[B.IZIN] == 0
    assert B.skor_komponen(B.Metrik(izin=1, ubah=1))[B.IZIN] == 75


def test_izin_tanpa_ubah_tidak_tersedia():
    assert B.skor_komponen(B.Metrik(izin=0))[B.IZIN] is None
    assert B.skor_komponen(B.Metrik(ubah=0))[B.IZIN] is None


def test_pembulatan_setengah_ke_atas_eksak():
    assert B._bulatkan(B.Fraction(425, 100)) == 4.3
    assert B._bulatkan(B.Fraction(424, 100)) == 4.2
    assert B._bulatkan(B.Fraction(5)) == 5.0


def test_bobot_nol_pada_semua_hal_tersedia_tidak_tampil():
    bobot = {B.HADIR: 50, B.IZIN: 0, B.KELUHAN: 50, B.PENGGANTI: 0, B.LAPOR: 0, B.LANJUT: 0}
    assert B.bobot_sah(bobot)
    assert B.hitung(B.Metrik(izin=0, ubah=0, pengganti=(1, 1), lanjut=(1, 1)), bobot).nilai is None


@pytest.mark.parametrize("bobot", [
    {B.HADIR: 25, B.IZIN: 15, B.KELUHAN: 15, B.PENGGANTI: 10, B.LAPOR: 15},                      # kurang kunci
    {B.HADIR: 25, B.IZIN: 15, B.KELUHAN: 15, B.PENGGANTI: 10, B.LAPOR: 15, B.LANJUT: 21},        # jumlah 101
    {B.HADIR: 125, B.IZIN: -25, B.KELUHAN: 15, B.PENGGANTI: 10, B.LAPOR: 15, B.LANJUT: 20},      # di luar batas
    {B.HADIR: True, B.IZIN: 15, B.KELUHAN: 15, B.PENGGANTI: 10, B.LAPOR: 15, B.LANJUT: 44},      # bool bukan int
])
def test_bobot_tidak_sah_ditolak(bobot):
    assert not B.bobot_sah(bobot)
    with pytest.raises(ValueError):
        B.hitung(LENGKAP, bobot)


def test_bobot_bawaan_sah_dan_sama_dengan_mockup():
    assert B.bobot_sah(B.BOBOT_BAWAAN)
    assert B.BOBOT_BAWAAN == {B.HADIR: 25, B.IZIN: 15, B.KELUHAN: 15, B.PENGGANTI: 10, B.LAPOR: 15, B.LANJUT: 20}


def test_lencana_hanya_dari_data_yang_ada():
    m = B.Metrik(izin=0, ubah=0, pengganti=(2, 2), lanjut=(4, 5))
    assert B.lencana(m) == (B.LENCANA_TANPA_IZIN, B.LENCANA_PENGGANTI, B.LENCANA_LANJUT)
    assert B.LENCANA_TANPA_KELUHAN not in B.lencana(m)
    assert B.lencana(B.Metrik()) == ()
    assert B.lencana(B.Metrik(izin=1, ubah=0, pengganti=(0, 0), lanjut=(3, 5))) == ()
    assert B.lencana(B.Metrik(keluhan=0)) == (B.LENCANA_TANPA_KELUHAN,)


def test_peringkat_hanya_yang_bintangnya_tampil_dan_maks_tiga():
    penuh = B.Metrik(izin=0, ubah=0, pengganti=(1, 1), lanjut=(1, 1))
    sedang = B.Metrik(izin=2, ubah=0, pengganti=(1, 1), lanjut=(1, 2))
    hasil = {
        "akun_a": B.hitung(penuh), "akun_b": B.hitung(sedang), "akun_c": B.hitung(B.Metrik(izin=0, ubah=0)),
        "akun_d": B.hitung(penuh), "akun_e": B.hitung(sedang),
    }
    nama = {"akun_a": "Zed", "akun_b": "Bima", "akun_c": "Cici", "akun_d": "Adi", "akun_e": "Ayu"}
    assert B.peringkat(hasil, nama) == ("akun_d", "akun_a", "akun_e")
    assert "akun_c" not in B.peringkat(hasil, nama, jumlah=10)
    assert B.peringkat({}, {}) == ()


def test_teks_cara_hitung_menyebut_bobot_dan_hal_yang_belum_dihitung():
    teks = B.teks_cara_hitung(B.BOBOT_BAWAAN, (B.HADIR, B.KELUHAN, B.LAPOR))
    assert "hadir sesuai jadwal (25%)" in teks and "murid lanjut paket (20%)" in teks
    assert ("Belum dihitung karena datanya belum ada atau fiturnya belum dinyalakan: hadir sesuai jadwal, tanpa keluhan, "
            "laporan sesi tepat waktu") in teks
    assert "minimal 3 hal" in teks
    assert "Belum dihitung" not in B.teks_cara_hitung(B.BOBOT_BAWAAN, ())

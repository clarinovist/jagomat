"""Jenis kesalahan jawaban salah (draf `peta_jenis_kesalahan`): fungsi murni, enum tetap, prioritas "cepat" lebih dulu."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import peta_jenis_kesalahan as pjk  # noqa: E402
from harian_mutasi_kit import uji_mutasi  # noqa: E402

TES_JENIS = "test_peta_jenis_kesalahan.py"
SALIN_JENIS = ("harian_mutasi_kit.py", TES_JENIS)


def test_urutan_enum_jenis_kesalahan_tetap():
    # Arrange / Act / Assert
    assert pjk.JENIS_KESALAHAN == ("konsep", "cepat", "langkah", "teliti")


def test_label_jenis_kesalahan_terpisah_dan_lengkap():
    # Arrange / Act / Assert
    assert set(pjk.LABEL_JENIS_KESALAHAN) == set(pjk.JENIS_KESALAHAN)
    assert pjk.LABEL_JENIS_KESALAHAN["cepat"] == "Dijawab terlalu cepat"


@pytest.mark.parametrize("kode, jenis", [("K", "konsep"), ("T", "konsep"), ("H", "langkah"),
                                         ("B", "teliti"), ("E", "teliti"), ("N", "teliti")])
def test_kode_diagnosis_dipetakan_ke_jenis_awam(kode, jenis):
    # Arrange / Act
    hasil = pjk.jenis_kesalahan(kode, 30)

    # Assert
    assert hasil == jenis


def test_kode_tak_dikenal_atau_tanpa_kecocokan_jatuh_ke_konsep():
    # Arrange / Act / Assert
    assert pjk.jenis_kesalahan("Z", 30) == "konsep"
    assert pjk.jenis_kesalahan(None, 30) == "konsep"
    assert pjk.jenis_kesalahan(None, None) == "konsep"


def test_jawaban_salah_terlalu_cepat_menang_atas_kode_konsep_dan_langkah():
    # Arrange / Act / Assert
    assert pjk.jenis_kesalahan("K", 9) == "cepat"
    assert pjk.jenis_kesalahan("H", 0) == "cepat"
    assert pjk.jenis_kesalahan(None, 1) == "cepat"


def test_tepat_di_ambang_belum_dianggap_cepat():
    # Arrange
    ambang = pjk.AMBANG_CEPAT_DETIK

    # Act / Assert
    assert ambang == 10
    assert pjk.jenis_kesalahan("H", ambang) == "langkah"
    assert pjk.jenis_kesalahan("B", ambang - 1) == "cepat"


def test_detik_kosong_tidak_dianggap_cepat():
    # Arrange / Act / Assert
    assert pjk.jenis_kesalahan("H", None) == "langkah"


@pytest.mark.parametrize("kode, detik", [(1, 30), (True, 30), (b"H", 30), ("H", True), ("H", -1),
                                         ("H", 1.5), ("H", "30")])
def test_tipe_tak_sah_ditolak_tegas(kode, detik):
    # Arrange / Act / Assert
    with pytest.raises(ValueError):
        pjk.jenis_kesalahan(kode, detik)


def test_fungsi_murni_hasil_sama_untuk_masukan_sama():
    # Arrange
    masukan = [("K", 4), ("H", None), ("N", 120), (None, 2)]

    # Act
    pertama = [pjk.jenis_kesalahan(k, d) for k, d in masukan]
    kedua = [pjk.jenis_kesalahan(k, d) for k, d in masukan]

    # Assert
    assert pertama == kedua == ["cepat", "langkah", "teliti", "cepat"]


def test_mutasi_prioritas_cepat_tertangkap(tmp_path):
    uji_mutasi(tmp_path, "peta_jenis_kesalahan.py",
               [('    if detik is not None and detik < AMBANG_CEPAT_DETIK:\n'
                 '        return "cepat"\n'
                 '    return KODE_KE_JENIS.get(kode, JENIS_DEFAULT)',
                 '    if kode in KODE_KE_JENIS:\n'
                 '        return KODE_KE_JENIS[kode]\n'
                 '    if detik is not None and detik < AMBANG_CEPAT_DETIK:\n'
                 '        return "cepat"\n'
                 '    return JENIS_DEFAULT')],
               TES_JENIS, "test_jawaban_salah_terlalu_cepat_menang_atas_kode_konsep_dan_langkah", SALIN_JENIS)

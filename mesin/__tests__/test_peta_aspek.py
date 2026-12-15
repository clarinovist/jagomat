"""Tingkat berpikir per template cek (draf `peta_aspek`): setiap template komposisi kelas 3-6 wajib punya tingkat."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_gratis_skor  # noqa: E402
import cek_materi  # noqa: E402
import peta_aspek  # noqa: E402
import topics  # noqa: E402

KELAS_KOMPOSISI = (3, 4, 5, 6)


def _template_komposisi_kelas_3_sampai_6() -> list:
    """Semua template unik dari tiga topik cek kelas 3-6, urut deterministik."""
    hasil = []
    for kelas in KELAS_KOMPOSISI:
        for topik_id in cek_gratis_skor.topik_untuk_kelas(kelas):
            for template_id in topics.ambil(topik_id).templates:
                if template_id not in hasil:
                    hasil.append(template_id)
    return hasil


def test_setiap_template_komposisi_kelas_3_sampai_6_punya_tingkat_1_sampai_4():
    # Arrange
    komposisi = _template_komposisi_kelas_3_sampai_6()

    # Act
    tanpa_tingkat = [t for t in komposisi if peta_aspek.tingkat_untuk(t) not in (1, 2, 3, 4)]

    # Assert
    assert len(komposisi) == 49
    assert tanpa_tingkat == []


def test_tingkat_template_hanya_berisi_template_komposisi_kelas_3_sampai_6():
    # Arrange
    komposisi = set(_template_komposisi_kelas_3_sampai_6())

    # Act
    # Template blueprint (topik cek-blueprint dan template bank yang dipakai susunan cek 20 soal) di luar komposisi cek lama.
    blueprint = {t for kelas in cek_materi.kelas_blueprint() for t in cek_materi.urutan_template(kelas)}
    jenis_blueprint = set(topics.ambil("cek-blueprint").templates)
    berlebih = sorted(set(peta_aspek.TINGKAT_TEMPLATE) - komposisi - jenis_blueprint - blueprint)

    # Assert
    assert berlebih == []


@pytest.mark.parametrize("template_id", ["bandingkan_bilangan", "tambah_dasar", "deret_aritmetika", None])
def test_template_di_luar_peta_tidak_punya_tingkat(template_id):
    # Arrange / Act
    hasil = peta_aspek.tingkat_untuk(template_id)

    # Assert
    assert hasil is None


def test_nama_tingkat_persis_empat_label_awam():
    # Arrange / Act / Assert
    assert peta_aspek.NAMA_TINGKAT == {1: "Mengingat", 2: "Memahami", 3: "Menerapkan", 4: "Menalar"}


def test_tingkat_untuk_menolak_template_bukan_teks():
    # Arrange
    template_tidak_sah = 7

    # Act / Assert
    with pytest.raises(ValueError):
        peta_aspek.tingkat_untuk(template_tidak_sah)


def test_tingkat_nilai_awal_sesuai_penilaian_pemilik_draf():
    # Arrange / Act / Assert
    assert peta_aspek.tingkat_untuk("perkalian_dasar") == 1
    assert peta_aspek.tingkat_untuk("median_modus") == 2
    assert peta_aspek.tingkat_untuk("persen_bertingkat") == 4

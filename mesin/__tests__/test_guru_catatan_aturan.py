"""Aturan murni catatan sesi guru (D1): normalisasi teks, materi, dan kelengkapan sebelum kirim. Tanpa I/O."""
from __future__ import annotations

import pytest

import guru_catatan_aturan as aturan


# --- normalisasi teks -------------------------------------------------------------------------

def test_normalisasi_menyeragamkan_akhir_baris_dan_membuang_spasi_tepi():
    # Arrange
    teks = "  baris satu\r\nbaris dua\r  "

    # Act
    hasil = aturan.normalisasi_teks(teks, 100)

    # Assert
    assert hasil == "baris satu\nbaris dua"


def test_normalisasi_mengganti_tab_dengan_spasi():
    assert aturan.normalisasi_teks("nilai\ttempat", 100) == "nilai tempat"


@pytest.mark.parametrize("teks", ["ada\x00nol", "ada\x07bel", "ada\x0bvt", "ada\x85nel"])
def test_normalisasi_menolak_karakter_kontrol(teks):
    with pytest.raises(ValueError):
        aturan.normalisasi_teks(teks, 100)


def test_normalisasi_menolak_teks_di_atas_batas():
    with pytest.raises(ValueError):
        aturan.normalisasi_teks("abc", 2)


def test_normalisasi_menerima_teks_tepat_di_batas():
    assert aturan.normalisasi_teks("ab", 2) == "ab"


def test_normalisasi_menghitung_batas_setelah_crlf_dan_pemangkasan():
    assert aturan.normalisasi_teks("  a\r\nb  ", 3) == "a\nb"


def test_normalisasi_menolak_bukan_teks():
    with pytest.raises(ValueError):
        aturan.normalisasi_teks(None, 10)


# --- materi -----------------------------------------------------------------------------------

def test_baca_materi_membuang_baris_kosong_dan_memangkas_tiap_baris():
    assert aturan.baca_materi("Membandingkan bilangan\n\n  Pembulatan  \n") == [
        "Membandingkan bilangan", "Pembulatan"]


def test_baca_materi_kosong_menghasilkan_daftar_kosong():
    assert aturan.baca_materi("  \n ") == []


def test_baca_materi_menolak_lebih_dari_lima_baris():
    teks = "\n".join(f"materi {nomor}" for nomor in range(6))
    with pytest.raises(ValueError):
        aturan.baca_materi(teks)


def test_baca_materi_menerima_lima_baris_tepat():
    teks = "\n".join(f"materi {nomor}" for nomor in range(5))
    assert len(aturan.baca_materi(teks)) == 5


def test_baca_materi_menolak_baris_lebih_dari_120_karakter():
    with pytest.raises(ValueError):
        aturan.baca_materi("x" * 121)


def test_baca_materi_menerima_baris_tepat_120_karakter():
    assert aturan.baca_materi("x" * 120) == ["x" * 120]


def test_baca_materi_menolak_karakter_kontrol():
    with pytest.raises(ValueError):
        aturan.baca_materi("ada\x00nol")


def test_periksa_materi_menolak_butir_kosong_atau_bukan_teks():
    with pytest.raises(ValueError):
        aturan.periksa_materi(["Pembulatan", ""])
    with pytest.raises(ValueError):
        aturan.periksa_materi(["Pembulatan", 3])


def test_materi_json_bolak_balik_dan_tidak_mengubah_argumen():
    # Arrange
    materi = ["Membandingkan bilangan", "Pembulatan ke puluhan"]

    # Act
    teks = aturan.materi_ke_json(materi)

    # Assert
    assert aturan.materi_dari_json(teks) == materi
    assert materi == ["Membandingkan bilangan", "Pembulatan ke puluhan"]


@pytest.mark.parametrize("teks", ['{"a": 1}', "[1, 2]", "bukan json"])
def test_materi_dari_json_menolak_bentuk_selain_daftar_teks(teks):
    with pytest.raises(ValueError):
        aturan.materi_dari_json(teks)


# --- kelengkapan sebelum kirim ----------------------------------------------------------------

def test_periksa_siap_kirim_menolak_materi_kosong():
    with pytest.raises(ValueError):
        aturan.periksa_siap_kirim([], ["catatan"], None)


def test_periksa_siap_kirim_menolak_catatan_anak_kosong():
    with pytest.raises(ValueError):
        aturan.periksa_siap_kirim(["Pembulatan"], ["catatan", ""], None)


def test_periksa_siap_kirim_menolak_catatan_kelompok_kosong_untuk_mini():
    with pytest.raises(ValueError):
        aturan.periksa_siap_kirim(["Pembulatan"], ["catatan"], "")


def test_periksa_siap_kirim_menerima_privat_tanpa_catatan_kelompok():
    aturan.periksa_siap_kirim(["Pembulatan"], ["catatan"], None)


def test_periksa_siap_kirim_menerima_mini_dengan_catatan_kelompok():
    aturan.periksa_siap_kirim(["Pembulatan"], ["catatan"], "materi kelompok")


def test_status_sah_hanya_draf_dan_terkirim():
    assert aturan.status_sah("draf") and aturan.status_sah("terkirim")
    assert not aturan.status_sah("hapus") and not aturan.status_sah(None)

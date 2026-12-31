"""Soal asli Tryout TKA hasil impor: sah, bergambar lengkap, dan belum membuka halaman tanpa PDF."""
import re

import pytest

import tka_bahan
import tka_soal

# Teks yang menyuruh melihat gambar harus punya gambar.
_MINTA_GAMBAR = re.compile(r"pada gambar|yang diarsir|berdasarkan tabel|dari atas, seperti apa", re.IGNORECASE)
# Pembahasan minimal sepanjang ini; menangkap isian asal seperti "a".
PANJANG_BAHAS = 20


@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_soal_asli_sah_dan_bukan_contoh(nomor):
    assert not tka_soal.contoh(nomor)
    assert tka_soal.periksa(tka_soal.tryout(nomor)) == ()


@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_pembahasan_berisi_dan_gambar_terpasang(nomor):
    for soal in tka_soal.tryout(nomor):
        assert len(soal.bahas) >= PANJANG_BAHAS, soal.no
        if _MINTA_GAMBAR.search(soal.tanya):
            assert soal.gambar == "t%d_%d" % (nomor, soal.no), soal.no


def test_soal_tidak_kembar_antar_tryout():
    """Kalimat boleh sama hanya bila gambarnya berbeda (misalnya soal sudut)."""
    semua = [(soal.tanya, soal.gambar, soal.opsi) for nomor in tka_soal.NOMOR_TRYOUT for soal in tka_soal.tryout(nomor)]
    assert len(set(semua)) == len(semua)


def test_soal_lengkap_tanpa_pdf_tetap_tertutup(monkeypatch, tmp_path):
    monkeypatch.delenv(tka_soal.ENV_PRATINJAU, raising=False)
    monkeypatch.setattr(tka_bahan, "FOLDER", tmp_path)
    assert not tka_soal.terbuka()

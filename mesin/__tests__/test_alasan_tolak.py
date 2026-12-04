"""Unit `alasan_tolak`: empat alasan tetap, catatan opsional, allow-list, karakter kontrol, dan batas panjang.

Murni tanpa I/O dan tanpa server. Data sintetis. Galat isian = ValueError (dipetakan ke copy_isian oleh
admin_pesanan_aksi.jalankan_aman).
"""
from __future__ import annotations

import re

import pytest

import alasan_tolak as at
from form_serial_kit import serialisasi_form
from schema_transfer import BATAS_ALASAN

LABEL_TERPANJANG = "Bukti untuk tagihan lain"  # 24 karakter, label terpanjang
KODE_SAH = ("nominal", "tak_terbaca", "rekening", "tagihan_lain")


# --- empat alasan tetap --------------------------------------------------------------------

def test_empat_kode_memetakan_ke_label_kanonis_tanpa_catatan():
    # Arrange
    harapan = {
        "nominal": "Nominal tidak sesuai",
        "tak_terbaca": "Bukti tidak terbaca",
        "rekening": "Rekening tujuan salah",
        "tagihan_lain": "Bukti untuk tagihan lain",
    }
    # Act
    hasil = {kode: at.susun_alasan({"alasan_kode": kode}) for kode in KODE_SAH}
    # Assert
    assert hasil == harapan
    assert tuple(at.LABEL_ALASAN) == KODE_SAH


def test_catatan_kosong_atau_spasi_saja_hanya_label():
    for catatan in ("", "   ", "   "):
        assert at.susun_alasan({"alasan_kode": "nominal", "catatan": catatan}) == "Nominal tidak sesuai"


def test_catatan_tidak_ada_atau_none_hanya_label():
    assert at.susun_alasan({"alasan_kode": "rekening"}) == "Rekening tujuan salah"
    assert at.susun_alasan({"alasan_kode": "rekening", "catatan": None}) == "Rekening tujuan salah"


def test_catatan_berisi_digabung_dengan_pemisah_titik_spasi_dan_di_strip():
    teks = at.susun_alasan({"alasan_kode": "nominal", "catatan": "  masuk Rp640.000, kurang Rp962  "})
    assert teks == "Nominal tidak sesuai. masuk Rp640.000, kurang Rp962"


# --- allow-list kode --------------------------------------------------------------------------

@pytest.mark.parametrize("kode", ["", "NOMINAL", " nominal", "nominal ", "lainnya", "Nominal tidak sesuai", None, 5,
                                  ["nominal"], {"nominal": 1}])
def test_kode_di_luar_allow_list_ditolak_sebagai_value_error(kode):
    with pytest.raises(ValueError):
        at.susun_alasan({"alasan_kode": kode, "catatan": "uji"})


def test_kode_tidak_ada_ditolak_sebagai_value_error():
    with pytest.raises(ValueError):
        at.susun_alasan({"catatan": "uji"})


def test_alasan_bebas_lama_tanpa_kode_ditolak():
    with pytest.raises(ValueError):
        at.susun_alasan({"alasan": "Nominal kurang"})


# --- karakter kontrol --------------------------------------------------------------------------

@pytest.mark.parametrize("catatan", ["ada\x07kontrol", "x\u200by", "nul\x00", "esc\x1b[0m", 5, ["uji"]])
def test_catatan_berkarakter_kontrol_atau_bukan_teks_ditolak(catatan):
    with pytest.raises(ValueError):
        at.susun_alasan({"alasan_kode": "nominal", "catatan": catatan})


@pytest.mark.parametrize("catatan,harap", [
    ("baris\nbaru", "baris baru"), ("baris\r\nbaru", "baris baru"), ("tab\tdi sini", "tab di sini"),
    ("akhir\n", "akhir"), ("a\r\n\r\nb", "a b")])
def test_baris_baru_dan_tab_textarea_menjadi_spasi(catatan, harap):
    assert at.susun_alasan({"alasan_kode": "nominal", "catatan": catatan}) == "Nominal tidak sesuai. " + harap


def test_catatan_hanya_baris_baru_sama_dengan_tanpa_catatan():
    assert at.susun_alasan({"alasan_kode": "nominal", "catatan": "\t\n"}) == "Nominal tidak sesuai"


# --- batas panjang ---------------------------------------------------------------------------

def test_maks_catatan_diturunkan_dari_batas_dan_label_terpanjang():
    assert at.MAKS_CATATAN == BATAS_ALASAN - len(LABEL_TERPANJANG) - len(". ")
    assert at.MAKS_CATATAN == 174


def test_total_tepat_batas_dengan_label_terpanjang_sah():
    catatan = "a" * at.MAKS_CATATAN
    teks = at.susun_alasan({"alasan_kode": "tagihan_lain", "catatan": catatan})
    assert len(teks) == BATAS_ALASAN


def test_total_melebihi_batas_dengan_label_terpanjang_ditolak():
    with pytest.raises(ValueError):
        at.susun_alasan({"alasan_kode": "tagihan_lain", "catatan": "a" * (at.MAKS_CATATAN + 1)})


def test_catatan_panjang_dengan_label_pendek_masih_di_bawah_batas():
    teks = at.susun_alasan({"alasan_kode": "nominal", "catatan": "a" * (BATAS_ALASAN - 22)})
    assert len(teks) == BATAS_ALASAN


def test_catatan_melebihi_batas_total_dengan_label_pendek_ditolak():
    with pytest.raises(ValueError):
        at.susun_alasan({"alasan_kode": "nominal", "catatan": "a" * (BATAS_ALASAN - 21)})


# --- markup field form ------------------------------------------------------------------------

_FIELD_LAMA = ('<label>Alasan penolakan (dikirim ke orang tua)<select name="alasan_kode" required>'
               '<option value="" disabled selected>Pilih alasan…</option><option value="nominal">Nominal tidak sesuai</option>'
               '<option value="tak_terbaca">Bukti tidak terbaca</option><option value="rekening">Rekening tujuan salah</option>'
               '<option value="tagihan_lain">Bukti untuk tagihan lain</option></select></label>')


def test_field_html_kartu_radio_wajib_tanpa_pilihan_awal_dan_empat_opsi_berurutan():
    isi = at.field_html()
    assert "<legend>Alasan penolakan (dikirim ke orang tua)</legend>" in isi
    assert "<select" not in isi and " checked" not in isi
    assert isi.count('type="radio" name="alasan_kode"') == 4
    assert isi.count(" required") == 4
    # Payload bawaan sama dengan select berplaceholder disabled: tidak ada alasan terkirim.
    assert serialisasi_form(_FIELD_LAMA) == [] == [p for p in serialisasi_form(isi) if p[0] == "alasan_kode"]
    opsi = re.findall(r'value="(\w+)" required><span class="kartu-radio-isi"><span class="kartu-radio-judul">([^<]+)</span>', isi)
    assert opsi == [
        ("nominal", "Nominal tidak sesuai"), ("tak_terbaca", "Bukti tidak terbaca"),
        ("rekening", "Rekening tujuan salah"), ("tagihan_lain", "Bukti untuk tagihan lain"),
    ]


def test_field_html_berisi_textarea_catatan_opsional_dengan_maxlength_dari_modul():
    isi = at.field_html()
    assert '<textarea name="catatan" maxlength="%d" placeholder="Contoh: nominal masuk Rp640.000, kurang Rp962.">' \
        % at.MAKS_CATATAN in isi
    textarea = re.search(r"<textarea[^>]*>", isi).group(0)
    assert " required" not in textarea


def test_copy_galat_alasan_menyebut_aturan_pilihan_dan_karakter_kontrol():
    assert "Pilih salah satu alasan; catatan opsional tanpa karakter kontrol." in at.COPY_GALAT_ALASAN

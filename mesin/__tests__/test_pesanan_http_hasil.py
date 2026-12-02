"""CTA pesan di halaman hasil cek (Fase 3c-3) dan kestabilan halaman hasil Fase 2.

Gerbang tertutup / tanpa token: halaman hasil tidak memuat satu byte pun CTA pesan, dan isi hasil tetap tampil.
Kontrak ini dulu dipatok hash golden byte-per-byte; diganti pemeriksaan perilaku (2 Des 2026) karena hash ikut
berubah oleh perubahan tampilan bersama yang disengaja (mis. menu topbar guru ce9c81b6) tanpa mengubah kontrak.
"Tanpa byte pesan" dijaga eksplisit oleh test_cta_pesan_tidak_meninggalkan_byte_saat_token_none.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_pages  # noqa: E402
import funnel_pages  # noqa: E402
import pesanan  # noqa: E402
import pesanan_http  # noqa: E402
from pesanan_http_kit import (  # noqa: E402
    AKUN_A, HASIL, PESAN, POLA_TOKEN, bayar, cek_selesai, jam, keluarga, mulai_cek, minta_mentah,
    server, tertutup,
)

HASIL_SELESAI = {"status": "selesai", "skor": 72, "kategori": "Cukup baik",
                 "ringkasan": {"kuat": ["Pola bilangan"], "perlu": ["Statistika"]}, "jumlah_soal": 15}
HASIL_BELUM = {"status": "belum_selesai", "skor": None, "kategori": None,
               "ringkasan": {"kuat": [], "perlu": []}, "jumlah_soal": 15}


def _render(hasil, **kw):
    return cek_pages.halaman_hasil(("guru", "guru"), hasil, "Anak Sintetis", "123.tok", **kw)


def test_renderer_tanpa_token_pesan_tanpa_cta_pesan_dan_isi_hasil_tetap_tampil():
    # Arrange / Act
    selesai = _render(HASIL_SELESAI).decode()
    belum = _render(HASIL_BELUM).decode()

    # Assert: tanpa token tidak ada CTA pesan sama sekali, di kedua keadaan
    for isi in (selesai, belum):
        assert f'action="{PESAN}"' not in isi
        assert 'id="judul-pesan"' not in isi
        assert cek_pages.COPY_TOMBOL_PESAN not in isi
    # isi hasil selesai tetap tampil
    for teks in ("72", "Cukup baik", "Pola bilangan", "Statistika", "Anak Sintetis"):
        assert teks in selesai, teks
    # token None sama persis dengan tanpa argumen
    assert _render(HASIL_SELESAI, token_pesan=None) == _render(HASIL_SELESAI)


def test_cta_pesan_tidak_meninggalkan_byte_saat_token_none():
    tanpa = _render(HASIL_SELESAI)
    dengan = _render(HASIL_SELESAI, token_pesan="9.abc")
    blok = cek_pages._blok_pesan("9.abc").encode()
    assert cek_pages._blok_pesan(None) == "" and blok in dengan
    assert dengan.replace(blok, b"") == tanpa


def test_renderer_dengan_token_pesan_menambah_hanya_form_pesan():
    isi = _render(HASIL_SELESAI, token_pesan="9.abc").decode()
    assert f'action="{PESAN}"' in isi and 'value="9.abc"' in isi and funnel_pages.COPY_HARGA in isi
    assert "Rp" + format(pesanan.RUPIAH_PAKET, ",").replace(",", ".") in funnel_pages.COPY_HARGA
    assert cek_pages.COPY_TOMBOL_PESAN in isi
    # hasil belum selesai tidak pernah memuat CTA pesan, bagaimanapun argumennya
    assert PESAN not in _render(HASIL_BELUM, token_pesan="9.abc").decode()


def test_gerbang_tertutup_halaman_hasil_selesai_tanpa_cta_pesan(tertutup):
    cek_selesai(tertutup)
    kode, isi, _t = minta_mentah(tertutup, HASIL, AKUN_A)
    assert kode == 200 and "Skor keseluruhan" in isi
    assert PESAN not in isi and cek_pages.COPY_TOMBOL_PESAN not in isi
    assert isi.count('name="token"') == 0  # hasil selesai Fase 2 tidak punya form sama sekali


def test_gerbang_terbuka_hasil_selesai_menampilkan_form_pesan_dengan_token_sah(bayar):
    cek_selesai(bayar)
    kode, isi, _t = minta_mentah(bayar, HASIL, AKUN_A)
    assert kode == 200 and f'action="{PESAN}"' in isi and cek_pages.COPY_TOMBOL_PESAN in isi
    tok = POLA_TOKEN.search(isi).group(1)
    from pesanan_http_kit import principal_basic_untuk
    assert pesanan_http.token_sah(principal_basic_untuk(AKUN_A), None, "pesan", tok)
    assert not pesanan_http.token_sah(principal_basic_untuk(AKUN_A), None, "buat", tok)


def test_gerbang_terbuka_hasil_belum_selesai_tanpa_form_pesan(bayar):
    mulai_cek(bayar, AKUN_A)
    kode, isi, _t = minta_mentah(bayar, HASIL, AKUN_A)
    assert kode == 200 and PESAN not in isi


def test_gerbang_terbuka_tetapi_funnel_mati_hasil_tanpa_cta(bayar, monkeypatch):
    cek_selesai(bayar)
    monkeypatch.setenv("FUNNEL_AKTIF", "0")
    kode, isi, _t = minta_mentah(bayar, HASIL, AKUN_A)
    assert PESAN not in isi and "belum dibuka" in isi.lower()

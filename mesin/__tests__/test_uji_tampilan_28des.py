"""Regresi temuan daftar uji 28 Des 2026: papan coret di iPhone (A8), baris pulau Peta (B12), petunjuk konsultasi (B16)."""
from __future__ import annotations

import re
from types import SimpleNamespace

import pytest

import cek_anak_pages
import cek_anak_style
import orang_tua_pages
import peta_style_laporan_v3 as gaya_v3
import tugas_coret_browser as tcb
from test_orang_tua_layout_mockup import _data_ortu

URL_WA = "https://wa.me/620000000000"


def _aturan(css: str, pemilih: str) -> str:
    return re.search(r"(?m)^" + re.escape(pemilih) + r" \{(.*?)\}", css, re.S).group(1)


def _css_cek_anak() -> str:
    return "\n".join(v for v in vars(cek_anak_style).values() if isinstance(v, str))


@pytest.mark.parametrize("css, pemilih", [(_css_cek_anak(), ".papan"), (tcb.GAYA_PAPAN_TUGAS, ".tugas-papan")])
def test_papan_coret_tidak_bisa_diseleksi_sebagai_teks(css, pemilih):
    aturan = _aturan(css, pemilih)
    assert "-webkit-user-select: none" in aturan and "-webkit-touch-callout: none" in aturan


@pytest.mark.parametrize("skrip", [cek_anak_pages.SKRIP_PAPAN, tcb.SKRIP_PAPAN_TUGAS])
def test_papan_coret_menahan_touchstart_bawaan(skrip):
    assert "addEventListener('touchstart', function (e) { e.preventDefault(); }, {passive: false})" in skrip


def test_jarak_baris_pulau_melebihi_geseran_pulau_genap():
    jarak, geser = (int(n[:-2]) for n in (gaya_v3.JARAK_BARIS_PULAU, gaya_v3.GESER_PULAU_GENAP))
    assert jarak >= geser + 16  # bayangan 6px dan lencana nomor 10px
    assert "gap: " + gaya_v3.JARAK_BARIS_PULAU in _aturan(gaya_v3.GAYA_PETA_V3, ".ortu-peta-v3-jalur-st")


def test_kartu_konsultasi_memberi_cara_mengatur_waktu():
    kartu = orang_tua_pages._kartu_konsultasi(URL_WA)
    assert "Konsultasi 20 menit dengan Guru" in kartu and f'href="{URL_WA}"' in kartu
    assert "<a " not in orang_tua_pages._kartu_konsultasi("")


def test_halaman_peta_kosong_tidak_menampilkan_konsultasi():
    assert b'id="ortu-konsultasi"' not in orang_tua_pages.halaman_peta(_data_ortu(), nomor_wa=URL_WA)


def test_halaman_peta_terbit_menampilkan_konsultasi_setelah_laporan(monkeypatch):
    monkeypatch.setattr(orang_tua_pages.peta_laporan_ortu_pages, "blok_peta", lambda peta: "<i>LAPORAN</i>")
    isi = orang_tua_pages.halaman_peta(SimpleNamespace(peta={"isi": {}}, kode_murid=None), nomor_wa=URL_WA).decode()
    assert isi.index("LAPORAN") < isi.index('id="ortu-konsultasi"')

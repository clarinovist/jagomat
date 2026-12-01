"""Pembungkus bagian versi 4 di halaman 2 laporan Peta: "Aspek berpikir" dan "Jenis kesalahan" dalam satu baris dua kolom.

Hanya isi versi 4 yang menghasilkan keluaran; versi 1-3 menghasilkan string kosong, sehingga halamannya tetap
byte-identik. Bila salah satu kartu tidak ada (semua tingkat tanpa soal), kartu yang tersisa melebar penuh.
"""
from __future__ import annotations

import peta_laporan_snapshot as snap
import peta_v4_aspek_html as aspek_html
import peta_v4_kesalahan_html as kesalahan_html

KELAS_BUNGKUS = "ortu-peta-v4-berpikir-st ortu-peta-v3-dua-st"


def bagian_berpikir(isi: dict) -> str:
    """Satu bungkus HTML untuk isi versi 4; string kosong untuk versi lain."""
    if isi.get("versi") != snap.VERSI_ISI_V4:
        return ""
    # LPV-3a: snapshot v4 yang semua templatnya tanpa tingkat tidak menampilkan kartu kosong (aspek maupun kesalahan).
    if not any(baris["total"] > 0 for baris in isi.get("aspek") or ()):
        return ""
    kartu_aspek = aspek_html.bagian_aspek(isi)
    kartu_salah = kesalahan_html.bagian_kesalahan(isi)
    return f'<div class="{KELAS_BUNGKUS}">{kartu_aspek}{kartu_salah}</div>'

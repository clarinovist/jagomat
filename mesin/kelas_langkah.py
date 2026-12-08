"""Penanda langkah pembelian kelas: bar empat segmen dan keterangan "Langkah N dari 4 · <nama>". Fungsi murni, tanpa DB/HTTP.

Dipakai di layar Bayar (`kelas_pages.halaman_tagihan`), Jadwal (kartu pilih kelompok Mini dengan nama "Kelompok" dan kartu
pola Private lewat `kelas_private_pages.kartu_pola`), Ringkasan, dan Terdaftar. Langkah sekarang bertanda
`aria-current="step"`; langkah sampai nomor itu bertanda `lg-langkah-aktif` (warna bar, CSS di `harian_langganan_style`).
"""
from __future__ import annotations

import html
from typing import Optional

LANGKAH = ("Ringkasan", "Bayar", "Jadwal", "Terdaftar")
JUMLAH_LANGKAH = len(LANGKAH)
RINGKASAN = 1
BAYAR = 2
JADWAL = 3
TERDAFTAR = 4
NAMA_KELOMPOK = "Kelompok"
COPY_AKSESIBEL = "Langkah pembelian kelas"


def _periksa_nomor(nomor: int) -> int:
    if type(nomor) is not int or not 1 <= nomor <= JUMLAH_LANGKAH:
        raise ValueError("nomor langkah harus 1 sampai %d" % JUMLAH_LANGKAH)
    return nomor


def _butir(nomor: int, sekarang: int) -> str:
    kelas = ' class="lg-langkah-aktif"' if nomor <= sekarang else ""
    atribut = ' aria-current="step"' if nomor == sekarang else ""
    return f'<li{kelas}{atribut}><span class="ceria-sr">{nomor} {html.escape(LANGKAH[nomor - 1])}</span></li>'


def penanda_langkah(nomor: int, nama: Optional[str] = None) -> str:
    """Bar empat langkah dan keterangan 'Langkah N dari 4 · nama' (nama bawaan = nama langkah); nomor di luar 1..4 = ValueError."""
    _periksa_nomor(nomor)
    butir = "".join(_butir(n, nomor) for n in range(1, JUMLAH_LANGKAH + 1))
    keterangan = html.escape(nama or LANGKAH[nomor - 1])
    return ('<div class="lg-langkah-alur">'
            f'<ol class="lg-langkah" aria-label="{COPY_AKSESIBEL}">{butir}</ol>'
            f'<p class="lg-langkah-ket">Langkah {nomor} dari {JUMLAH_LANGKAH} · {keterangan}</p></div>')

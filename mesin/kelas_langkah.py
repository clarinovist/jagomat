"""Penanda langkah pembelian kelas: "Langkah N dari 4 · <nama>" dan daftar empat langkah. Fungsi murni, tanpa DB/HTTP.

Dipakai di layar Bayar (`kelas_pages.halaman_tagihan`), Jadwal (kartu pilih kelompok Mini dan kartu pola Private, lewat
`kelas_private_pages.kartu_pola`), Ringkasan, dan Terdaftar.
Pola daftar langkah sama dengan `lg-langkah` di halaman tagihan: butir sekarang bertanda `aria-current="step"`.
"""
from __future__ import annotations

import html

LANGKAH = ("Ringkasan", "Bayar", "Jadwal", "Terdaftar")
JUMLAH_LANGKAH = len(LANGKAH)
RINGKASAN = 1
BAYAR = 2
JADWAL = 3
TERDAFTAR = 4
COPY_AKSESIBEL = "Langkah pembelian kelas"


def _periksa_nomor(nomor: int) -> int:
    if type(nomor) is not int or not 1 <= nomor <= JUMLAH_LANGKAH:
        raise ValueError("nomor langkah harus 1 sampai %d" % JUMLAH_LANGKAH)
    return nomor


def _butir(nomor: int, sekarang: int) -> str:
    atribut = ' aria-current="step"' if nomor == sekarang else ""
    return f"<li{atribut}>{nomor} {html.escape(LANGKAH[nomor - 1])}</li>"


def penanda_langkah(nomor: int) -> str:
    """Teks 'Langkah N dari 4 · nama' dan daftar empat langkah dengan langkah sekarang bertanda; nomor di luar 1..4 = ValueError."""
    _periksa_nomor(nomor)
    butir = "".join(_butir(n, nomor) for n in range(1, JUMLAH_LANGKAH + 1))
    return ('<div class="lg-langkah-alur">'
            f'<p class="lg-kecil">Langkah {nomor} dari {JUMLAH_LANGKAH} · {html.escape(LANGKAH[nomor - 1])}</p>'
            f'<ol class="lg-langkah" aria-label="{COPY_AKSESIBEL}">{butir}</ol></div>')

"""Bagian visual kartu "Latihan Harian" di halaman orang tua (mockup V1/V2, disetujui Pemilik 17 Des 2026).

Murni render dari angka yang sudah ada di `RingkasanHarian`: deret tujuh hari bercentang, cincin persen tepat, dan dua
angka besar. Tidak ada data, query, atau gerbang baru. Semua teks di-escape; warna hanya lewat kelas CSS
(`orang_tua_style_mockup`), jadi tidak ada hex di markup. `RingkasanHarian.hari` adalah 7 hari WIB terakhir (bergulir,
berakhir hari ini), BUKAN pekan Senin-Minggu: tiap nama hari muncul tepat sekali, tetapi urutan kolom tetap Sen..Min.
Karena itu kartu memberi keterangan "7 hari terakhir" dan tidak menandai "hari ini".
"""
from __future__ import annotations

import html
import math
from typing import Collection, Optional

import playful_components as C

JUMLAH_HARI = len(C.HARI_PEKAN)
COPY_RENTANG = "7 hari terakhir"
COPY_BELUM_BERLATIH = "Belum berlatih " + COPY_RENTANG
COPY_CHIP_GRATIS = "Gratis 1 sesi per hari"
COPY_HARI_LATIHAN = "hari latihan"
COPY_SOAL_DIKERJAKAN = "soal dikerjakan"
COPY_TEPAT = "tepat"
COPY_PERSEN_BELUM_ADA = "belum ada persen tepat"

_UKURAN_CINCIN = 68
_TENGAH = _UKURAN_CINCIN // 2
_JARI_JARI = 28
_KELILING = 2 * math.pi * _JARI_JARI
_PERSEN_PENUH = 100
_CENTANG = ('<svg viewBox="0 0 12 12" aria-hidden="true" focusable="false">'
            '<path d="M2.5 6.5l2.5 2.5 4.5-5"/></svg>')


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def kepala(judul: str, chip: str = "", chip_hijau: bool = False) -> str:
    """Kepala kartu: judul dan (opsional) satu chip di kanan; `chip` kosong berarti tanpa chip."""
    kelas = "ortu-chip-st ortu-chip-hijau-st" if chip_hijau else "ortu-chip-st"
    penanda = f'<span class="{kelas}">{_e(chip)}</span>' if chip else ""
    return f'<div class="ortu-kepala-k-st"><h2>{_e(judul)}</h2>{penanda}</div>'


def deret_hari(terisi: Collection[int]) -> str:
    """Tujuh hari Sen..Min: hari berlatih = lingkaran terisi bercentang, hari lain = cincin kosong.

    `terisi` = indeks 0..6 (0 = Senin). Wadah berperan gambar dengan satu label ringkas untuk pembaca layar.
    """
    sah = set(terisi)
    if not sah <= set(range(JUMLAH_HARI)):
        raise ValueError(f"indeks hari harus 0..6: {sorted(sah)!r}")
    butir = "".join(
        f'<span class="ortu-hari-isi-st"><i>{_CENTANG}</i>{_e(nama)}</span>' if i in sah
        else f'<span><i></i>{_e(nama)}</span>'
        for i, nama in enumerate(C.HARI_PEKAN))
    label = f"{len(sah)} dari {JUMLAH_HARI} hari berlatih"
    return f'<div class="ortu-hari-st" role="img" aria-label="{_e(label)}">{butir}</div>'


def keterangan_rentang() -> str:
    return f'<p class="ortu-kecil-st ortu-rentang-st">{_e(COPY_RENTANG)}</p>'


def cincin_persen(persen: Optional[int], teks: str) -> str:
    """Donat persen tepat: jalur netral + busur teal, `teks` di tengah. Busur tidak digambar bila persen None atau 0."""
    if persen is not None and not 0 <= persen <= _PERSEN_PENUH:
        raise ValueError(f"persen harus 0..100 atau None: {persen!r}")
    label = COPY_PERSEN_BELUM_ADA if persen is None else f"{persen}% {COPY_TEPAT}"
    pusat = f'cx="{_TENGAH}" cy="{_TENGAH}" r="{_JARI_JARI}"'
    busur = ""
    if persen:
        panjang = _KELILING * persen / _PERSEN_PENUH
        busur = (f'<circle class="ortu-cincin-busur" {pusat} stroke-dasharray="{panjang:.1f} {_KELILING:.1f}" '
                 f'transform="rotate(-90 {_TENGAH} {_TENGAH})"/>')
    return (f'<svg class="ortu-cincin-st" viewBox="0 0 {_UKURAN_CINCIN} {_UKURAN_CINCIN}" role="img" '
            f'aria-label="{_e(label)}"><circle class="ortu-cincin-jalur" {pusat}/>{busur}'
            f'<text class="ortu-cincin-teks" x="{_TENGAH}" y="30" text-anchor="middle" '
            f'dominant-baseline="central">{_e(teks)}</text>'
            f'<text class="ortu-cincin-sub" x="{_TENGAH}" y="44" text-anchor="middle" '
            f'dominant-baseline="central">{_e(COPY_TEPAT)}</text></svg>')


def _angka_besar(angka, label: str) -> str:
    return f'<p class="ortu-angka-st"><b>{_e(angka)}</b><span>{_e(label)}</span></p>'


def baris_ringkasan(persen: Optional[int], teks_persen: str, jumlah_hari: int, soal_dikerjakan: int) -> str:
    """Satu baris: cincin persen tepat, lalu angka besar hari latihan dan soal dikerjakan."""
    return (f'<div class="ortu-ringkas-st">{cincin_persen(persen, teks_persen)}'
            f'{_angka_besar(jumlah_hari, COPY_HARI_LATIHAN)}{_angka_besar(soal_dikerjakan, COPY_SOAL_DIKERJAKAN)}</div>')


def keadaan_kosong() -> str:
    """Belum pernah berlatih: tujuh hari kosong dan satu baris kecil rata tengah; tanpa cincin dan tanpa angka."""
    return (deret_hari(()) + f'<p class="ortu-kecil-st ortu-rentang-st">{_e(COPY_BELUM_BERLATIH)}</p>')

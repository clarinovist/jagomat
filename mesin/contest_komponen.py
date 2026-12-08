"""Potongan HTML bersama halaman anak Latihan Lomba: tautan beranda, maskot, hitung mundur, target harian.

Dipakai halaman awal, konfirmasi, hasil, dan kartu beranda murid. Murni render (tanpa DB, tanpa skrip);
semua teks yang berasal dari luar di-escape. CSS-nya ada di `contest_style` (GAYA_LOMBA/GAYA_AWAL/GAYA_BERANDA).
"""
from __future__ import annotations

import html

import brand
import murid_shell as MS

ALAMAT_BERANDA = "/murid"
UKURAN_MASKOT = 96
_PERSEN_PENUH = 100


_SVG = ('<svg width="{u}" height="{u}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{isi}</svg>')
IKON_PIALA = _SVG.format(u=24, isi='<path d="M8 4h8v5a4 4 0 0 1-8 0z"/><path d="M8 6H5a3 3 0 0 0 3 4M16 6h3a3 3 0 0 1-3 4'
                                   'M12 13v4M8 21h8M9 17h6"/>')
_JAM = '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'
IKON_JAM = _SVG.format(u=22, isi=_JAM)
IKON_JAM_KECIL = _SVG.format(u=16, isi=_JAM)
_BINTANG = '<path d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5L2.5 9.4l6.6-.9z" fill="currentColor"/>'
IKON_BINTANG = _SVG.format(u=22, isi=_BINTANG)
IKON_BINTANG_KECIL = _SVG.format(u=14, isi=_BINTANG)


def bilah_beranda() -> str:
    """Topbar murid dengan satu tautan kembali ke beranda di slot kanan."""
    return MS.topbar_murid(f'<a class="tautan-beranda" href="{ALAMAT_BERANDA}">'
                           '<span aria-hidden="true">←</span>&nbsp;Beranda</a>')


def maskot_kartu(pose: str) -> str:
    """Maskot hiasan (alt kosong) untuk kepala kartu."""
    return brand.maskot(pose, UKURAN_MASKOT, kelas="maskot-kartu")


def blok_hitung_mundur(teks: str) -> str:
    """Kalimat hitung mundur; kosong bila tidak perlu tampil."""
    return f'<p class="hitung-mundur">{html.escape(teks)}</p>' if teks else ""


def persen_target(selesai: int, target: int) -> int:
    """Persen bar target, dibatasi 0-100; 0 bila target 0."""
    if target <= 0:
        return 0
    return max(0, min(_PERSEN_PENUH, selesai * _PERSEN_PENUH // target))


def blok_target(selesai: int, target: int) -> str:
    """"Target hari ini 1 dari 2" + bar progres (div berlebar persen, tanpa JS); kosong bila target 0."""
    if target <= 0:
        return ""
    lebih = int(selesai) - int(target)
    capai = ('<p class="target-capai">Target hari ini tercapai!</p>' if lebih == 0 else "")
    teks = (f"Target hari ini tercapai, {int(selesai)} latihan (lebih {lebih})" if lebih > 0
            else f"Target hari ini {int(selesai)} dari {int(target)}")
    return (f'<div class="target"><p class="target-teks">{teks}</p>'
            f'<div class="bar-target" role="progressbar" aria-label="Target hari ini" aria-valuemin="0" '
            f'aria-valuemax="{int(target)}" aria-valuenow="{min(int(selesai), int(target))}">'
            f'<div class="bar-target-isi" style="width:{persen_target(selesai, target)}%"></div></div>{capai}</div>')

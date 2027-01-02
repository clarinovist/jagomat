"""Pintu masuk ke `/tka` dari halaman publik: satu tautan di menu dan satu pita di beranda.

Kosong selama TKA tertutup, supaya halaman lain tidak menautkan alamat yang belum ada. Murni render kecuali
`tka_soal.terbuka()`. CSS: `funnel-nav-tka-st` di `funnel_style`, `cek-tka-*-st` di `funnel_landing_style`.
"""
from __future__ import annotations

import html

import tka_mapel
import tka_soal

JALUR = "/tka"
COPY_MENU = "TKA Kelas 6"
COPY_JUDUL = "Anak kelas 6? Tryout TKA gratis"
COPY_ISI = "%d soal %s, hasilnya langsung per materi. Ujiannya %s."
COPY_TOMBOL = "Lihat Tryout TKA"
MASKOT = "/aset/maskot-berhitung-v4-240.png"
TANGGAL_UJIAN = "Ujian"


def tautan_menu() -> str:
    """Tautan menu; tetap tampil di HP, tidak seperti tautan menu lain."""
    if not tka_soal.terbuka():
        return ""
    return f'<a class="landing-nav-st funnel-nav-tka-st" href="{JALUR}">{html.escape(COPY_MENU)}</a>\n'


def pita_beranda() -> str:
    """Pita tepat di bawah pembuka beranda. Bukan tombol koral: tombol utama beranda tetap tes gratis."""
    if not tka_soal.terbuka():
        return ""
    from tka_landing_pages import TANGGAL  # tertunda: modul itu mengimpor funnel_pages

    isi = COPY_ISI % (tka_soal.JUMLAH_SOAL, tka_mapel.nama_tayang(" atau "), dict(TANGGAL)[TANGGAL_UJIAN])
    return f"""
<section class="cek-w-st cek-tka-bungkus-st" aria-labelledby="judul-tka"><div class="cek-tka-st">
  <img src="{MASKOT}" alt="" width="120" height="120">
  <div class="cek-tka-isi-st"><h2 id="judul-tka">{html.escape(COPY_JUDUL)}</h2><p>{html.escape(isi)}</p></div>
  <a class="cek-tka-tombol-st" href="{JALUR}">{html.escape(COPY_TOMBOL)}</a>
</div></section>"""

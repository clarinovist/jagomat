"""CSS mode gelap beranda murid (`/murid`): palet Laut Malam, mengikuti preferensi perangkat.

Dimuat paling akhir oleh `student_pages.halaman_daftar_sesi_baru`. Markup dan mode terang tidak berubah. Seperti gaya
terangnya, bagian kartu lomba hanya dimuat saat lomba aktif dan bagian kartu les hanya saat anak punya paket.
"""
from __future__ import annotations

import design_tokens as T
from gelap_dasar import dasar, kartu_les, media

_B = "body.st.murid-beranda-st"
_KARTU = f"background: {T.MALAM_KARTU}; border-color: {T.MALAM_BORDER}; color: {T.MALAM_TEKS};"
_PIL_TEAL = f"background: {T.MALAM_KARTU}; border-color: {T.MALAM_AKSEN}; color: {T.MALAM_AKSEN};"

_TEAL_TERANG = f"background: {T.MALAM_AKSEN}; color: {T.MALAM_LATAR};"
_REDUP = ", ".join(f"{_B} {s}" for s in (
    ".murid-meta-st", ".murid-jumlah-st", ".murid-tahap-st", ".murid-kaki-st", ".murid-kepala-bagian-st span",
    ".ceria-titik li", ".murid-riwayat-st summary span span", ".la-sapa-meta", ".st-badge.netral"))
_TEKS = ", ".join(f"{_B} {s}" for s in (
    ":is(h1, h2, h3)", ".murid-judul-sampul-st", ".murid-judul-kartu-st", ".hr-kelas", ".murid-riwayat-st summary b"))
_AKSEN = ", ".join(f"{_B} {s}" for s in (
    ".murid-label-utama-st", ".st-kartu-baris[data-utama] .murid-tahap-st", ".murid-aksi-st", ".st-badge.diagnostik",
    ".murid-riwayat-st summary .murid-ikon-st"))

GAYA_BERANDA_GELAP = media(dasar(_B) + f"""
  {_TEKS} {{ color: {T.MALAM_TEKS}; }}
  {_REDUP} {{ color: {T.MALAM_REDUP}; }}
  {_AKSEN} {{ color: {T.MALAM_AKSEN}; }}
  {_B} .st-badge.review {{ color: {T.MALAM_HANGAT_TEKS}; }}
  {_B} .murid-ikon-topik-st {{ background: {T.MALAM_AKSEN_LATAR}; color: {T.MALAM_AKSEN}; }}
  {_B} .ceria-ortu {{ border: {T.TEBAL_GARIS} solid {T.MALAM_BORDER}; }}
  {_B} .murid-lewati-st {{ background: {T.MALAM_KARTU}; color: {T.MALAM_TEKS}; }}
  {_B} .murid-sapa-st {{ background: {T.MALAM_AKSEN_LATAR}; }}
  {_B} .murid-sapa-st .ceria-hero, {_B} .murid-sapa-st .ceria-hero :is(h1, h2, h3) {{ color: {T.MALAM_TEKS}; }}
  {_B} .murid-sapa-st .ceria-hero > p, {_B} .murid-sapa-st .ceria-hint-hero {{ color: {T.MALAM_REDUP}; }}
  {_B} .st-banner-sukses {{ background: {T.MALAM_BAIK_LATAR}; border-color: {T.MALAM_BAIK_BORDER}; color: {T.MALAM_BAIK_TEKS}; }}
  {_B} .st-kartu, {_B} .st-kartu-baris, {_B} .st-kartu-baris[data-utama], {_B} .murid-keadaan-st, {_B} .murid-riwayat-st {{ {_KARTU} }}
  {_B} .st-kartu-baris .st-jumlah-soal {{ background: {T.MALAM_KARTU}; color: {T.MALAM_TEKS}; }}
  {_B} .murid-menunggu-st {{ background: {T.MALAM_KARTU}; border-color: {T.MALAM_HANGAT_BORDER}; color: {T.MALAM_TEKS}; }}
  {_B} .murid-menunggu-st > h2 {{ background: {T.MALAM_HANGAT_LATAR}; color: {T.MALAM_HANGAT_TEKS}; }}
  {_B} a.ortu-tautan-st, {_B} a.murid-kabari-st {{ {_PIL_TEAL} }}
  {_B} .murid-ik-st {{ background: {T.MALAM_AKSEN_LATAR}; color: {T.MALAM_AKSEN}; }}
  {_B} .murid-ik-st.murid-ik-api-st {{ background: {T.MALAM_SALAH_LATAR}; color: {T.MALAM_SALAH_TEKS}; }}
  {_B} .murid-ik-st.murid-ik-bintang-st {{ background: {T.MALAM_HANGAT_LATAR}; color: {T.MALAM_HANGAT_TEKS}; }}
  {_B} .st-kartu.murid-buka-peta-st {{ background: {T.MALAM_HANGAT_LATAR}; border-color: {T.MALAM_HANGAT_BORDER}; }}
  {_B} .murid-buka-peta-st .murid-ik-st {{ background: {T.MALAM_KARTU}; color: {T.MALAM_HANGAT_TEKS}; }}
  {_B} .murid-cek-st {{ background: {T.MALAM_KARTU}; border-color: {T.MALAM_AKSEN}; }}
  {_B} .murid-cek-st.lanjut {{ border-color: {T.MALAM_SALAH_BORDER}; }}
  {_B} .murid-cek-atas-st h2 {{ color: {T.MALAM_AKSEN}; }}
  {_B} .murid-cek-st.lanjut .murid-cek-atas-st h2 {{ color: {T.MALAM_SALAH_TEKS}; }}
  {_B} .murid-cek-chip-st {{ background: {T.MALAM_AKSEN_LATAR}; color: {T.MALAM_AKSEN}; }}
  {_B} .murid-cek-teks-st {{ color: {T.MALAM_TEKS}; }}
""")

# Hanya saat lomba aktif: beranda tanpa lomba tidak boleh memuat CSS lomba (`test_student_home`).
GAYA_BERANDA_LOMBA_GELAP = media(f"""
  {_B} .lomba-beranda {{ border: {T.TEBAL_GARIS} solid {T.MALAM_BORDER}; }}
  {_B} .lomba-beranda a.lb-tombol {{ {_TEAL_TERANG} }}
  {_B} .lb-catatan {{ background: {T.MALAM_KARTU}; color: {T.MALAM_REDUP}; }}
""")

# Hanya saat anak punya paket les (pasangan `les_anak_style.GAYA_KARTU`).
GAYA_BERANDA_LES_GELAP = media(kartu_les(_B))

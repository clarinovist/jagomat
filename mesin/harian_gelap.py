"""CSS mode gelap halaman Latihan Harian anak: palet Laut Malam (`T.MALAM_*`), mengikuti preferensi perangkat.

Dimuat `harian_pages.dokumen`, jadi berlaku di beranda tingkat, layar soal, ringkasan, dan layar gagal (layar soal
dan ringkasan yang sama dipakai Ulangi soal salah). Seluruh aturan berada di dalam satu
`@media screen and (prefers-color-scheme: dark)`, jadi mode terang dan cetak tidak berubah. Tiap selektor diawali
`body.st` supaya menang atas aturan terang yang ditimpanya.

Markup tidak berubah: benar/salah tetap bertanda teks ("Jawaban benar", "Jawabanmu"), bukan warna saja. Tiga
keadaan pilihan (jawaban maupun kelas) dibedakan lebih dari satu isyarat: biasa (bingkai abu-biru), terpilih (bingkai
teal lebih tebal, isi teal tua, lingkaran terisi), fokus keyboard (cincin amber di luar bingkai).
Diagram SVG bertinta gelap diberi alas terang lokal; warna diagram tidak dibalik.
"""
from __future__ import annotations

import design_tokens as T
from gelap_dasar import MEDIA_GELAP

_B = "body.st"
_TOPBAR = f"{_B} .murid-topbar-st"
_PILIH = f"{_B} .hr-pilih"
_BARIS = f"{_B} .hr-baris"
_TERPILIH = f"background: {T.MALAM_AKSEN_LATAR}; border-color: {T.MALAM_AKSEN}; box-shadow: inset 0 0 0 1px {T.MALAM_AKSEN};"
_BULAT_TERPILIH = f"color: {T.MALAM_LATAR}; background: {T.MALAM_AKSEN};"

GAYA_HARIAN_GELAP = f"""
{MEDIA_GELAP} {{
  :root {{ color-scheme: dark; }}
  {_B} {{ background: {T.MALAM_LATAR}; color: {T.MALAM_TEKS}; }}
  {_TOPBAR} {{ border-bottom-color: {T.MALAM_BORDER}; }}
  {_TOPBAR} .murid-brand-st, {_TOPBAR} > a {{ color: {T.MALAM_AKSEN}; }}
  {_TOPBAR} > a:hover {{ background: {T.MALAM_KARTU}; }}
  {_TOPBAR} a:focus-visible, {_B} .hr-isi :focus-visible {{ outline-color: {T.MALAM_FOKUS}; }}
  {_B} .hr-redup, {_B} .hr-catatan-kelas {{ color: {T.MALAM_REDUP}; }}
  {_B} .hr-kartu {{ background: {T.MALAM_KARTU}; border-color: {T.MALAM_BORDER}; }}
  {_B} .hr-tombol.teal, {_B} .hr-tombol.teal:hover {{ color: {T.MALAM_LATAR}; background: {T.MALAM_AKSEN}; }}
  {_B} .hr-tombol.sekunder {{ color: {T.MALAM_TEKS}; background: {T.MALAM_KARTU}; border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_B} .hr-tombol.sekunder:hover {{ border-color: {T.MALAM_AKSEN}; }}
  {_B} .ceria-banner.ceria-betul {{ background: {T.MALAM_BAIK_LATAR}; border-color: {T.MALAM_BAIK_BORDER}; color: {T.MALAM_BAIK_TEKS}; }}
  {_B} .ceria-banner.ceria-hampir {{ background: {T.MALAM_HANGAT_LATAR}; border-color: {T.MALAM_HANGAT_BORDER}; color: {T.MALAM_HANGAT_TEKS}; }}
  {_B} .ceria-maskot-baris .ceria-gelembung {{ background: {T.MALAM_KARTU}; color: {T.MALAM_TEKS}; }}
  {_B} .ceria-maskot-baris .ceria-gelembung::before {{ border-right-color: {T.MALAM_KARTU}; }}
  {_B} .ceria-maskot-baris .ceria-gelembung b {{ color: {T.MALAM_SOROT}; }}
  {_B} .ceria-ortu {{ border: {T.TEBAL_GARIS} solid {T.MALAM_BORDER}; }}

  /* Layar soal */
  {_B} .ceria-progres span {{ background: {T.MALAM_PROGRES_KOSONG}; }}
  {_B} .ceria-progres .ceria-sudah {{ background: {T.MALAM_AKSEN}; }}
  {_B} .ceria-progres .ceria-kini {{ background: {T.AKSEN_MURID_AMBER}; }}
  {_B} .hr-soal .kerja-teks-st, {_B} .hr-soal .kerja-tanya-st {{ color: {T.MALAM_TEKS}; }}
  {_B} .hr-soal svg {{ box-sizing: border-box; padding: {T.SP_2}; background: {T.MALAM_ALAS_DIAGRAM}; border-radius: {T.RADIUS_SEDANG}; }}
  {_PILIH} {{ color: {T.MALAM_TEKS}; background: {T.MALAM_KARTU}; border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_PILIH} input {{ color-scheme: light; accent-color: {T.MALAM_AKSEN}; }}
  {_PILIH} .hr-huruf {{ color: {T.MALAM_TEKS}; background: {T.MALAM_LENCANA}; }}
  {_PILIH}:has(input:checked) {{ {_TERPILIH} }}
  {_PILIH}:has(input:checked) .hr-huruf {{ {_BULAT_TERPILIH} }}
  {_PILIH}:focus-within {{ outline-color: {T.MALAM_FOKUS}; }}
  {_PILIH}.benar {{ background: {T.MALAM_BAIK_LATAR}; border-color: {T.MALAM_BAIK_BORDER}; }}
  {_PILIH}.benar .hr-tanda {{ color: {T.MALAM_BAIK_TEKS}; }}
  {_PILIH}.salah {{ background: {T.MALAM_SALAH_LATAR}; border-color: {T.MALAM_SALAH_BORDER}; }}
  {_PILIH}.salah .hr-tanda {{ color: {T.MALAM_SALAH_TEKS}; }}
  {_B} .hr-cara {{ background: {T.MALAM_KARTU}; }}
  {_B} .hr-isi .hr-cara-judul {{ color: {T.MALAM_REDUP}; }}

  /* Beranda tingkat: baris kelas, chip, sesi berjalan, Ulangi soal salah */
  {_BARIS} {{ color: {T.MALAM_TEKS}; background: {T.MALAM_KARTU}; border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_BARIS}:hover {{ border-color: {T.MALAM_AKSEN}; }}
  {_BARIS} .hr-no {{ color: {T.MALAM_TEKS}; background: {T.MALAM_LENCANA}; }}
  {_BARIS}:has(input:checked), {_B} div.hr-baris.saran {{ {_TERPILIH} }}
  {_BARIS}:has(input:checked) .hr-no, {_B} div.hr-baris.saran .hr-no {{ {_BULAT_TERPILIH} }}
  {_BARIS}:has(input:focus-visible) {{ outline-color: {T.MALAM_FOKUS}; }}
  {_B} div.hr-baris.hr-plus:hover {{ border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_B} .hr-ket {{ color: {T.MALAM_REDUP}; }}
  {_B} .hr-persen {{ color: {T.MALAM_TEKS}; }}
  {_B} .hr-bar, {_B} .hr-maju {{ background: {T.MALAM_PROGRES_KOSONG}; }}
  {_B} .hr-bar i, {_B} .hr-maju i {{ background: {T.MALAM_AKSEN}; }}
  {_B} .hr-chip {{ color: {T.MALAM_TEKS}; background: {T.MALAM_LENCANA}; }}
  {_B} .hr-chip.saran {{ color: {T.TEKS_JUDUL}; background: {T.AKSEN_MURID_AMBER}; }}
  {_B} .hr-chip.perhatian {{ color: {T.MALAM_HANGAT_TEKS}; background: {T.MALAM_HANGAT_LATAR}; }}
  {_B} .hr-chip.teal {{ color: {T.MALAM_AKSEN}; background: {T.MALAM_AKSEN_LATAR}; }}
  {_B} .hr-berjalan {{ border-color: {T.MALAM_AKSEN}; }}
  {_B} .hr-plus-info, {_B} .hr-ulangi-plus {{ color: {T.MALAM_TEKS}; background: {T.MALAM_KARTU}; }}
  {_B} .hr-plus-info a {{ color: {T.MALAM_AKSEN}; }}
  {_B} .hr-ulangi .hr-no {{ color: {T.MALAM_AKSEN}; background: {T.MALAM_AKSEN_LATAR}; }}

  /* Ringkasan dan layar gagal */
  {_B} .hr-skor {{ background: {T.MALAM_KARTU}; border-color: {T.MALAM_BORDER}; }}
  {_B} .hr-skor b {{ color: {T.MALAM_TEKS}; }}
  {_B} .hr-skor small {{ color: {T.MALAM_REDUP}; }}
  {_B} .hr-skor .ceria-bintang i {{ border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_B} .hr-skor .ceria-bintang i.ceria-isi {{ background: {T.AKSEN_MURID_AMBER}; border-color: {T.AKSEN_MURID_AMBER}; }}
  {_B} .hr-ulangi-info {{ color: {T.MALAM_TEKS}; background: {T.MALAM_AKSEN_LATAR}; }}
  {_B} .hr-ikon-gagal {{ color: {T.MALAM_SALAH_TEKS}; background: {T.MALAM_SALAH_LATAR}; }}
}}
"""

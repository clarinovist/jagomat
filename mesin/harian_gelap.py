"""CSS mode gelap layar soal Latihan Harian: palet Laut Malam (`T.MALAM_*`), mengikuti preferensi perangkat.

Hanya dimuat `harian_pages.halaman_soal` (layar yang sama dipakai Ulangi soal salah); halaman harian lain tidak
memuatnya. Seluruh aturan berada di dalam satu `@media screen and (prefers-color-scheme: dark)`, jadi mode terang
dan cetak tidak berubah. Tiap selektor diawali `body.st` supaya menang atas aturan terang yang ditimpanya.

Markup tidak berubah: benar/salah tetap bertanda teks ("Jawaban benar", "Jawabanmu"), bukan warna saja. Tiga
keadaan pilihan dibedakan lebih dari satu isyarat: biasa (bingkai abu-biru), terpilih (bingkai teal lebih tebal,
isi teal tua, lingkaran huruf terisi, radio tercentang), fokus keyboard (cincin amber di luar bingkai).
Diagram SVG bertinta gelap diberi alas terang lokal; warna diagram tidak dibalik.
"""
from __future__ import annotations

import design_tokens as T

_B = "body.st"
_TOPBAR = f"{_B} .murid-topbar-st"
_PILIH = f"{_B} .hr-pilih"

GAYA_SOAL_GELAP = f"""
@media screen and (prefers-color-scheme: dark) {{
  :root {{ color-scheme: dark; }}
  {_B} {{ background: {T.MALAM_LATAR}; color: {T.MALAM_TEKS}; }}
  {_TOPBAR} {{ border-bottom-color: {T.MALAM_BORDER}; }}
  {_TOPBAR} .murid-brand-st, {_TOPBAR} > a {{ color: {T.MALAM_AKSEN}; }}
  {_TOPBAR} > a:hover {{ background: {T.MALAM_KARTU}; }}
  {_TOPBAR} a:focus-visible, {_B} .hr-isi :focus-visible {{ outline-color: {T.MALAM_FOKUS}; }}
  {_B} .hr-redup {{ color: {T.MALAM_REDUP}; }}
  {_B} .ceria-progres span {{ background: {T.MALAM_PROGRES_KOSONG}; }}
  {_B} .ceria-progres .ceria-sudah {{ background: {T.MALAM_AKSEN}; }}
  {_B} .ceria-progres .ceria-kini {{ background: {T.AKSEN_MURID_AMBER}; }}
  {_B} .hr-kartu {{ background: {T.MALAM_KARTU}; border-color: {T.MALAM_BORDER}; }}
  {_B} .hr-soal .kerja-teks-st, {_B} .hr-soal .kerja-tanya-st {{ color: {T.MALAM_TEKS}; }}
  {_B} .hr-soal svg {{ box-sizing: border-box; padding: {T.SP_2}; background: {T.MALAM_ALAS_DIAGRAM}; border-radius: {T.RADIUS_SEDANG}; }}
  {_PILIH} {{ color: {T.MALAM_TEKS}; background: {T.MALAM_KARTU}; border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_PILIH} input {{ color-scheme: light; accent-color: {T.MALAM_AKSEN}; }}
  {_PILIH} .hr-huruf {{ color: {T.MALAM_TEKS}; background: {T.MALAM_LENCANA}; }}
  {_PILIH}:has(input:checked) {{ background: {T.MALAM_AKSEN_LATAR}; border-color: {T.MALAM_AKSEN}; box-shadow: inset 0 0 0 1px {T.MALAM_AKSEN}; }}
  {_PILIH}:has(input:checked) .hr-huruf {{ color: {T.MALAM_LATAR}; background: {T.MALAM_AKSEN}; }}
  {_PILIH}:focus-within {{ outline-color: {T.MALAM_FOKUS}; }}
  {_PILIH}.benar {{ background: {T.MALAM_BAIK_LATAR}; border-color: {T.MALAM_BAIK_BORDER}; }}
  {_PILIH}.benar .hr-tanda {{ color: {T.MALAM_BAIK_TEKS}; }}
  {_PILIH}.salah {{ background: {T.MALAM_SALAH_LATAR}; border-color: {T.MALAM_SALAH_BORDER}; }}
  {_PILIH}.salah .hr-tanda {{ color: {T.MALAM_SALAH_TEKS}; }}
  {_B} .ceria-banner.ceria-betul {{ background: {T.MALAM_BAIK_LATAR}; border-color: {T.MALAM_BAIK_BORDER}; color: {T.MALAM_BAIK_TEKS}; }}
  {_B} .ceria-banner.ceria-hampir {{ background: {T.MALAM_HANGAT_LATAR}; border-color: {T.MALAM_HANGAT_BORDER}; color: {T.MALAM_HANGAT_TEKS}; }}
  {_B} .hr-cara {{ background: {T.MALAM_KARTU}; }}
  {_B} .hr-isi .hr-cara-judul {{ color: {T.MALAM_REDUP}; }}
}}
"""

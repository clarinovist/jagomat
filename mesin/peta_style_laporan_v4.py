"""CSS bagian versi 4 laporan Peta (DRAF): "Aspek berpikir" dan "Jenis kesalahan" di halaman 2.

Warna, jarak, dan huruf datang dari `design_tokens` (`T.*`) dan token `LAPORAN_V3_*`; tidak ada hex atau rgba di sini.
Digabung di `orang_tua_pages` setelah `GAYA_PETA_V3`. Kelas `ortu-peta-v3-*` yang dipakai (kartu, sr-only, meter, sorot)
didefinisikan di `peta_style_laporan_v3`. Cetak: baris dan kartu tidak terpotong (`break-inside: avoid`).
"""
from __future__ import annotations

import design_tokens as T

GAYA_PETA_V4 = f"""
.ortu-peta-v4-berpikir-st > :only-child {{ grid-column: 1 / -1; }}
.ortu-peta-v4-tangga-st, .ortu-peta-v4-salah-st {{ list-style: none; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.ortu-peta-v4-tingkat-st {{ display: grid; grid-template-columns: 34px minmax(0, 1fr); gap: 4px {T.SP_3}; align-items: center;
  padding: 10px 12px; border-radius: 14px; background: {T.ANAK_LATAR_KARTU_HALUS}; border: 1px solid {T.ANAK_BORDER}; }}
.ortu-peta-v4-lv-st {{ grid-row: 1 / 3; position: relative; width: 34px; height: 34px; border-radius: 10px; display: grid;
  place-items: center; font: 800 .85rem {T.FONT_HEADLINE}; background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.ortu-peta-v4-atas-st {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; min-width: 0; }}
.ortu-peta-v4-nama-st {{ flex: 1 1 7rem; font: 800 .95rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-peta-v4-meter-st {{ flex: 0 1 96px; width: 96px; height: 10px; }}
.ortu-peta-v4-angka-st {{ font: 800 .95rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums;
  white-space: nowrap; }}
.ortu-peta-v4-belum-st {{ font-size: .8rem; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-deskripsi-st {{ grid-column: 2; font-size: .8rem; line-height: 1.4; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-positif-st {{ font-size: .92rem; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-tumpuk-st {{ display: block; width: 100%; height: 22px; margin: 4px 0 {T.SP_3}; border-radius: 999px;
  overflow: hidden; }}
.ortu-peta-v4-salah-item-st {{ display: grid; grid-template-columns: 14px minmax(0, 1fr) auto; gap: 4px {T.SP_2};
  align-items: start; font-size: .86rem; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-titik-st {{ width: 14px; height: 14px; margin-top: 3px; border-radius: 999px; }}
.ortu-peta-v4-teks-st b {{ display: block; font: 800 .92rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-peta-v4-ket-st {{ display: block; line-height: 1.4; }}
.ortu-peta-v4-soal-st {{ display: block; margin-top: 2px; font-weight: 700; color: {T.TEKS_JUDUL}; }}
.ortu-peta-v4-jml-st {{ font: 800 .95rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums; }}
.ortu-peta-v4-nol-st .ortu-peta-v4-teks-st b, .ortu-peta-v4-nol-st .ortu-peta-v4-jml-st {{ color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-warna-konsep-st {{ background: {T.LAPORAN_V3_JENIS_KONSEP}; fill: {T.LAPORAN_V3_JENIS_KONSEP}; }}
.ortu-peta-v4-warna-cepat-st {{ background: {T.LAPORAN_V3_BATANG_CEPAT}; fill: {T.LAPORAN_V3_BATANG_CEPAT}; }}
.ortu-peta-v4-warna-langkah-st {{ background: {T.LAPORAN_V3_JENIS_LANGKAH}; fill: {T.LAPORAN_V3_JENIS_LANGKAH}; }}
.ortu-peta-v4-warna-teliti-st {{ background: {T.LAPORAN_V3_JENIS_TELITI}; fill: {T.LAPORAN_V3_JENIS_TELITI}; }}
@media print {{
  .ortu-peta-v4-tingkat-st, .ortu-peta-v4-salah-item-st, .ortu-peta-v4-positif-st {{ break-inside: avoid; page-break-inside: avoid; }}
}}
"""

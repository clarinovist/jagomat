"""CSS tambahan R6 untuk ubin gambar kecil lampiran tugas dan halaman ringkasan materi pertemuan terlewat.

Semua warna dan ukuran memakai token `design_tokens` (tanpa hex baru). Dipisahkan dari `les_anak_style` agar
tidak menyentuh modul bersama yang dibekukan di fase ini.
"""
from __future__ import annotations

import design_tokens as T

GAYA = f"""
.la-absen a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 800; }}
.la-thumb {{ display: flex; flex-wrap: nowrap; gap: {T.SP_2}; overflow-x: auto; padding: 0 0 2px;
  margin: 0; list-style: none; }}
.la-thumb .la-thumb-ubin {{ margin: 0; flex: none; width: 72px; display: flex; flex-direction: column;
  align-items: center; gap: 3px; font: 700 0.66rem/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN};
  text-align: center; background: transparent; border: 0; padding: 0; }}
.la-thumb-ubin figure {{ margin: 0; display: flex; flex-direction: column; align-items: center; gap: 3px; }}
.la-thumb-gb {{ width: 72px; height: 60px; border-radius: {T.RADIUS_SEDANG};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; background: {T.ANAK_LATAR_KARTU_HALUS};
  overflow: hidden; display: grid; place-items: center; }}
.la-thumb-gb img {{ width: 72px; height: 60px; object-fit: contain; display: block; }}
.la-thumb-gb.kertas {{ background: {T.LATAR_KARTU}; }}
.la-materi-kartu {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_5}; display: flex; flex-direction: column;
  gap: {T.SP_2}; }}
.la-materi-alis {{ font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .06em;
  text-transform: uppercase; color: {T.AKSEN_TEAL_TUA}; }}
.la-materi-topik {{ font: 800 1.25rem/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; margin: 0; }}
.la-materi-poin {{ margin: 0; padding-left: {T.SP_5}; display: flex; flex-direction: column; gap: {T.SP_1};
  color: {T.TEKS_JUDUL}; }}
"""

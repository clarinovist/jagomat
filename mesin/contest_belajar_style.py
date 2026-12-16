"""CSS tambahan layar Belajar jenis soal (anak); dimuat bersama GAYA_LOMBA dan GAYA_AWAL, hanya warna dan ukuran dari token."""
from __future__ import annotations

import design_tokens as T

GAYA_BELAJAR = f"""
.belajar {{ gap: {T.SP_3}; }}
.belajar .judul {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_BAGIAN_STITCH}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.belajar-daftar {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.belajar-baris {{
  display: flex; align-items: center; justify-content: space-between; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH};
  padding: {T.SP_3} {T.SP_4}; color: {T.TEKS_JUDUL}; text-decoration: none; font-weight: 700;
  background: {T.LATAR_KARTU}; border: 1.5px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU};
}}
.belajar-baris:hover {{ border-color: {T.ANAK_AKSEN}; }}
.belajar-nama {{ min-width: 0; }}
.belajar-panah {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_ANGKA_DEWASA}; font-weight: 800; color: {T.ANAK_TEKS_REDUP}; }}
.belajar-sudah {{
  flex: none; padding: {T.SP_1} {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 800; color: {T.ANAK_BAIK_TEKS};
  background: {T.ANAK_BAIK_LATAR}; border-radius: {T.RADIUS_PIL};
}}
.belajar-langkah {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: {T.SP_3} 0 0; padding-left: 1.5rem; }}
.belajar-jawaban {{ margin-top: {T.SP_3}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.belajar-jawaban strong {{ font-family: {T.FONT_HEADLINE}; font-weight: 800; }}
.belajar-hasil {{
  padding: {T.SP_3} {T.SP_4}; font-family: {T.FONT_HEADLINE}; font-weight: 800; font-size: {T.UKURAN_BAGIAN_DEWASA};
  border-radius: {T.RADIUS_KARTU};
}}
.belajar-hasil.benar {{ color: {T.ANAK_BAIK_TEKS}; background: {T.ANAK_BAIK_LATAR}; }}
.belajar-hasil.salah {{ color: {T.ANAK_PERHATIAN_TEKS}; background: {T.ANAK_PERHATIAN_LATAR}; }}
.belajar-selesai {{ align-items: flex-start; }}
"""

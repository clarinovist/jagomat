"""CSS beranda anak yang mengikuti mockup Ruang Anak (30 Nov 2026): pita sapaan bermaskot, kartu berikon, kartu Peta
amber, tombol Kabari berbentuk pil, dan tautan Ayah/Bunda sebagai tombol garis. Hanya token desain, tanpa JS.

Dimuat SETELAH GAYA_CERIA dan gaya Stitch supaya menimpa hero teal dan kartu polos lama."""
from __future__ import annotations

import design_tokens as T

GAYA_BERANDA_MOCKUP = f"""
/* Sapaan: pita teal muda dengan maskot di kiri. */
.murid-sapa-st {{ display: grid; grid-template-columns: 64px 1fr; gap: {T.SP_3}; align-items: center;
  padding: {T.SP_2} {T.SP_4}; background: {T.ANAK_AKSEN_LATAR}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.murid-sapa-maskot-st {{ width: 64px; height: auto; display: block; }}
.murid-sapa-st .ceria-hero {{ display: block; padding: 0; background: none; box-shadow: none; border-radius: 0; color: {T.TEKS_JUDUL}; }}
.murid-sapa-st .ceria-simbol, .murid-sapa-st .ceria-konfeti, .murid-sapa-st .ceria-alis-hero {{ display: none; }}
.murid-sapa-st .ceria-hero :is(h1, h2, h3) {{ margin: 0; color: {T.TEKS_JUDUL}; font: 800 1.35rem/1.2 {T.FONT_HEADLINE}; }}
.murid-sapa-st .ceria-hero > p {{ margin: 2px 0 0; color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_LABEL}; line-height: 1.4; }}
.murid-sapa-st .ceria-hint-hero {{ margin-top: 2px; color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_META}; }}

/* Kartu beranda: krem hangat, sudut besar. */
.murid-latihan-lain-st > .st-kartu {{ border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; box-shadow: none; }}
.st-kartu.murid-buka-st {{ display: grid; grid-template-columns: 44px 1fr; gap: {T.SP_3}; align-items: start; }}
.murid-latihan-lain-st {{ margin-block-end: {T.SP_4}; }}
.murid-latihan-lain-st + .murid-keadaan-st {{ margin-top: {T.SP_4}; }}
.murid-buka-st > div {{ display: grid; gap: {T.SP_2}; min-width: 0; }}
.murid-buka-st p {{ margin: 0; }}
.murid-ik-st {{ display: grid; place-items: center; width: 44px; height: 44px; border-radius: {T.RADIUS_KARTU};
  background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.murid-ik-api-st {{ background: {T.LATAR_UBIN_KORAL}; color: {T.AKSEN_KORAL_TUA}; }}
.murid-ik-bintang-st {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.murid-buka-peta-st {{ background: {T.ANAK_PERHATIAN_LATAR}; border-color: {T.ANAK_PERHATIAN_BORDER}; }}
.murid-buka-peta-st .murid-ik-st {{ background: {T.LATAR_KARTU}; color: {T.ANAK_PERHATIAN_TEKS}; }}

/* Kabari Ayah/Bunda: pil bergaris teal dengan ikon lonceng. */
a.murid-kabari-st {{ display: inline-flex; align-items: center; gap: {T.SP_2}; justify-self: start; min-height: {T.TARGET_SENTUH};
  padding: 0 {T.SP_4}; border: 2px solid {T.AKSEN_TEAL_TUA}; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_KARTU};
  color: {T.AKSEN_TEAL_TUA}; font: 700 {T.UKURAN_TEKS_LABEL}/1.2 {T.FONT_HEADLINE}; text-decoration: none; }}
a.murid-kabari-st:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
a.murid-kabari-st:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}

/* Kartu berikon ajakan ke orang tua: bingkai putus-putus, judul h2 tanpa margin bawaan. */
.murid-latihan-lain-st > .st-kartu.murid-putus-st {{ border-style: dashed; border-color: {T.ANAK_BORDER_PIL}; }}
.murid-buka-st h2 {{ margin: 0; }}

/* Kartu utama latihan di beranda bersapaan (ada pita .murid-sapa-st): kartu putih bingkai krem, tanpa latar grid,
   judul sedang, dan maskot besar dilepas (satu maskot per layar). Beranda les tanpa pita tidak terkena aturan ini. */
.murid-beranda-st:has(.murid-sapa-st) .st-kartu-baris[data-utama] {{
  background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR};
  box-shadow: none;
}}
.murid-beranda-st:has(.murid-sapa-st) a.st-kartu-baris[data-utama]:hover {{ border-color: {T.AKSEN_TEAL_TUA}; }}
.murid-beranda-st:has(.murid-sapa-st) .st-kartu-baris[data-utama] > .st-kartu-teks {{
  min-height: 0; padding: {T.SP_4} {T.SP_5}; background-image: none;
}}
.murid-beranda-st:has(.murid-sapa-st) .st-kartu-baris[data-utama] .murid-judul-sampul-st {{ font: 800 1.5rem/1.25 {T.FONT_HEADLINE}; }}
.murid-beranda-st:has(.murid-sapa-st) .st-kartu-baris[data-utama] .murid-ilustrasi-st {{ display: none; }}

/* Kartu cek awal (mockup Ruang Anak K2): bingkai teal, label + chip jumlah soal, tombol koral selebar kartu. */
.murid-cek-st {{ display: grid; gap: {T.SP_2}; margin-block-end: {T.SP_4}; padding: {T.SP_4}; background: {T.LATAR_KARTU};
  border: 2px solid {T.AKSEN_MURID_UTAMA}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.murid-cek-st.lanjut {{ border-color: {T.AKSEN_MURID_KORAL}; }}
.murid-cek-atas-st {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_2}; }}
.murid-cek-atas-st h2 {{ margin: 0; font: 800 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .06em;
  text-transform: uppercase; color: {T.AKSEN_TEAL_TUA}; }}
.murid-cek-st.lanjut .murid-cek-atas-st h2 {{ color: {T.AKSEN_KORAL_TUA}; }}
.murid-cek-chip-st {{ padding: 2px {T.SP_2}; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_AKSEN_LATAR};
  color: {T.AKSEN_TEAL_TUA}; font-size: {T.UKURAN_TEKS_META}; font-weight: 800; }}
.murid-cek-teks-st {{ margin: 0; font: 800 {T.UKURAN_BAGIAN_DEWASA}/1.35 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.murid-cek-st form {{ margin: 0; }}
.murid-cek-st .st-tombol-coral {{ width: 100%; }}

/* Kartu tugas menunggu pemeriksaan guru (mockup K7): kartu putih ringkas, label jadi chip amber, judul sedang. */
.murid-menunggu-st {{ background: {T.LATAR_KARTU}; border: 1.5px dashed {T.ANAK_PERHATIAN_BORDER}; padding: {T.SP_4}; }}
.murid-menunggu-st > h2 {{ display: inline-flex; padding: 2px {T.SP_3}; border-radius: {T.RADIUS_PIL};
  background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; font-size: {T.UKURAN_TEKS_META}; font-weight: 800; }}
.murid-menunggu-st h3 {{ font-size: {T.UKURAN_BAGIAN_DEWASA}; margin: {T.SP_3} 0 {T.SP_1}; }}
"""

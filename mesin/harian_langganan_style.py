"""CSS halaman langganan Latihan Harian (`GAYA_LANGGANAN_HARIAN`): kartu paket, kartu tagihan berpola kertas, langkah mini.

Namespace `lg-`. Dipakai bersama `playful_style.GAYA_CERIA` lewat `pesanan_murid_pages.halaman_murid(css_tambahan=...)`.
Semua nilai dari `design_tokens` (tanpa warna literal). Tulisan tangan memakai `FONT_HEADLINE` miring (tanpa berkas font baru).
Status langkah tidak hanya warna: langkah sekarang bertanda `aria-current` dan teks tersembunyi.
"""
from __future__ import annotations

import design_tokens as T
import ortu_ikon

_UKURAN_KISI = "16px"
_UKURAN_KET = ".95rem"  # naik dari .875rem (UKURAN_TEKS_LABEL); tidak ada token global yang pas
_MIRING_TULISAN = "-1.5deg"
_TEBAL_BAR_LANGKAH = "5px"  # bar penanda langkah: tipis, tanpa teks di dalam segmen
_UKURAN_IKON_SUKSES = "64px"  # lingkaran centang layar Terdaftar
_UKURAN_AVATAR = "48px"  # avatar inisial guru

GAYA_LANGGANAN_HARIAN = f"""
.lg-isi {{ display: flex; flex-direction: column; gap: {T.SP_4}; }}
.lg-isi > h1 {{ margin: 0; font: 800 {T.UKURAN_JUDUL_STITCH}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lg-isi > section {{ margin: 0; }}
.lg-isi :focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 3px; }}
.lg-kartu {{ display: flex; flex-direction: column; gap: {T.SP_3}; padding: {T.SP_4}; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.BORDER_VARIAN}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.lg-kartu > * {{ margin: 0; }}
.lg-kartu h2 {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lg-kartu p {{ line-height: 1.5; }}
.lg-kecil {{ font-size: {T.UKURAN_BADAN_LAYAR}; color: {T.TEKS_VARIAN}; }}
.lg-pilih-judul {{ display: flex; flex-direction: column; gap: {T.SP_3}; }}
.lg-pilih-judul > * {{ margin: 0; }}
.lg-pilih-judul h2 {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lg-paket {{ position: relative; display: flex; flex-direction: column; gap: {T.SP_3}; padding: {T.SP_4}; background: {T.LATAR_KARTU};
  border: 2px solid {T.ANAK_BORDER_PIL}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.lg-paket > * {{ margin: 0; }}
/* Mockup Halaman Orang Tua O5: kartu bingkai teal + catatan pemulihan di kotak teal muda. */
.lg-paket:has(.lg-pulih) {{ border-color: {T.AKSEN_TEAL_TUA}; }}
.lg-pulih {{ padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_AKSEN_LATAR}; color: {T.TEKS_JUDUL};
  font-size: {T.UKURAN_TEKS_LABEL}; line-height: 1.5; }}
.lg-paket-hemat {{ margin-top: {T.SP_2}; background: {T.ANAK_AKSEN_LATAR}; border-color: {T.ANAK_AKSEN}; }}
.lg-paket .ceria-stiker {{ margin-bottom: -{T.SP_1}; }}
.lg-paket-kepala {{ display: flex; justify-content: space-between; align-items: flex-start; gap: {T.SP_3}; }}
.lg-paket-nama {{ display: flex; flex-direction: column; gap: {T.SP_1}; min-width: 0; }}
.lg-paket-nama > * {{ margin: 0; }}
.lg-paket-nama h3 {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lg-ket {{ font-size: {_UKURAN_KET}; color: {T.TEKS_VARIAN}; }}
.lg-info-kelompok {{ font-size: {T.UKURAN_BADAN_LAYAR}; font-weight: 700; color: {T.TEKS_JUDUL}; }}
.lg-pilih-kartu {{ cursor: pointer; padding-right: calc({T.SP_4} + 2.25rem); }}
.lg-pilih-kartu input[type=radio] {{ position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; }}
.lg-pilih-kartu .lg-centang {{ position: absolute; top: {T.SP_4}; right: {T.SP_4}; width: 1.75rem; height: 1.75rem;
  border: 2px solid {T.ANAK_BORDER_PIL}; border-radius: 50%; background: {T.LATAR_KARTU}; }}
.lg-pilih-kartu input[type=radio]:checked ~ .lg-centang {{ background: {T.ANAK_AKSEN}; border-color: {T.ANAK_AKSEN}; }}
.lg-pilih-kartu input[type=radio]:checked ~ .lg-centang::after {{ content: ""; position: absolute; left: 0.55rem; top: 0.25rem;
  width: 0.45rem; height: 0.85rem; border: solid {T.TEKS_PUTIH}; border-width: 0 3px 3px 0; transform: rotate(45deg); }}
.lg-pilih-kartu:has(input[type=radio]:checked) {{ border-color: {T.ANAK_AKSEN}; background: {T.ANAK_AKSEN_LATAR}; }}
.lg-pilih-kartu input[type=radio]:focus-visible ~ .lg-centang {{ outline: 3px solid {T.ANAK_AKSEN}; outline-offset: 2px; }}
.lg-lain {{ border: {T.TEBAL_GARIS} solid {T.BORDER_VARIAN}; border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_3} {T.SP_4}; }}
.lg-lain summary {{ cursor: pointer; font-weight: 700; color: {T.TEKS_VARIAN}; }}
.lg-lain-isi {{ display: flex; flex-direction: column; gap: {T.SP_3}; margin-top: {T.SP_3}; }}
.lg-hemat {{ font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; color: {T.TEKS_TERSIMPAN}; }}
.lg-harga {{ margin: 0; white-space: nowrap; font: 800 {T.UKURAN_ANGKA_DEWASA}/1.2 {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums;
  color: {T.TEKS_JUDUL}; }}
.lg-paket form, .lg-kartu form {{ display: flex; flex-direction: column; gap: {T.SP_3}; margin: 0; }}
.lg-isi button.ceria-tombol {{ width: 100%; border: 0; cursor: pointer; font-size: {T.UKURAN_BADAN_LAYAR}; font-weight: 800; line-height: 1.3;
  padding: {T.SP_3} {T.SP_4}; background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; border-radius: {T.RADIUS_PIL}; box-shadow: 0 4px 0 {T.AKSEN_KORAL_TEPI}; }}
.lg-isi button.ceria-tombol:hover {{ background: {T.AKSEN_KORAL_HOVER}; }}
/* maintenance 2 Des 2026: di pilih kelompok, info kelompok/jam (.lg-info-kelompok) lebih penting dari tombol.
   Tombol kelompok jadi sekunder: outline, tidak selebar kartu; hover mengisi koral agar tetap terlihat. */
.lg-isi button.ceria-tombol.lg-tombol-kelompok {{ width: auto; align-self: flex-start; min-height: {T.TARGET_SENTUH};
  padding: {T.SP_2} {T.SP_4}; font-size: {T.UKURAN_TEKS_LABEL}; background: transparent; color: {T.AKSEN_KORAL_TUA};
  border: 2px solid {T.AKSEN_KORAL_TUA}; box-shadow: none; }}
.lg-isi button.ceria-tombol.lg-tombol-kelompok:hover {{ background: {T.AKSEN_KORAL_HOVER}; border-color: {T.AKSEN_KORAL_HOVER};
  color: {T.TEKS_PUTIH}; }}
/* Mockup Halaman Orang Tua O6: tombol antrean kelompok = garis teal, bukan CTA koral. */
.lg-isi button.ceria-tombol.lg-tombol-tunggu {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA};
  border: 2px solid {T.AKSEN_TEAL_TUA}; box-shadow: none; }}
.lg-isi button.ceria-tombol.lg-tombol-tunggu:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.lg-langkah {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: {T.SP_1}; margin: 0; padding: 0; list-style: none; }}
.lg-langkah li {{ min-width: 0; height: {_TEBAL_BAR_LANGKAH}; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_JALUR_BAR}; }}
.lg-langkah li.lg-langkah-aktif {{ background: {T.ANAK_AKSEN}; }}
.lg-langkah-ket {{ margin: {T.SP_1} 0 0; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .04em;
  text-transform: uppercase; color: {T.TEKS_VARIAN}; }}
.lg-isi a.lg-tombol-garis {{ display: flex; align-items: center; justify-content: center; box-sizing: border-box; width: 100%;
  min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_4}; border: 2px solid {T.AKSEN_TEAL_TUA}; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; font: 700 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE};
  text-align: center; text-decoration: none; }}
.lg-isi a.lg-tombol-garis:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.lg-sukses {{ display: flex; flex-direction: column; align-items: center; gap: {T.SP_2}; text-align: center; }}
.lg-sukses > * {{ margin: 0; }}
.lg-sukses-ikon {{ display: flex; align-items: center; justify-content: center; width: {_UKURAN_IKON_SUKSES}; height: {_UKURAN_IKON_SUKSES};
  border-radius: 50%; background: {T.LATAR_TERSIMPAN}; }}
.lg-sukses-ikon svg {{ width: 32px; height: 32px; fill: none; stroke: {T.TEKS_TERSIMPAN}; stroke-width: 3;
  stroke-linecap: round; stroke-linejoin: round; }}
.lg-guru {{ display: flex; align-items: center; gap: {T.SP_3}; }}
.lg-guru > div {{ display: flex; flex-direction: column; gap: {T.SP_1}; min-width: 0; }}
.lg-guru small {{ font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.lg-avatar {{ display: flex; align-items: center; justify-content: center; flex-shrink: 0; width: {_UKURAN_AVATAR};
  height: {_UKURAN_AVATAR}; border-radius: 50%; background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA};
  font: 800 {T.UKURAN_BAGIAN_STITCH}/1 {T.FONT_HEADLINE}; }}
.lg-sesi {{ display: flex; flex-direction: column; gap: {T.SP_1}; padding: {T.SP_4}; border-radius: {T.RADIUS_KARTU_BESAR};
  background: {T.TEKS_JUDUL}; color: {T.TEKS_DI_NAVY}; }}
.lg-sesi > * {{ margin: 0; }}
.lg-sesi-label {{ font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .08em; text-transform: uppercase;
  color: {T.AKSEN_MURID_AMBER}; }}
.lg-sesi b {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_PUTIH}; }}
.lg-aksi {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.lg-aksi > * {{ margin: 0; }}
.lg-kertas {{ background-color: {T.LATAR_KARTU};
  background-image: linear-gradient({T.GARIS_KISI} 1px, transparent 1px), linear-gradient(90deg, {T.GARIS_KISI} 1px, transparent 1px);
  background-size: {_UKURAN_KISI} {_UKURAN_KISI}; }}
.lg-nominal {{ font: 800 {T.UKURAN_ANGKA_FUNNEL}/1.1 {T.FONT_HEADLINE}; letter-spacing: -.01em; font-variant-numeric: tabular-nums;
  color: {T.TEKS_JUDUL}; }}
.lg-tulis {{ font-family: {T.FONT_HEADLINE}; font-style: italic; font-weight: 700; color: {T.AKSEN_KORAL_TUA};
  transform: rotate({_MIRING_TULISAN}); transform-origin: left center; }}
.lg-pemisah {{ width: 100%; border: 0; border-top: 1px dashed {T.BORDER_VARIAN}; }}
.lg-rincian {{ display: flex; flex-direction: column; gap: {T.SP_1}; }}
.lg-rincian > p {{ margin: 0; }}
.lg-berkas {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; font-weight: 600; }}
.lg-berkas input {{ max-width: 100%; font: inherit; font-weight: 400; }}
.lg-berkas input::file-selector-button {{ margin-right: {T.SP_3}; padding: {T.SP_2} {T.SP_3}; border: 0; border-radius: {T.RADIUS_SEDANG};
  background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font: inherit; font-weight: 700; cursor: pointer; }}
.lg-kembali {{ margin: 0; text-align: center; }}
.lg-kembali a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.lg-ringkas-judul {{ margin: 0; font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lg-isi .ceria-hero > .ceria-maskot-baris {{ margin: 0; }}
.lg-isi .ceria-hero p {{ line-height: 1.5; }}
.lg-kel {{ position: relative; display: flex; flex-direction: column; gap: {T.SP_1}; min-width: 0; overflow-wrap: anywhere;
  padding: {T.SP_3} calc({T.SP_4} + 2.25rem) {T.SP_3} {T.SP_4}; background: {T.LATAR_KARTU};
  border: 2px solid {T.ANAK_BORDER_PIL}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.lg-kel:has(input:disabled) {{ opacity: .55; cursor: default; }}
.lg-kel > * {{ margin: 0; }}
.lg-kel-rinci {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.lg-kel-daftar {{ display: flex; flex-direction: column; gap: {T.SP_3}; }}
.lg-tags {{ display: flex; flex-wrap: wrap; gap: {T.SP_1}; }}
.lg-tag {{ padding: {T.SP_1} {T.SP_2}; border-radius: {T.RADIUS_PIL}; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; }}
.lg-tag-cocok {{ background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN}; }}
.lg-tag-sisa {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.lg-tag-penuh {{ background: {T.LATAR_JALUR_BAR}; color: {T.TEKS_VARIAN}; }}
.lg-label {{ margin: 0; font: 700 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lg-saran {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.lg-isi .lg-saran button {{ display: flex; flex-direction: column; align-items: flex-start; gap: {T.SP_1}; min-width: 0; min-height: {T.TARGET_SENTUH};
  padding: {T.SP_2} {T.SP_3}; font: inherit; font-weight: 700; text-align: left; overflow-wrap: anywhere; cursor: pointer;
  background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; border: 2px solid {T.BORDER_VARIAN}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.lg-isi .lg-saran button small {{ font-weight: 400; color: {T.TEKS_VARIAN}; }}
.lg-isi .lg-saran button[aria-pressed=true] {{ border-color: {T.ANAK_AKSEN}; background: {T.ANAK_AKSEN_LATAR}; }}
.lg-chips {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.lg-isi .lg-chips .lg-chip {{ display: inline-flex; flex-direction: column; align-items: center; justify-content: center; min-width: {T.TARGET_SENTUH};
  min-height: {T.TARGET_SENTUH}; padding: {T.SP_1} {T.SP_3}; font: 700 {T.UKURAN_TEKS_LABEL}/1.2 {T.FONT_HEADLINE}; cursor: pointer;
  background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; border: 2px solid {T.BORDER_VARIAN}; border-radius: {T.RADIUS_PIL}; }}
.lg-isi .lg-chips .lg-chip[hidden] {{ display: none; }}
.lg-isi .lg-chips .lg-chip[aria-pressed=true] {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.lg-isi .lg-chips .lg-chip:disabled {{ opacity: .4; cursor: not-allowed; }}
.lg-isi .lg-chips .lg-chip[aria-pressed=true] .lg-chip-sisa {{ color: {T.TEKS_PUTIH}; }}
.lg-chip-sisa {{ font-size: {T.UKURAN_TEKS_META}; font-weight: 400; color: {T.ANAK_PERHATIAN_TEKS}; }}
.lg-slot-ket {{ margin: 0; font-size: {T.UKURAN_BADAN_LAYAR}; color: {T.TEKS_VARIAN}; }}
.lg-fokus {{ margin: 0; padding: {T.SP_3} {T.SP_4}; border-radius: {T.RADIUS_KARTU_BESAR}; background: {T.ANAK_AKSEN_LATAR};
  color: {T.AKSEN_TEAL_TUA}; overflow-wrap: anywhere; }}
.lg-admin {{ display: flex; flex-direction: column; gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4}; border-radius: {T.RADIUS_KARTU_BESAR};
  background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; overflow-wrap: anywhere; }}
.lg-admin > * {{ margin: 0; }}
.lg-admin a, .lg-tautan {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.lg-dorong {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.lg-dorong > * {{ margin: 0; }}
.lg-meta {{ font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; text-align: center; }}
""" + ortu_ikon.GAYA_UBIN

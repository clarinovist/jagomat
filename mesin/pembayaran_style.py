"""CSS halaman Pembayaran bersama (`GAYA_PEMBAYARAN`, namespace `by-`): satu susunan untuk Peta, Paket Belajar, Latihan Harian.

Dimuat bersama `playful_style.GAYA_CERIA` dan `harian_langganan_style.GAYA_LANGGANAN_HARIAN` (tombol `ceria-tombol`,
`lg-berkas`, `lg-nominal`). Semua nilai dari `design_tokens` (tanpa warna literal). Halaman uang = tenang: tanpa maskot.
Status tidak pernah hanya warna: lencana teks, `aria-current`, dan teks tersembunyi di daftar tahap.
"""
from __future__ import annotations

import design_tokens as T

GAYA_PEMBAYARAN = f"""
.by-untuk {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; flex-wrap: wrap; margin: 0;
  font-size: {T.UKURAN_BADAN_LAYAR}; color: {T.TEKS_VARIAN}; }}
.by-untuk b {{ color: {T.TEKS_JUDUL}; }}
.by-kode {{ padding: 2px {T.SP_2}; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA};
  font: 700 {T.UKURAN_TEKS_META}/1.4 {T.FONT_HEADLINE}; letter-spacing: .04em; }}
.by-produk {{ display: flex; flex-direction: column; gap: 2px; }}
.by-produk > * {{ margin: 0; }}
.by-produk h2 {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.by-rinci {{ display: grid; grid-template-columns: auto 1fr; gap: {T.SP_1} {T.SP_3}; margin: 0; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.by-rinci dt {{ color: {T.TEKS_VARIAN}; }}
.by-rinci dd {{ margin: 0; font-weight: 600; color: {T.TEKS_JUDUL}; }}
.by-tagihan {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.by-tagihan li {{ display: flex; justify-content: space-between; gap: {T.SP_3}; }}
.by-tagihan .by-angka {{ font-variant-numeric: tabular-nums; white-space: nowrap; }}
.by-tagihan .by-kurang {{ color: {T.TEKS_TERSIMPAN}; }}
.by-tagihan .by-total {{ padding-top: {T.SP_2}; border-top: 1px dashed {T.BORDER_VARIAN}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.by-info {{ margin: 0; padding: {T.SP_3}; border: 1px solid; border-radius: {T.RADIUS_SEDANG}; font-size: {T.UKURAN_BADAN_LAYAR};
  line-height: 1.5; }}
.by-info-hijau {{ background: {T.LATAR_TERSIMPAN}; border-color: {T.BORDER_TERSIMPAN}; color: {T.TEKS_TERSIMPAN}; }}
.by-info-kuning {{ background: {T.LATAR_CATATAN}; border-color: {T.BORDER_CATATAN}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.by-info-teal {{ background: {T.ANAK_AKSEN_LATAR}; border-color: {T.AKSEN_TEAL_TUA}; color: {T.AKSEN_TEAL_TUA}; }}
.by-info-koral {{ background: {T.LATAR_GALAT}; border-color: {T.BORDER_GALAT}; color: {T.TEKS_GALAT}; }}
.by-label {{ margin: 0; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .06em; text-transform: uppercase;
  color: {T.TEKS_VARIAN}; }}
.by-kode-unik {{ padding: 0 {T.SP_1}; border-radius: {T.RADIUS_KECIL}; background: {T.ANAK_PERHATIAN_LATAR}; color: {T.TEKS_JUDUL}; }}
.lg-kertas.by-kertas {{ background-image: none; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.by-kertas .lg-berkas {{ align-items: center; gap: {T.SP_1}; padding: {T.SP_4}; border: 2px dashed {T.BORDER_KONTROL};
  border-radius: {T.RADIUS_KARTU_BESAR}; background: {T.ANAK_LATAR_KARTU_HALUS}; text-align: center; font-weight: 700;
  color: {T.TEKS_JUDUL}; }}
.by-kertas .lg-berkas:focus-within {{ border-color: {T.AKSEN_TEAL_TUA}; background: {T.ANAK_AKSEN_LATAR}; }}
.by-kertas .lg-berkas input {{ width: 100%; margin-top: {T.SP_2}; font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.by-ik-unggah {{ color: {T.AKSEN_TEAL_TUA}; }}
.by-lalu {{ display: flex; flex-direction: column; gap: 2px; margin: 0; padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU_BESAR};
  background: {T.ANAK_LATAR_KARTU_HALUS}; border: 1.5px dashed {T.AKSEN_TEAL_TUA}; color: {T.AKSEN_TEAL_TUA}; }}
.by-lalu > * {{ margin: 0; }}
.by-lalu span {{ color: {T.TEKS_JUDUL}; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.by-tahap {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.by-tahap li {{ display: grid; grid-template-columns: 1.75rem 1fr; gap: {T.SP_2}; align-items: start; color: {T.TEKS_JUDUL}; }}
.by-tahap li small {{ display: block; color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_META}; }}
.by-tahap .by-bulat {{ display: grid; place-items: center; width: 1.75rem; height: 1.75rem; border-radius: 50%;
  background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font: 800 {T.UKURAN_TEKS_META}/1 {T.FONT_HEADLINE}; }}
.by-tahap li[aria-current="step"] .by-bulat {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.by-tahap li.by-belum {{ color: {T.TEKS_VARIAN}; }}
.by-tahap li.by-belum .by-bulat {{ background: {T.LATAR_JALUR_BAR}; color: {T.TEKS_VARIAN}; }}
.by-sukses {{ display: flex; flex-direction: column; gap: {T.SP_2}; align-items: center; text-align: center; }}
.by-sukses > * {{ margin: 0; }}
.by-sukses h2 {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lg-isi a.by-tombol {{ display: block; box-sizing: border-box; width: 100%; text-align: center; text-decoration: none;
  font-size: {T.UKURAN_BADAN_LAYAR}; font-weight: 800; line-height: 1.3; padding: {T.SP_3} {T.SP_4};
  background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; border-radius: {T.RADIUS_PIL}; box-shadow: 0 4px 0 {T.AKSEN_KORAL_TEPI}; }}
.lg-isi a.by-tombol:hover {{ background: {T.AKSEN_KORAL_HOVER}; color: {T.TEKS_PUTIH}; }}
.by-tautan {{ margin: 0; text-align: center; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.by-tautan a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
"""

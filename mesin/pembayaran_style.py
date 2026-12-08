"""CSS halaman Pembayaran bersama (`GAYA_PEMBAYARAN`, namespace `by-`): satu susunan untuk Peta, Paket Belajar, Latihan Harian.

Dimuat bersama `playful_style.GAYA_CERIA` dan `harian_langganan_style.GAYA_LANGGANAN_HARIAN` (tombol `ceria-tombol`,
`lg-nominal`). Semua nilai dari `design_tokens` (tanpa warna literal). Halaman uang = tenang: tanpa maskot.
Status tidak pernah hanya warna: lencana teks, `aria-current`, dan teks tersembunyi di daftar tahap.
"""
from __future__ import annotations

import design_tokens as T

GAYA_PEMBAYARAN = f"""
.murid-topbar-st.by-topbar {{ background: {T.LATAR_KARTU}; border-bottom: 1px solid {T.ANAK_BORDER};
  padding: {T.SP_3} {T.SP_4}; margin: -{T.SP_5} -{T.ANAK_GUTTER} {T.SP_4}; min-height: {T.TARGET_SENTUH}; }}
@media (max-width: {T.ANAK_BATAS_HP}) {{
  .murid-topbar-st.by-topbar {{ margin: -{T.SP_4} -{T.SP_4} {T.SP_3}; }}
}}
/* Laptop: halaman bayar dan Ringkasan tetap satu kolom seukuran HP (mockup HP). Diikat ke penanda isi Pembayaran
   (`pembayaran_pages.KELAS_PENANDA`) dan alur paket (`.lg-halaman-hp`, kelas_pages.bungkus_alur), bukan ke bilah atas, karena
   bilah .by-topbar juga dipakai halaman alur paket. */
.murid-wadah-st:has(.by-halaman-bayar), .murid-wadah-st:has(.lg-halaman-hp) {{ max-width: calc({T.BATAS_HP} + 2 * {T.ANAK_GUTTER}); }}
.murid-topbar-st.by-topbar .murid-brand-st {{ font: 800 1rem/1.4 {T.FONT_HEADLINE}; letter-spacing: normal; gap: 6px;
  min-height: auto; }}
.murid-topbar-st.by-topbar .murid-brand-st img {{ width: auto; height: auto; max-width: 24px; max-height: 24px; }}
.by-topbar-kanan {{ margin-left: auto; font-size: .78rem; color: {T.TEKS_VARIAN}; text-align: right; line-height: 1.25; }}
.by-topbar-kanan b {{ display: block; font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-size: .84rem; }}
.by-topbar-kanan span {{ display: block; }}
.by-untuk {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; flex-wrap: wrap; margin: 0;
  font-size: .84rem; color: {T.TEKS_VARIAN}; }}
.by-untuk b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.by-kode {{ padding: 2px 6px; border-radius: 6px; background: {T.ANAK_NETRAL_LATAR}; color: {T.TEKS_JUDUL};
  font: 700 .78rem/1.4 {T.FONT_MONO}; white-space: nowrap; }}
.lg-kartu.by-kartu {{ border: 1px solid {T.ANAK_BORDER}; border-radius: 18px; padding: 14px 16px; gap: {T.SP_2}; }}
.by-produk-k {{ display: flex; gap: {T.SP_3}; align-items: flex-start; }}
.by-ikon {{ width: 42px; height: 42px; border-radius: {T.RADIUS_KARTU}; display: grid; place-items: center; flex: none; }}
.by-ikon-peta {{ background: {T.TEKS_JUDUL}; color: {T.AKSEN_MURID_AMBER}; }}
.by-ikon-kelas {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.by-ikon-lh {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.by-produk-teks {{ min-width: 0; }}
.by-produk-k h2 {{ margin: 0; font: 800 1rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.by-produk-k small {{ display: block; font-size: .8rem; color: {T.TEKS_VARIAN}; line-height: 1.4; }}
.by-rinci {{ display: grid; grid-template-columns: auto 1fr; gap: 6px {T.SP_3}; margin: 0; font-size: .84rem; }}
.by-rinci-pisah {{ border-top: 1px solid {T.ANAK_BORDER}; padding-top: 10px; }}
.by-rinci dt {{ color: {T.TEKS_SUBTLE}; }}
.by-rinci dd {{ margin: 0; font-weight: 600; color: {T.TEKS_JUDUL}; text-align: right; }}
.by-rek dd {{ font-weight: 700; font-variant-numeric: tabular-nums; }}
.by-rinci dt, .by-rinci dd {{ font-family: {T.FONT_BODY}; }}
.by-kertas .lg-kecil {{ font-size: {T.UKURAN_TEKS_META}; line-height: 1.5; color: {T.TEKS_SUBTLE}; }}
.by-tagihan {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; font-size: .88rem; }}
.by-tagihan li {{ display: flex; justify-content: space-between; gap: {T.SP_3}; }}
.by-tagihan .by-angka {{ font-variant-numeric: tabular-nums; white-space: nowrap; }}
.by-tagihan .by-kurang {{ color: {T.TEKS_TERSIMPAN}; font-weight: 700; }}
.by-tagihan .by-total {{ padding-top: 10px; border-top: 1px dashed {T.ANAK_BORDER};
  font: 800 1.1rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.by-info {{ display: flex; gap: {T.SP_2}; align-items: flex-start; margin: 0; padding: {T.SP_2} {T.SP_3};
  border-radius: {T.RADIUS_KARTU}; font-size: .82rem; font-weight: 600; line-height: 1.45; }}
.by-info svg {{ flex: none; margin-top: 2px; }}
.by-info b {{ font-family: {T.FONT_HEADLINE}; font-weight: 700; }}
.by-info-hijau {{ background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN}; }}
.by-info-kuning {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.by-info-teal {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.by-info-koral {{ background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; }}
.by-label {{ margin: 0; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .06em; text-transform: uppercase;
  color: {T.TEKS_SUBTLE}; }}
.by-kode-unik {{ padding: 0 {T.SP_1}; border-radius: 6px; background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.lg-isi .lg-nominal {{ font-size: 1.7rem; line-height: 1.2; margin: 0; }}
.lg-kertas.by-kertas {{ background-image: none; border-radius: 18px; border: 1px solid {T.ANAK_BORDER}; padding: 14px 16px; }}
.by-form-unggah {{ display: flex; flex-direction: column; gap: {T.SP_3}; margin: 0; }}
.by-unggah {{ position: relative; display: flex; flex-direction: column; align-items: center; gap: 4px;
  padding: 14px; border: 2px dashed {T.BORDER_KONTROL}; border-radius: 16px; background: {T.LATAR_KARTU};
  text-align: center; font-size: .8rem; color: {T.TEKS_VARIAN}; cursor: pointer; }}
.by-unggah:focus-within {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px;
  border-color: {T.AKSEN_TEAL_TUA}; background: {T.ANAK_AKSEN_LATAR}; }}
.by-unggah b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-size: .9rem; }}
.lg-isi .by-unggah > span:not(.by-unggah-nama) {{ font-weight: 400; font-size: inherit; color: {T.TEKS_VARIAN}; }}
.by-unggah-nama {{ font-weight: 700; color: {T.AKSEN_TEAL_TUA}; word-break: break-word; }}
.by-input-berkas {{ position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden;
  clip-path: inset(50%); white-space: nowrap; border: 0; }}
.by-ik-unggah {{ color: {T.TEKS_JUDUL}; }}
.by-lalu {{ display: flex; gap: 10px; align-items: center; margin: 0; padding: 10px 12px; border-radius: 14px;
  background: {T.ANAK_LATAR_KARTU_HALUS}; border: 1.5px dashed {T.AKSEN_TEAL_TUA}; font-size: .82rem; color: {T.TEKS_VARIAN}; }}
.by-lalu svg {{ flex: none; color: {T.AKSEN_TEAL_TUA}; }}
.by-lalu b {{ display: block; font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-size: .86rem; }}
.by-lalu-tautan {{ display: block; margin-top: 4px; }}
.by-lalu a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.lg-isi button.ceria-tombol.by-tombol-aksi, .lg-isi a.by-tombol {{
  display: flex; align-items: center; justify-content: center; width: 100%; min-height: 48px; border-radius: {T.RADIUS_KARTU};
  font: 700 .95rem/1.3 {T.FONT_HEADLINE}; padding: 0 14px; text-align: center; text-decoration: none; box-sizing: border-box;
  background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; border: 0; box-shadow: {T.BAYANGAN_SIMPAN}; }}
.lg-isi button.ceria-tombol.by-tombol-aksi:hover, .lg-isi a.by-tombol:hover {{
  background: {T.AKSEN_KORAL_HOVER}; color: {T.TEKS_PUTIH}; }}
.lg-isi a.by-tombol-garis {{ display: flex; align-items: center; justify-content: center; width: 100%; min-height: 48px;
  border-radius: {T.RADIUS_KARTU}; font: 700 .95rem/1.3 {T.FONT_HEADLINE}; padding: 0 14px; text-align: center;
  text-decoration: none; box-sizing: border-box; background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA};
  border: 1.5px solid {T.AKSEN_TEAL_TUA}; }}
.lg-isi a.by-tombol-garis:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.by-kepala-k {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; }}
.by-kepala-k h2 {{ margin: 0; font: 800 1rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.by-chip {{ display: inline-flex; align-items: center; font: 700 .72rem/1.3 {T.FONT_HEADLINE}; padding: 3px 9px;
  border-radius: {T.RADIUS_PIL}; white-space: nowrap; }}
.by-chip-biru {{ background: {T.BAYAR_CHIP_BIRU_LATAR}; color: {T.BAYAR_CHIP_BIRU_TEKS}; }}
.by-chip-koral {{ background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; }}
.by-chip-hijau {{ background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN}; }}
.by-chip-kuning {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.by-tahap {{ display: flex; flex-direction: column; gap: 10px; margin: 0; padding: 0; list-style: none; font-size: .84rem; }}
.by-tahap li {{ display: grid; grid-template-columns: 26px 1fr; gap: 10px; align-items: start; color: {T.TEKS_JUDUL}; }}
.by-tahap li small {{ display: block; color: {T.TEKS_SUBTLE}; font-size: .76rem; }}
.by-tahap .by-bulat {{ display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%;
  background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN}; font: 800 .74rem/1 {T.FONT_HEADLINE}; }}
.by-tahap li[aria-current="step"] .by-bulat {{ background: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; }}
.by-tahap li.by-belum {{ color: {T.TEKS_SUBTLE}; }}
.by-tahap li.by-belum .by-bulat {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.TEKS_SUBTLE}; }}
.by-sukses {{ display: flex; flex-direction: column; gap: 6px; align-items: center; text-align: center; padding: 4px 0; }}
.by-sukses > * {{ margin: 0; }}
.by-sukses-ikon {{ width: 60px; height: 60px; border-radius: 50%; background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN};
  display: grid; place-items: center; }}
.by-sukses h2 {{ font: 800 1.15rem/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.by-tautan {{ margin: 0; text-align: center; font-size: .78rem; color: {T.TEKS_SUBTLE}; }}
.by-tautan a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
"""

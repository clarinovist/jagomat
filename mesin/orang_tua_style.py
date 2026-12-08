"""CSS halaman orang tua di akun murid dan tautan sekundernya di beranda murid. Nilai hanya dari token desain."""
from __future__ import annotations

import design_tokens as T
import ortu_ikon

RUTE = "/murid/orang-tua"
TEKS_TAUTAN_BERANDA = "Untuk Ayah/Bunda"
TAUTAN_BERANDA = (
    f'<p class="ortu-tautan-baris-st"><a class="ortu-tautan-st" href="{RUTE}">{TEKS_TAUTAN_BERANDA}</a></p>'
)
TEKS_TAUTAN_BERANDA_LES = "Laporan untuk Ayah/Bunda"
TAUTAN_BERANDA_LES = (
    f'<p class="ortu-tautan-baris-st"><a class="ortu-tautan-st" href="{RUTE}">{TEKS_TAUTAN_BERANDA_LES}</a></p>'
)

GAYA_TAUTAN_BERANDA = f"""
.ortu-tautan-baris-st {{ margin: {T.SP_4} 0 0; }}
.ortu-tautan-st {{ display: flex; align-items: center; justify-content: center; min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3};
  border: 2px solid {T.AKSEN_TEAL_TUA}; border-radius: {T.RADIUS_SEDANG}; background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA};
  font: 700 {T.UKURAN_TEKS_LABEL}/1.4 {T.FONT_HEADLINE}; text-decoration: none; }}
.ortu-tautan-st:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.ortu-tautan-st:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
"""

GAYA_ORTU = f"""
.ortu-kepala-st {{ display: grid; gap: {T.SP_2}; }}
.ortu-kepala-st h1 {{ margin: 0; font: 800 {T.UKURAN_BAGIAN_STITCH}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-kepala-st p {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.ortu-kartu-st {{ display: grid; gap: {T.SP_3}; padding: {T.SP_4}; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.BORDER_VARIAN}; border-radius: {T.RADIUS_KARTU}; }}
.ortu-kartu-st > :is(h2, h3, p, form) {{ margin: 0; }}
.ortu-kartu-st h2 {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-kartu-st h3 {{ font: 700 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-kartu-st form {{ display: grid; gap: {T.SP_3}; }}
.ortu-kabar-st, .ortu-galat-st {{ margin: 0; padding: {T.SP_3} {T.SP_4}; border-radius: {T.RADIUS_KARTU};
  font-size: {T.UKURAN_TEKS_BANTUAN}; }}
.ortu-kabar-st {{ background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN}; border: {T.TEBAL_GARIS} solid {T.BORDER_TERSIMPAN}; }}
.ortu-kabar-st a {{ color: inherit; font-weight: 700; }}
.ortu-galat-st {{ background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; border: {T.TEBAL_GARIS} solid {T.BORDER_GALAT}; }}
.ortu-tombol-st {{ min-height: {T.TINGGI_CTA}; padding: 0 {T.SP_4}; border: 0; border-radius: {T.RADIUS_SEDANG};
  background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font: 700 {T.UKURAN_BADAN_LAYAR}/1.2 {T.FONT_HEADLINE}; cursor: pointer; }}
a.ortu-tombol-st {{ display: inline-flex; align-items: center; justify-content: center; text-decoration: none; }}
.ortu-tombol-st:hover {{ background: {T.AKSEN_TEAL_HOVER}; }}
.ortu-tombol-koral-st {{ background: {T.AKSEN_KORAL_TUA}; }}
.ortu-tombol-koral-st:hover {{ background: {T.AKSEN_KORAL_HOVER}; }}
.ortu-tombol-garis-st {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; border: 2px solid {T.AKSEN_TEAL_TUA}; }}
.ortu-tombol-garis-st:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
#ortu-pin-masuk > :is(h2, p) {{ text-align: center; }}
.ortu-tombol-st:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.ortu-konfirmasi-st {{ display: flex; align-items: flex-start; gap: {T.SP_3}; font-size: {T.UKURAN_TEKS_BANTUAN};
  line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.ortu-konfirmasi-st input {{ width: 1.5rem; height: 1.5rem; flex: none; accent-color: {T.AKSEN_TEAL_TUA}; }}

/* Halaman isi (F3): hero ringkasan, banner perpanjang, kartu sabar, lipatan PIN. Komponen `ceria-` ada di GAYA_CERIA. */
.ortu-judul-hero-st {{ margin: 0; font: 800 {T.UKURAN_JUDUL_STITCH}/1.2 {T.FONT_HEADLINE}; }}
.ortu-tiga-st {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.ortu-tiga-st li {{ display: flex; flex-direction: column; gap: {T.SP_1}; padding: {T.SP_3} {T.SP_1}; text-align: center; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_BENING_PUTIH}; color: {T.TEKS_DI_TEAL}; font-size: {T.UKURAN_TEKS_META}; line-height: 1.25; }}
.ortu-tiga-st b {{ font: 800 {T.UKURAN_BAGIAN_DEWASA}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_PUTIH}; }}
.ortu-banner-st {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; margin: 0; padding: {T.SP_3} {T.SP_4};
  background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; border: {T.TEBAL_GARIS} solid {T.BORDER_GALAT}; border-radius: {T.RADIUS_KARTU};
  font-size: {T.UKURAN_TEKS_BANTUAN}; }}
/* Mockup Halaman Orang Tua O9: kartu Peta lunas yang laporannya belum terbit = bingkai amber + kotak amber berikon. */
.ortu-kartu-st.ortu-pesanan-tunggu-st {{ display: grid; grid-template-columns: 1fr auto; align-items: center; gap: {T.SP_3};
  border: 2px solid {T.AKSEN_MURID_AMBER}; }}
.ortu-pesanan-tunggu-st > :not(h2):not(:nth-child(2)) {{ grid-column: 1 / -1; }}
.ortu-pesanan-tunggu-st > h2 {{ margin: 0; }}
.ortu-tunggu-laporan-st {{ display: flex; gap: {T.SP_3}; align-items: center; margin: 0; padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU};
  background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; font-weight: 700; line-height: 1.45;
  font-size: {T.UKURAN_TEKS_LABEL}; }}
.ortu-tunggu-laporan-st .ortu-ubin-ik {{ background: {T.LATAR_KARTU}; }}
.ortu-banner-st a {{ color: inherit; font-weight: 700; text-decoration: underline; }}
/* Banner berikon (mockup O2/O7): tiap baris kartu sendiri dengan ubin ikon putih; wadah <p> jadi tumpukan polos. */
.ortu-banner-st:has(.ortu-banner-baris) {{ flex-direction: column; align-items: stretch; padding: 0; background: none; border: 0; }}
.ortu-banner-baris {{ display: flex; gap: {T.SP_3}; align-items: flex-start; padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_GALAT}; color: {T.TEKS_JUDUL}; line-height: 1.45; }}
.ortu-banner-baris.amber {{ background: {T.ANAK_PERHATIAN_LATAR}; }}.ortu-hasil-st .funnel-pil-hasil-st {{ background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; border-radius: {T.RADIUS_KECIL};
  transform: rotate(-2deg); box-shadow: {T.BAYANGAN_TIMBUL_GELAP}; }}
.ortu-hasil-st .funnel-benar-st {{ text-align: left; }}
.ortu-kosong-st {{ justify-items: start; text-align: left; }}
.ortu-kosong-st .ceria-maskot {{ width: 64px; }}
.ortu-pin-maskot-st {{ display: block; margin: 0 auto {T.SP_2}; }}
.ortu-pesanan-st .ceria-lencana {{ justify-self: start; }}
a.ortu-tombol-pinggir-st {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; border: 2px solid {T.AKSEN_TEAL_TUA}; }}
a.ortu-tombol-pinggir-st:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.ortu-pin-st {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.BORDER_VARIAN}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.ortu-pin-st summary {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH};
  padding: {T.SP_3} {T.SP_4}; cursor: pointer; font: 800 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-pin-st summary:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.ortu-pin-isi-st {{ display: grid; gap: {T.SP_3}; padding: 0 {T.SP_4} {T.SP_4}; }}
.ortu-pin-isi-st > :is(p, form) {{ margin: 0; }}
.ortu-pin-isi-st form {{ display: grid; gap: {T.SP_3}; }}
/* Peta Kemampuan lengkap (D1-3): daftar materi dengan <meter> native; warna hanya token. */
.ortu-peta-pengantar-st, .ortu-peta-tanggal-st {{ font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.ortu-peta-skor-st {{ font-size: {T.UKURAN_BADAN_LAYAR}; color: {T.TEKS_JUDUL}; }}
.ortu-peta-skor-st b {{ font: 800 {T.UKURAN_JUDUL_STITCH}/1.2 {T.FONT_HEADLINE}; }}
.ortu-peta-bagian-st {{ display: grid; gap: {T.SP_2}; }}
.ortu-peta-bagian-st > :is(h3, p, ul, ol) {{ margin: 0; }}
.ortu-peta-materi-st {{ display: grid; gap: {T.SP_3}; padding: 0; list-style: none; }}
.ortu-peta-materi-st li {{ display: grid; gap: {T.SP_1}; }}
.ortu-peta-nama-st {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: {T.SP_1} {T.SP_3};
  font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.4; color: {T.TEKS_JUDUL}; }}
.ortu-peta-meter-st {{ display: block; width: 100%; height: {T.SP_4}; background: {T.LAPORAN_GRID_BAR}; border-radius: {T.RADIUS_PIL}; overflow: hidden; }}
.ortu-peta-meter-st::-webkit-meter-bar {{ background: {T.LAPORAN_GRID_BAR}; border: 0; border-radius: {T.RADIUS_PIL}; height: {T.SP_4}; }}
.ortu-peta-meter-st::-webkit-meter-optimum-value {{ background: {T.AKSEN_MURID_UTAMA}; border-radius: {T.RADIUS_PIL}; }}
.ortu-peta-meter-st::-moz-meter-bar {{ background: {T.AKSEN_MURID_UTAMA}; border-radius: {T.RADIUS_PIL}; }}
.ortu-peta-daftar-st {{ padding-left: {T.SP_5}; font-size: {T.UKURAN_BADAN_LAYAR}; line-height: 1.5; color: {T.TEKS_UTAMA}; }}
.ortu-peta-catatan-st p {{ font-size: {T.UKURAN_BADAN_LAYAR}; line-height: 1.6; color: {T.TEKS_UTAMA}; overflow-wrap: anywhere; }}
.ortu-kaki-st {{ margin: 0; text-align: center; font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
/* Kartu Peta (F1, Usulan A + A2): kartu gelap sebelum bayar, pilihan kelas setelah lunas. Warna hanya token. */
.ortu-pesanan-st .ceria-lencana {{ align-self: flex-start; }}
.ortu-harga-st {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.4; color: {T.TEKS_DI_NAVY}; }}
.ortu-harga-st b {{ font: 800 {T.UKURAN_JUDUL_STITCH}/1.1 {T.FONT_HEADLINE}; color: {T.TEKS_PUTIH}; }}
.ortu-tidak-kembali-st {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5;
  color: {T.TEKS_DI_NAVY_REDUP}; }}
/* Tombol pesan Peta sebagai form POST: tampak sama dengan tautan .ceria-tombol (lebar penuh, huruf sama). */
.ortu-pesan-form-st {{ display: flex; flex-direction: column; margin: 0; }}
.ortu-pesan-form-st .ceria-tombol {{ width: 100%; border: 0; font-size: inherit; line-height: inherit; cursor: pointer; }}
.ortu-kelas-st {{ display: grid; gap: {T.SP_2}; }}
.ortu-kelas-st > p {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.ortu-opsi-kelas-st {{ display: grid; gap: {T.SP_1}; padding: {T.SP_3} {T.SP_4}; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.BORDER_VARIAN}; border-radius: {T.RADIUS_KARTU}; color: {T.TEKS_JUDUL}; }}
.ortu-opsi-kelas-st b {{ font: 800 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; }}
.ortu-opsi-kelas-st span {{ font-size: {T.UKURAN_TEKS_BANTUAN}; color: {T.TEKS_VARIAN}; }}
.ortu-opsi-kelas-st .ortu-harga-kelas-st {{ color: {T.TEKS_JUDUL}; font-size: {T.UKURAN_BADAN_LAYAR}; }}
.ortu-harga-kelas-st s {{ color: {T.TEKS_VARIAN}; font-weight: 400; }}
.ortu-harga-kelas-st b {{ font: 800 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
/* Jalur akun (8 Des): tiap opsi kelas menaut ke ringkasannya; seluruh kartu bisa diketuk, panah di kanan tengah. */
.ortu-opsi-tautan-st {{ position: relative; padding-right: {T.SP_6}; text-decoration: none; cursor: pointer; }}
.ortu-opsi-tautan-st:hover {{ border-color: {T.AKSEN_TEAL_TUA}; }}
.ortu-opsi-tautan-st:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN};
  outline-offset: -{T.TEBAL_FOKUS}; }}
.ortu-opsi-tautan-st .ortu-opsi-panah-st {{ position: absolute; right: {T.SP_4}; top: 50%; transform: translateY(-50%);
  font-size: {T.UKURAN_JUDUL_STITCH}; line-height: 1; color: {T.AKSEN_TEAL_TUA}; }}
.ortu-jalur-st {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none;
  font-size: {T.UKURAN_TEKS_BANTUAN}; }}
.ortu-jalur-st li {{ display: inline-flex; align-items: center; gap: {T.SP_1}; }}
.ortu-jalur-st li span {{ display: inline-grid; place-items: center; width: 1.5rem; height: 1.5rem; border-radius: {T.RADIUS_BULAT};
  border: {T.TEBAL_GARIS} solid currentColor; font-weight: 800; }}
.ortu-jalur-st .ortu-jalur-selesai span {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.ortu-kelas-kecil-st {{ border-left: 4px solid {T.AKSEN_TEAL_TUA}; }}
.ortu-kelas-kecil-st h2 {{ margin: 0; }}
.ortu-kelas-kecil-st .ortu-tautan-st {{ padding: 0; color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.ortu-alis-teal-st {{ margin: 0; color: {T.AKSEN_TEAL_TUA}; font-size: {T.UKURAN_TEKS_BANTUAN}; font-weight: 800; letter-spacing: .04em; }}
.ortu-guru-st .ceria-lencana {{ align-self: flex-start; }}
.ortu-perubahan-st, .ortu-cek-ulang-st {{ display: grid; gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4};
  border-radius: {T.RADIUS_SEDANG}; background: {T.LATAR_SEKUNDER_LEMBUT}; }}
.ortu-perubahan-st > *, .ortu-cek-ulang-st > * {{ margin: 0; }}
.ortu-perubahan-st ul {{ padding-left: {T.SP_5}; }}
.ortu-catatan-guru-st {{ font-style: italic; overflow-wrap: anywhere; }}
.ortu-riwayat-bayar-st {{ display: grid; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.ortu-riwayat-bayar-st li {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_3};
  padding-bottom: {T.SP_2}; border-bottom: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; }}
.ortu-fokus-st {{ margin: 0; font-size: {T.UKURAN_BADAN_LAYAR}; color: {T.TEKS_JUDUL}; }}
/* Kartu tagihan paket belajar (mockup 30 Nov 2026): empat keadaan, satu kartu per paket. */
.ortu-tagihan-st {{ display: grid; gap: {T.SP_3}; }}
.ortu-tagihan-kartu-st {{ display: grid; gap: {T.SP_2}; padding: {T.SP_4}; background: {T.ANAK_AKSEN_LATAR};
  border: 2px solid {T.AKSEN_MURID_UTAMA}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.ortu-tagihan-kartu-st > * {{ margin: 0; }}
.ortu-tagihan-kepala-st {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
  gap: {T.SP_2}; }}
.ortu-tagihan-kepala-st h2 {{ font: 800 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-tagihan-rinci-st {{ font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.ortu-tagihan-nominal-st {{ font: 800 {T.UKURAN_JUDUL_STITCH}/1.2 {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; }}
.ortu-tagihan-isi-st {{ font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_UTAMA}; }}
.ortu-tagihan-admin-st {{ font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_VARIAN};
  text-align: center; }}
.ortu-tagihan-admin-st a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
a.ortu-lebar-st {{ width: 100%; box-sizing: border-box; }}
.ortu-langgan-kecil-st p {{ font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.ortu-langgan-kecil-st .ceria-sorot {{ color: {T.AKSEN_AMBER_TUA}; font-weight: 800; }}
.ortu-langgan-kecil-st .ortu-langgan-aksi-st {{ display: inline-block; min-height: {T.TARGET_SENTUH};
  padding: {T.SP_2} 0; color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}

/* Lebar kolom halaman orang tua = lebar main (T.LEBAR_KONTEN), termasuk pemberitahuan bersarang jalur tautan.
   Berskop ke `.murid-kanvas-st`; funnel_style_alur (halaman publik) tetap 30rem. Dimuat sebelum GAYA_PETA_V3 supaya
   laporan Peta yang terbit tetap melebar (spesifisitas sama, urutan yang menang). */
.murid-kanvas-st .funnel-alur-st {{ max-width: none; }}""" + ortu_ikon.GAYA_UBIN

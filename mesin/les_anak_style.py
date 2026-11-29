"""CSS layar les anak (Ruang Anak les, irisan 1a): kartu beranda dan halaman Kirim/Terkirim tugas.

Semua nilai dari `design_tokens` (tanpa hex). `GAYA_KARTU` disisipkan sebagai `<style>` di dalam kartu beranda seperti
`harian_style.GAYA_KARTU` (CSP `style-src 'unsafe-inline'`), jadi beranda tidak berubah saat gerbang mati. Status
hadir/tidak hadir dan benar/belum tepat selalu disertai teks, bukan warna saja.
"""
from __future__ import annotations

import design_tokens as T

_UKURAN_TITIK = "2.25rem"

GAYA_KARTU = f"""
.la-sr {{ position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden;
  clip: rect(0 0 0 0); white-space: nowrap; border: 0; }}
.la-kartu {{ display: flex; flex-direction: column; gap: {T.SP_3}; }}
.la-kartu p {{ margin: 0; }}
.la-alis {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; font-weight: 800; color: {T.ANAK_AKSEN}; }}
.la-tenggat {{ font-weight: 700; color: {T.ANAK_PERHATIAN_TEKS}; background: {T.ANAK_PERHATIAN_LATAR};
  padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; }}
.la-judul {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_BAGIAN_STITCH}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.la-redup {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ANAK_TEKS_REDUP}; }}
.la-item {{ display: flex; flex-direction: column; gap: {T.SP_2}; padding-block: {T.SP_3};
  border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.la-item:first-child {{ border-top: 0; padding-top: 0; }}
.la-terkirim {{ font-weight: 800; color: {T.ANAK_BAIK_TEKS}; background: {T.ANAK_BAIK_LATAR};
  padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; }}
.la-tombol {{ display: inline-flex; align-items: center; justify-content: center; align-self: flex-start;
  min-height: {T.TINGGI_CTA}; padding: 0 {T.SP_5}; font: inherit; font-weight: 700; text-decoration: none;
  background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; border: 0; border-radius: {T.RADIUS_PIL};
  box-shadow: 0 4px 0 {T.AKSEN_KORAL_TEPI}; cursor: pointer; }}
.la-tombol:hover {{ background: {T.AKSEN_KORAL_HOVER}; }}
.la-tombol.mati {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; box-shadow: none; cursor: not-allowed; }}
.la-tombol.sekunder {{ background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; border: 2px solid {T.BORDER_KONTROL};
  box-shadow: none; }}
.la-titik-baris {{ display: grid; grid-template-columns: repeat(8, 1fr); gap: {T.SP_1}; margin: 0; padding: 0;
  list-style: none; }}
.la-titik {{ display: flex; flex-direction: column; align-items: center; gap: {T.SP_1}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.la-titik b {{ display: inline-flex; align-items: center; justify-content: center; width: {_UKURAN_TITIK};
  height: {_UKURAN_TITIK}; border-radius: 50%; font-weight: 800; background: {T.ANAK_NETRAL_LATAR};
  color: {T.ANAK_NETRAL_TEKS}; }}
.la-titik.hadir b {{ background: {T.ANAK_AKSEN}; color: {T.TEKS_PUTIH}; }}
.la-titik.tidak b {{ background: {T.ANAK_STATUS_PERLU_CEK}; color: {T.TEKS_PUTIH}; }}
.la-titik.izin b {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.la-ringkas {{ display: flex; flex-wrap: wrap; gap: {T.SP_4}; font-weight: 700; }}
.la-ajak {{ padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_INFO_LATAR}; color: {T.ANAK_INFO_TEKS}; }}
.la-lencana {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.la-lencana-baris {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-lencana-chip {{ font-weight: 800; color: {T.ANAK_PERHATIAN_TEKS}; background: {T.ANAK_PERHATIAN_LATAR};
  padding: {T.SP_1} {T.SP_3}; border-radius: {T.RADIUS_PIL}; }}
"""

GAYA_HALAMAN = GAYA_KARTU + f"""
.la-isi {{ display: flex; flex-direction: column; gap: {T.SP_4}; padding-bottom: {T.SP_6}; }}
.la-isi h1, .la-isi h2, .la-isi p {{ margin: 0; }}
.la-isi h1 {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_JUDUL_STITCH}; font-weight: 800; line-height: 1.2; }}
.la-isi h2 {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_BAGIAN_STITCH}; font-weight: 800; }}
.la-isi :focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.la-panel {{ display: flex; flex-direction: column; gap: {T.SP_3}; padding: {T.SP_5}; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.la-nomor-baris {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-nomor {{ display: flex; flex-direction: column; align-items: center; padding: {T.SP_2}; border-radius: {T.RADIUS_KARTU};
  background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.la-nomor b {{ font-size: {T.UKURAN_BAGIAN_STITCH}; }}
.la-nomor.kosong {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.la-skor {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_JUDUL_STITCH}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.la-bintang {{ color: {T.AKSEN_MURID_AMBER}; letter-spacing: .1em; font-size: {T.UKURAN_BAGIAN_STITCH}; }}
.la-riwayat {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-riwayat li {{ display: flex; justify-content: space-between; gap: {T.SP_3}; padding: {T.SP_3};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.la-aksi {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; }}
.la-aksi form {{ margin: 0; }}
.la-angka {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-angka li {{ display: flex; flex-direction: column; align-items: center; padding: {T.SP_3}; text-align: center;
  border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.la-angka b {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_JUDUL_STITCH}; }}
.la-lencana-besar {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-lencana-besar li {{ display: flex; gap: {T.SP_3}; align-items: center; padding: {T.SP_3};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.la-lencana-besar li.belum {{ opacity: .6; }}
.la-lencana-besar .ikon {{ font-size: {T.UKURAN_JUDUL_STITCH}; }}
"""

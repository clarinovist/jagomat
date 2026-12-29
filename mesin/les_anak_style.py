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
.la-ajak {{ padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_PERHATIAN_LATAR};
  color: {T.ANAK_PERHATIAN_TEKS}; font-weight: 700; font-size: {T.UKURAN_TEKS_CATATAN}; text-align: center; }}
.la-lencana {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.la-lencana-baris {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-lencana-chip {{ font-weight: 800; color: {T.ANAK_PERHATIAN_TEKS}; background: {T.ANAK_PERHATIAN_LATAR};
  padding: {T.SP_1} {T.SP_3}; border-radius: {T.RADIUS_PIL}; }}
.la-topbar-kanan {{ display: inline-flex; align-items: center; gap: {T.SP_3}; margin-left: auto; }}
.la-topbar-anak {{ text-align: right; font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.25; color: {T.TEKS_VARIAN}; }}
.la-topbar-anak b {{ display: block; color: {T.TEKS_JUDUL}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.la-les {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; border-radius: {T.RADIUS_KARTU_BESAR};
  padding: {T.SP_4}; display: flex; flex-direction: column; gap: {T.SP_1}; margin-block-end: {T.SP_4}; }}
.la-les p, .la-les h2 {{ margin: 0; }}
.la-les-alis {{ font: 800 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .06em;
  text-transform: uppercase; color: {T.TEKS_DI_TEAL}; }}
.la-les-judul {{ font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_PUTIH}; }}
.la-les-meta {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_DI_TEAL}; }}
.la-les-hitung {{ align-self: flex-start; background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL};
  font: 800 {T.UKURAN_TEKS_CATATAN}/1.3 {T.FONT_HEADLINE}; padding: 3px 10px; border-radius: {T.RADIUS_PIL};
  margin-bottom: {T.SP_1}; }}
.la-masuk {{ display: flex; align-items: center; justify-content: center; gap: {T.SP_2}; width: 100%;
  min-height: {T.TINGGI_CTA}; margin-top: {T.SP_2}; border-radius: {T.RADIUS_SEDANG}; border: 0;
  font: 800 1rem {T.FONT_HEADLINE}; text-decoration: none; cursor: pointer; box-sizing: border-box; }}
.la-masuk.aktif {{ background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; box-shadow: {T.BAYANGAN_TIMBUL_SEDANG}; }}
.la-masuk.mati {{ background: {T.LATAR_BENING_PUTIH}; color: {T.TEKS_DI_TEAL}; cursor: not-allowed; }}
.la-les-ket {{ font-size: {T.UKURAN_TEKS_META}; text-align: center; color: {T.TEKS_DI_TEAL_REDUP}; }}
.la-tugas-daftar {{ display: flex; flex-direction: column; gap: {T.SP_3}; margin-block-end: {T.SP_4}; }}
.la-tugas {{ position: relative; background: {T.LATAR_KARTU}; border: 2px solid {T.AKSEN_MURID_KORAL};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_4}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.la-tugas.selesai {{ border-color: {T.ANAK_BAIK_LATAR}; background: {T.ANAK_BAIK_LATAR}; }}
.la-tugas.telat {{ border-color: {T.AKSEN_MURID_AMBER}; background: {T.ANAK_PERHATIAN_LATAR}; }}
.la-tugas-atas {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; flex-wrap: wrap; }}
.la-tugas-lbl {{ font: 800 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; letter-spacing: .06em;
  text-transform: uppercase; color: {T.TEKS_VARIAN}; }}
.la-tugas h3 {{ font: 800 1.05rem/1.3 {T.FONT_HEADLINE}; margin: 0; color: {T.TEKS_JUDUL}; }}
.la-tugas-tautan {{ color: inherit; text-decoration: none; }}
.la-tugas-tautan::after {{ content: ""; position: absolute; inset: 0; border-radius: inherit; }}
.la-tugas-tautan:hover {{ text-decoration: underline; }}
.la-meta2 {{ margin: 0; font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.la-bar {{ height: 8px; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_NETRAL_LATAR}; overflow: hidden; }}
.la-bar i {{ display: block; height: 100%; background: {T.AKSEN_MURID_KORAL}; border-radius: {T.RADIUS_PIL}; }}
.la-ch {{ display: inline-flex; align-items: center; gap: 4px; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE};
  padding: 3px 10px; border-radius: {T.RADIUS_PIL}; white-space: nowrap; }}
.la-ch.koral {{ background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; }}
.la-ch.hijau {{ background: {T.LATAR_KARTU}; color: {T.ANAK_BAIK_TEKS}; }}
.la-ch.amber {{ background: {T.LATAR_KARTU}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.la-ch.netral {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; }}
.la-sapa {{ display: grid; grid-template-columns: 70px 1fr; gap: {T.SP_3}; align-items: center; }}
.la-sapa-maskot {{ width: 70px; height: auto; display: block; }}
.la-sapa h1 {{ font: 800 1.35rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; margin: 0; }}
.la-sapa-meta {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; margin: 0; }}
.la-btn {{ display: flex; align-items: center; justify-content: center; width: 100%; min-height: {T.TINGGI_KONTROL};
  border-radius: {T.RADIUS_SEDANG}; border: 0; font: 800 .95rem {T.FONT_HEADLINE}; text-decoration: none;
  cursor: pointer; box-sizing: border-box; }}
.la-btn.koral {{ background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; box-shadow: 0 4px 0 {T.AKSEN_KORAL_TEPI}; }}
.la-btn.koral:hover {{ background: {T.AKSEN_KORAL_HOVER}; }}
.la-btn.teal {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.la-btn.teal:hover {{ background: {T.AKSEN_TEAL_HOVER}; }}
.la-btn.garis {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; border: 1.5px solid {T.AKSEN_TEAL_TUA}; }}
.la-btn.garis:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.la-jalan {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_4}; display: flex; flex-direction: column;
  gap: {T.SP_3}; margin-block-end: {T.SP_4}; }}
.la-jalan h2 {{ font: 800 1.05rem/1.3 {T.FONT_HEADLINE}; margin: 0; color: {T.TEKS_JUDUL}; }}
.la-titik-baris {{ display: grid; grid-template-columns: repeat(8, 1fr); gap: 4px; margin: 0; padding: 0;
  list-style: none; text-align: center; }}
.la-titik {{ display: flex; flex-direction: column; align-items: center; gap: 3px; font: 700 0.72rem {T.FONT_HEADLINE};
  color: {T.TEKS_SUBTLE}; }}
.la-titik .la-o {{ width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center;
  font: 800 0.75rem {T.FONT_HEADLINE}; background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS};
  border: 2px solid transparent; }}
.la-titik.hadir .la-o {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.la-titik.tidak .la-o {{ background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; border-color: {T.BORDER_GALAT}; }}
.la-titik.izin .la-o {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS};
  border-color: {T.ANAK_PERHATIAN_BORDER}; }}
.la-titik.kini .la-o {{ background: {T.LATAR_KARTU}; border: 2px dashed {T.AKSEN_TEAL_TUA}; color: {T.AKSEN_TEAL_TUA}; }}
.la-t {{ width: 10px; height: 10px; border-radius: 3px; background: {T.ANAK_NETRAL_LATAR}; box-sizing: border-box; }}
.la-t.ok {{ background: {T.AKSEN_MURID_AMBER}; }}
.la-t.on {{ background: {T.LATAR_KARTU}; border: 2px solid {T.AKSEN_MURID_KORAL}; }}
.la-ring {{ display: flex; justify-content: space-between; flex-wrap: wrap; gap: {T.SP_2};
  font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; margin: 0; }}
.la-ring b {{ color: {T.TEKS_JUDUL}; font-family: {T.FONT_HEADLINE}; }}
.la-leg {{ display: flex; gap: {T.SP_3}; flex-wrap: wrap; font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_SUBTLE}; }}
.la-leg span {{ display: inline-flex; align-items: center; gap: 4px; }}
.la-leg i {{ display: inline-block; width: 10px; height: 10px; }}
.la-leg-hadir {{ border-radius: 50%; background: {T.AKSEN_MURID_UTAMA}; }}
.la-leg-tugas {{ border-radius: 3px; background: {T.AKSEN_MURID_AMBER}; }}
.la-hadiah {{ display: grid; grid-template-columns: 34px 1fr; gap: 10px; align-items: center;
  background: {T.ANAK_PERHATIAN_LATAR}; border-radius: 14px; padding: 8px 10px;
  font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.la-hadiah b {{ display: block; font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.la-medali {{ width: 34px; height: 34px; border-radius: 50%; background: {T.AKSEN_MURID_AMBER};
  display: grid; place-items: center; color: {T.TEKS_PUTIH}; font: 800 0.95rem {T.FONT_HEADLINE};
  box-shadow: {T.BAYANGAN_TIMBUL_TIPIS}; }}
.la-absen {{ background: {T.LATAR_GALAT}; border-radius: 14px; padding: 10px 12px;
  font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_GALAT}; margin: 0; }}
.la-lh {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_3} {T.SP_4};
  display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; }}
.la-lh b {{ display: block; font: 800 0.95rem/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.la-lh span {{ font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.la-lh a {{ font: 800 {T.UKURAN_TEKS_LABEL}/1.2 {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA};
  text-decoration: none; min-height: {T.TARGET_SENTUH}; display: flex; align-items: center; white-space: nowrap; }}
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
.la-nomor {{ aspect-ratio: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: {T.SP_1}; border-radius: {T.RADIUS_KARTU}; background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA};
  border: 2px solid {T.AKSEN_MURID_UTAMA}; font: 800 1.05rem {T.FONT_HEADLINE}; box-sizing: border-box; }}
.la-nomor b {{ font-size: 1.05rem; line-height: 1.2; }}
.la-nomor span {{ font: 700 0.68rem {T.FONT_BODY}; }}
.la-nomor.ragu {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; border-color: {T.AKSEN_MURID_AMBER}; }}
.la-nomor.kosong {{ background: {T.LATAR_KARTU}; color: {T.ANAK_NETRAL_TEKS}; border-color: {T.ANAK_BORDER_PIL}; border-style: dashed; }}
/* Mockup Ruang Anak K6: tiap butir catatan guru = kartu kecil; komentar baris kecil di bawahnya. */
.la-komentar {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-komentar li {{ padding: {T.SP_3}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_KARTU}; line-height: 1.45; }}
.la-komentar li b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.la-komentar li small {{ display: block; margin-top: 2px; color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_META}; }}
.la-info {{ background: {T.ANAK_INFO_LATAR}; color: {T.ANAK_INFO_TEKS}; border-radius: {T.RADIUS_KARTU};
  padding: {T.SP_3}; font-size: {T.UKURAN_TEKS_CATATAN}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.la-info.kuning {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.la-lampir {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_4}; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.la-lampir-atas {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; }}
.la-lampir h2 {{ font: 800 0.95rem/1.3 {T.FONT_HEADLINE}; margin: 0; }}
.la-thumb {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-thumb li {{ background: {T.ANAK_ABU_HANGAT}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_SEDANG}; padding: {T.SP_2} {T.SP_3}; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE};
  color: {T.TEKS_JUDUL}; }}
.la-galat-foto, .la-baik-foto {{ display: flex; gap: {T.SP_2}; align-items: center; padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; }}
.la-baik-foto {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; }}
.la-galat-foto b, .la-baik-foto b {{ font-size: {T.UKURAN_TEKS_LABEL}; }}
.la-galat-foto svg, .la-baik-foto svg {{ flex: none; width: 20px; height: 20px; }}
.la-foto-form {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; }}
.la-foto {{ position: relative; display: flex; align-items: center; justify-content: center; gap: {T.SP_2};
  min-height: {T.TINGGI_KONTROL}; border-radius: {T.RADIUS_SEDANG}; border: 1.5px dashed {T.AKSEN_TEAL_TUA};
  background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font: 800 .88rem {T.FONT_HEADLINE};
  cursor: pointer; width: 100%; box-sizing: border-box; }}
.la-foto:focus-within {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.la-aksi-kirim {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.la-aksi-kirim form {{ margin: 0; }}
.la-catatan-tengah {{ text-align: center; font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_SUBTLE}; margin: 0; }}
.la-tautan-redup {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; text-decoration: none; }}
.la-tautan-redup:hover {{ text-decoration: underline; }}
.la-skor {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_JUDUL_STITCH}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.la-bintang {{ color: {T.AKSEN_AMBER_TUA}; letter-spacing: .06em; font-size: {T.UKURAN_TEKS_LABEL}; }}
.la-rayakan {{ display: flex; flex-direction: column; align-items: center; text-align: center; gap: {T.SP_1};
  padding: {T.SP_2} 0; position: relative; z-index: 0; }}
.la-rayakan-maskot {{ width: 110px; height: auto; display: block; }}
.la-rayakan h1 {{ font: 800 1.6rem/1.2 {T.FONT_HEADLINE}; margin: 0; color: {T.AKSEN_TEAL_TUA}; }}
.la-rayakan p {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.la-konfeti {{ position: absolute; inset: 0; pointer-events: none; background:
  linear-gradient({T.AKSEN_MURID_KORAL}, {T.AKSEN_MURID_KORAL}) 10% 20%/8px 3px no-repeat,
  linear-gradient({T.AKSEN_MURID_UTAMA}, {T.AKSEN_MURID_UTAMA}) 85% 15%/3px 9px no-repeat,
  linear-gradient({T.AKSEN_MURID_AMBER}, {T.AKSEN_MURID_AMBER}) 22% 55%/7px 3px no-repeat,
  linear-gradient({T.AKSEN_MURID_KORAL}, {T.AKSEN_MURID_KORAL}) 80% 50%/3px 8px no-repeat,
  linear-gradient({T.AKSEN_MURID_UTAMA}, {T.AKSEN_MURID_UTAMA}) 70% 8%/8px 3px no-repeat,
  linear-gradient({T.AKSEN_MURID_AMBER}, {T.AKSEN_MURID_AMBER}) 30% 6%/3px 7px no-repeat; }}
.la-skor-kartu {{ display: flex; align-items: center; justify-content: center; gap: {T.SP_4};
  background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_3} {T.SP_4}; }}
.la-skor-angka b {{ font: 800 2rem/1.1 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.la-skor-angka small {{ display: block; font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.la-bintang-besar {{ display: flex; gap: {T.SP_1}; align-items: center; }}
.la-bintang-besar svg {{ width: 28px; height: 28px; }}
.la-bintang-isi {{ fill: {T.AKSEN_MURID_AMBER}; stroke: {T.AKSEN_AMBER_TUA}; }}
.la-bintang-kosong {{ fill: {T.ANAK_NETRAL_LATAR}; stroke: {T.BORDER_VARIAN}; }}
.la-pita {{ display: grid; grid-template-columns: 34px 1fr; gap: {T.SP_3}; align-items: center;
  background: {T.ANAK_PERHATIAN_LATAR}; border-radius: {T.RADIUS_KARTU}; padding: {T.SP_2} {T.SP_3};
  font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.la-pita b {{ display: block; font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.la-riwayat-kartu {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_3} {T.SP_4}; display: flex; flex-direction: column;
  gap: {T.SP_2}; }}
.la-riwayat {{ display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; }}
.la-riwayat li {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2};
  padding: {T.SP_2} 0; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.la-riwayat li:first-child {{ border-top: 0; padding-top: 0; }}
.la-riwayat li:last-child {{ padding-bottom: 0; }}
.la-riwayat li b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.la-riwayat li small {{ display: block; color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_META}; }}
.la-riwayat .baru {{ color: {T.AKSEN_TEAL_TUA}; white-space: nowrap; }}
.la-riwayat .skor-riwayat {{ white-space: nowrap; }}
.la-aksi {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; }}
.la-aksi form {{ margin: 0; }}
.la-medali-besar {{ width: 120px; height: 120px; border-radius: 50%; margin: 4px auto 14px;
  background: radial-gradient(circle at 35% 30%, {T.ADEGAN_BANGUN_KUNING[1]}, {T.AKSEN_MURID_AMBER} 55%, {T.AKSEN_AMBER_TUA});
  display: grid; place-items: center; box-shadow: 0 0 0 8px {T.ANAK_PERHATIAN_LATAR}, {T.BAYANGAN_TIMBUL_GELAP};
  position: relative; }}
.la-medali-maskot {{ width: 84px; height: auto; display: block; }}
.la-angka {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-angka li {{ display: flex; flex-direction: column; align-items: center; padding: {T.SP_2}; text-align: center;
  border-radius: {T.RADIUS_KARTU}; background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_META}; }}
.la-angka b {{ display: block; font: 800 {T.UKURAN_ANGKA_DEWASA}/1.2 {T.FONT_HEADLINE}; color: {T.AKSEN_AMBER_TUA}; }}
.la-angka li:first-child b {{ color: {T.AKSEN_TEAL_TUA}; }}
.la-angka li:nth-child(3) b::after {{ content: " ★"; }}
.la-isi .la-sub-label, .la-sub-label {{ display: block; font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE};
  letter-spacing: .06em; text-transform: uppercase; color: {T.TEKS_VARIAN}; margin: 0 0 {T.SP_2}; }}
/* Mockup Ruang Anak K9: baris amber bermedali bulat; yang belum didapat abu-abu. */
.la-lencana-grid {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-lencana-grid li {{ display: grid; grid-template-columns: 48px 1fr; column-gap: {T.SP_3}; align-items: center;
  padding: {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS};
  font: 800 1rem/1.25 {T.FONT_HEADLINE}; }}
.la-lencana-ikon {{ grid-row: span 2; width: 48px; height: 48px; border-radius: 50%; display: grid; place-items: center;
  background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; }}
.la-lencana-ikon svg {{ width: 24px; height: 24px; }}
.la-lencana-grid li.belum {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; }}
.la-lencana-grid li.belum .la-lencana-ikon {{ background: {T.ANAK_BORDER_PIL}; color: {T.ANAK_NETRAL_TEKS}; }}
.la-lencana-ket {{ font: 400 {T.UKURAN_TEKS_META}/1.25 {T.FONT_BODY}; color: inherit; }}
.la-lencana-besar {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.la-lencana-besar li {{ display: flex; gap: {T.SP_3}; align-items: center; padding: {T.SP_3};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.la-lencana-besar li.belum {{ opacity: .6; }}
.la-lencana-besar .ikon {{ font-size: {T.UKURAN_JUDUL_STITCH}; }}

/* Mockup Ruang Anak K10: kartu ajakan navy bermaskot, chip info, tombol koral; keadaan akhir = kartu rayakan amber. */
.cu-ajak {{ padding: {T.SP_5}; background: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.la-isi .cu-ajak h1 {{ color: {T.TEKS_PUTIH}; font-size: {T.UKURAN_BAGIAN_STITCH}; }}
.cu-alis {{ font-weight: 800; font-size: {T.UKURAN_TEKS_META}; letter-spacing: .06em; text-transform: uppercase;
  color: {T.AKSEN_MURID_AMBER}; }}
.cu-sapa {{ display: grid; grid-template-columns: 64px 1fr; gap: {T.SP_3}; align-items: center; }}
.cu-maskot {{ width: 64px; height: auto; display: block; }}
.cu-chips {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.cu-chip {{ padding: 2px {T.SP_3}; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_BENING_PUTIH};
  font-size: {T.UKURAN_TEKS_META}; font-weight: 700; }}
.cu-teks {{ color: {T.ANAK_AKSEN_LATAR}; }}
.cu-ajak form {{ margin: 0; }}
.la-tombol.cu-tombol {{ width: 100%; }}
.cu-pesan {{ color: {T.AKSEN_MURID_AMBER}; font-weight: 700; font-size: {T.UKURAN_TEKS_LABEL}; }}
.cu-tautan a {{ color: {T.TEKS_PUTIH}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.cu-aksi .la-tombol {{ flex: 1; }}
.cu-rayakan {{ align-items: center; text-align: center; padding: {T.SP_5}; background: {T.ANAK_PERHATIAN_LATAR};
  border: 2px solid {T.ANAK_PERHATIAN_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.cu-rayakan .cu-maskot {{ width: 96px; }}
"""

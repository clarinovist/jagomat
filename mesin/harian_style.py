"""CSS Latihan Harian: halaman anak (`GAYA_HARIAN`) dan potongan kecil untuk kartu beranda murid (`GAYA_KARTU`).

Semua warna, jarak, radius, dan ukuran dari `design_tokens` (tanpa hex). Tombol dan pilihan besar untuk jari anak
(tinggi >= `T.TARGET_SENTUH`), status benar/salah selalu disertai teks (bukan warna saja).
Komponen ceria bersama (progres, banner, hero, kartu ajakan, titik hari) ada di `playful_style.GAYA_CERIA`, yang
ditambahkan pemanggil ke `<head>`. `GAYA_KARTU` disisipkan sebagai `<style>` di dalam kartu supaya beranda murid tidak perlu
menambah stylesheet (CSP `style-src 'unsafe-inline'` sudah berlaku).
"""
from __future__ import annotations

import design_tokens as T

_TINGGI_PILIHAN = "3.5rem"
_LEBAR_NOMOR = "2rem"
_OPASITAS_NONAKTIF = ".9"  # baris Jagoan Plus: tampak nonaktif, teks tetap >= 4,5:1 dan bingkai >= 3:1

GAYA_KARTU = f"""
.hr-sr {{ position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden;
  clip: rect(0 0 0 0); white-space: nowrap; border: 0; }}
.hr-tombol {{ display: inline-flex; align-items: center; justify-content: center; min-height: {T.TINGGI_CTA};
  padding: 0 {T.SP_5}; font: inherit; font-weight: 700; text-decoration: none; text-align: center; cursor: pointer;
  background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; border: 0; border-radius: {T.RADIUS_PIL};
  box-shadow: 0 4px 0 {T.AKSEN_KORAL_TEPI}; }}
.hr-tombol:hover {{ background: {T.AKSEN_KORAL_HOVER}; }}
.hr-kartu-beranda {{ display: flex; flex-direction: column; align-items: stretch; gap: {T.SP_3}; }}
.hr-kartu-beranda p {{ margin: 0; }}
.hr-kartu-beranda .hr-kelas {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_BAGIAN_STITCH}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.hr-tombol.sekunder {{ background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; border: 2px solid {T.BORDER_KONTROL}; box-shadow: none; }}
.hr-tombol.sekunder:hover {{ border-color: {T.ANAK_AKSEN}; }}
.hr-tautan-sekunder {{ align-self: center; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700;
  color: {T.AKSEN_TEAL_TUA}; text-decoration: underline; text-underline-offset: 3px; }}
.hr-tautan-sekunder:hover {{ color: {T.TEKS_JUDUL}; }}
"""

GAYA_HARIAN = GAYA_KARTU + f"""
.hr-isi {{ display: flex; flex-direction: column; gap: {T.SP_4}; padding-bottom: {T.SP_6}; }}
.hr-isi h1, .hr-isi h2, .hr-isi h3, .hr-isi p {{ margin: 0; }}
.hr-isi h1 {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_JUDUL_STITCH}; font-weight: 800; line-height: 1.2; }}
.hr-isi h2 {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_BAGIAN_STITCH}; font-weight: 800; }}
.hr-isi header, .hr-isi section[aria-label] {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.hr-isi :focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.hr-kartu {{ display: flex; flex-direction: column; gap: {T.SP_3}; padding: {T.SP_5}; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.hr-berjalan {{ border: 2px solid {T.AKSEN_MURID_UTAMA}; }}
.hr-maju {{ height: .5rem; overflow: hidden; background: {T.ANAK_ABU_HANGAT}; border-radius: {T.RADIUS_PIL}; }}
.hr-maju i {{ display: block; height: 100%; background: {T.AKSEN_MURID_UTAMA}; border-radius: inherit; }}
.hr-tombol.teal {{ background: {T.AKSEN_TEAL_TUA}; box-shadow: none; }}
.hr-tombol.teal:hover {{ background: {T.AKSEN_TEAL_HOVER}; }}
.hr-gagal {{ align-items: center; text-align: center; }}
.hr-ikon-gagal {{ display: grid; place-items: center; width: 56px; height: 56px; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_UBIN_KORAL}; color: {T.AKSEN_KORAL_TUA}; font: 800 1.75rem/1 {T.FONT_HEADLINE}; }}
.hr-gagal .hr-tombol {{ align-self: stretch; }}
.hr-redup {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ANAK_TEKS_REDUP}; }}
.hr-daftar {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: 0; padding: 0; list-style: none; }}
.hr-form-kelas {{ display: flex; flex-direction: column; gap: {T.SP_4}; margin: 0; }}
.hr-baris {{ position: relative; display: flex; align-items: center; gap: {T.SP_3}; width: 100%; min-height: {_TINGGI_PILIHAN};
  padding: {T.SP_2} {T.SP_4}; color: {T.TEKS_JUDUL}; background: {T.LATAR_KARTU}; cursor: pointer;
  border: 2px solid {T.BORDER_KONTROL}; border-radius: {T.RADIUS_KARTU}; }}
.hr-baris:hover {{ border-color: {T.ANAK_AKSEN}; }}
.hr-baris:has(input:checked) {{ background: {T.ANAK_AKSEN_LATAR}; border-color: {T.ANAK_AKSEN}; }}
.hr-baris:has(input:focus-visible) {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.hr-baris input {{ position: absolute; opacity: 0; width: 1px; height: 1px; margin: 0; pointer-events: none; }}
.hr-no {{ flex: none; display: inline-flex; align-items: center; justify-content: center; width: {_LEBAR_NOMOR}; height: {_LEBAR_NOMOR};
  font-family: {T.FONT_HEADLINE}; font-weight: 800; background: {T.ANAK_ABU_HANGAT}; border-radius: {T.RADIUS_BULAT}; }}
.hr-baris:has(input:checked) .hr-no {{ background: {T.ANAK_AKSEN}; color: {T.TEKS_PUTIH}; }}
.hr-baris-isi {{ flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }}
.hr-baris-isi b {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_BAGIAN_DEWASA}; font-weight: 800; }}
.hr-ket {{ display: flex; align-items: center; gap: {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.hr-bar {{ flex: none; width: 3rem; height: .4rem; overflow: hidden; background: {T.ANAK_ABU_HANGAT}; border-radius: {T.RADIUS_PIL}; }}
.hr-bar i {{ display: block; height: 100%; background: {T.ANAK_AKSEN}; }}
.hr-persen {{ font-weight: 700; color: {T.TEKS_JUDUL}; }}
.hr-chip {{ flex: none; padding: 0 {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 800; color: {T.TEKS_VARIAN};
  background: {T.ANAK_ABU_HANGAT}; border-radius: {T.RADIUS_PIL}; }}
.hr-chip.saran {{ color: {T.TEKS_JUDUL}; background: {T.AKSEN_MURID_AMBER}; }}
div.hr-baris.hr-plus {{ cursor: default; opacity: {_OPASITAS_NONAKTIF}; }}
div.hr-baris.hr-plus:hover {{ border-color: {T.BORDER_KONTROL}; }}
div.hr-baris.saran {{ cursor: default; background: {T.ANAK_AKSEN_LATAR}; border-color: {T.ANAK_AKSEN}; }}
div.hr-baris.saran .hr-no {{ background: {T.ANAK_AKSEN}; color: {T.TEKS_PUTIH}; }}
.hr-baris .ceria-stiker {{ flex: none; align-self: center; }}
.hr-mulai-besar {{ width: 100%; min-height: 3.5rem; font-size: {T.UKURAN_SOAL}; }}
.hr-catatan-kelas {{ text-align: center; color: {T.ANAK_TEKS_REDUP}; }}
.hr-selesai-kepala {{ text-align: center; }}
.hr-rayakan {{ position: relative; overflow: hidden; }}
.hr-rayakan > .ceria-konfeti {{ position: absolute; inset: 0; pointer-events: none; }}
.hr-skor {{ display: flex; align-items: center; gap: {T.SP_4}; padding: {T.SP_4} {T.SP_5}; background: {T.LATAR_KARTU};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.hr-skor .ceria-bintang {{ flex: 1; min-width: 0; }}
.hr-skor .ceria-bintang i {{ border-color: {T.ANAK_BORDER_PIL}; }}
.hr-skor .ceria-bintang i.ceria-isi {{ background: {T.AKSEN_MURID_AMBER}; border-color: {T.AKSEN_MURID_AMBER}; }}
.hr-skor p {{ display: flex; flex-direction: column; align-items: flex-end; }}
.hr-skor b {{ font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_ANGKA_FUNNEL}; font-weight: 800; line-height: 1; color: {T.TEKS_JUDUL}; }}
.hr-skor small {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.hr-semangat {{ text-align: center; font-weight: 700; }}
.hr-ulangi {{ display: flex; flex-direction: column; gap: {T.SP_2}; }}
.hr-ulangi a.hr-baris, .hr-ulangi button.hr-baris {{ font: inherit; text-align: left; text-decoration: none; }}
.hr-ulangi .hr-baris:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.hr-ulangi .hr-no {{ font-size: {T.UKURAN_SOAL}; background: {T.ANAK_AKSEN_LATAR}; color: {T.ANAK_AKSEN}; }}
.hr-chip.perhatian {{ color: {T.ANAK_PERHATIAN_TEKS}; background: {T.ANAK_PERHATIAN_LATAR}; }}
.hr-chip.teal {{ color: {T.ANAK_AKSEN}; background: {T.ANAK_AKSEN_LATAR}; }}
.hr-ulangi-plus, .hr-plus-info {{ margin: 0; padding: {T.SP_3} {T.SP_4}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.ANAK_INFO_TEKS};
  background: {T.ANAK_INFO_LATAR}; border-radius: {T.RADIUS_KARTU}; }}
.hr-plus-info a {{ font-weight: 800; color: inherit; white-space: nowrap; }}
.hr-ulangi-info {{ padding: {T.SP_3} {T.SP_4}; background: {T.ANAK_AKSEN_LATAR}; border-radius: {T.RADIUS_KARTU}; }}
.hr-info {{ font-weight: 700; }}
.hr-soal {{ font-size: {T.UKURAN_SOAL}; font-weight: {T.BOBOT_SOAL}; line-height: {T.LINE_HEIGHT_SOAL}; }}
.hr-isi form {{ display: flex; flex-direction: column; gap: {T.SP_4}; margin: 0; }}
.hr-pilihan {{ display: grid; grid-template-columns: 1fr; gap: {T.SP_3}; margin: 0; padding: 0; border: 0; min-width: 0; }}
.hr-pilihan legend {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }}
.hr-pilih {{ display: flex; align-items: center; gap: {T.SP_3}; min-height: {_TINGGI_PILIHAN}; padding: {T.SP_2} {T.SP_4};
  font-size: {T.UKURAN_SOAL}; font-weight: 700; background: {T.LATAR_KARTU}; cursor: pointer;
  border: 2px solid {T.BORDER_KONTROL}; border-radius: {T.RADIUS_KARTU}; }}
.hr-pilih:has(input:checked) {{ background: {T.ANAK_AKSEN_LATAR}; border-color: {T.ANAK_AKSEN}; }}
.hr-pilih:has(input:checked) .hr-huruf {{ background: {T.ANAK_AKSEN}; color: {T.TEKS_PUTIH}; }}
.hr-pilih:focus-within {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.hr-pilih input {{ flex: none; width: 1.25rem; height: 1.25rem; }}
.hr-huruf {{ flex: none; display: inline-flex; align-items: center; justify-content: center; width: {_LEBAR_NOMOR}; height: {_LEBAR_NOMOR};
  font-family: {T.FONT_HEADLINE}; font-weight: 800; background: {T.ANAK_ABU_HANGAT}; border-radius: {T.RADIUS_BULAT}; }}
.hr-isi-pilihan {{ flex: 1; min-width: 0; overflow-wrap: anywhere; }}
.hr-tanda {{ flex: none; padding: 0 {T.SP_2}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; border-radius: {T.RADIUS_PIL}; }}
.hr-pilih.benar {{ background: {T.ANAK_BAIK_LATAR}; border-color: {T.ANAK_BAIK_TEKS}; cursor: default; }}
.hr-pilih.benar .hr-tanda {{ color: {T.ANAK_BAIK_TEKS}; }}
.hr-pilih.salah {{ background: {T.LATAR_GALAT}; border-color: {T.TEKS_GALAT}; cursor: default; }}
.hr-pilih.salah .hr-tanda {{ color: {T.TEKS_GALAT}; }}
.hr-pilih.diam {{ cursor: default; }}
.hr-cara {{ padding: {T.SP_4}; background: {T.ANAK_ABU_HANGAT}; border-radius: {T.RADIUS_KARTU}; }}
.hr-isi .hr-cara-judul {{ margin-bottom: {T.SP_1}; font-family: {T.FONT_HEADLINE}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 800;
  letter-spacing: .08em; text-transform: uppercase; color: {T.ANAK_TEKS_REDUP}; }}
.hr-aksi {{ display: flex; flex-wrap: wrap; gap: {T.SP_3}; }}
.hr-aksi .hr-tombol {{ flex: 1 1 10rem; }}
.hr-isi svg {{ max-width: 100%; height: auto; }}
@media (min-width: {T.ANAK_BATAS_HP}) {{
  .hr-pilihan {{ grid-template-columns: 1fr 1fr; }}
}}
@media (max-width: {T.ANAK_BATAS_HP}) {{
  /* Di HP gelembung maskot selebar layar dan menutupi konfeti; konfeti dipindah ke pita di atasnya. */
  .hr-rayakan:has(> .ceria-konfeti) {{ padding-top: {T.SP_5}; }}
  .hr-rayakan > .ceria-konfeti {{ bottom: auto; height: {T.SP_6}; }}
}}
"""

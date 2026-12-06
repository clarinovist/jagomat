"""Gaya tab "Latihan & Diagnosis" dan layar Tinjau sesi Panel Guru v2 (mockup panel-guru-diagnosis, 4 Des 2026).

Hanya kelas berawalan `v2-`; semua nilai dari `design_tokens`. Disisipkan oleh renderer tab dan bungkus tinjau v2,
jadi halaman lain dan tampilan v1 tidak berubah. CSP sudah `style-src 'unsafe-inline'`.
"""
from __future__ import annotations

import design_tokens as T
from guru_v2_style import P

GAYA_TAB = f"""<style>
.{P}k > h2.{P}kh {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_2}; flex-wrap: wrap;
  font-size: {T.UKURAN_BAGIAN_DEWASA}; margin: 0 0 10px; }}
.{P}kh .{P}sub {{ font: 700 {T.UKURAN_TEKS_CATATAN} {T.FONT_HEADLINE}; color: {T.ANAK_TEKS_REDUP}; margin: 0; }}
.{P}lnk-d {{ font: 800 {T.UKURAN_TEKS_CATATAN} {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; text-decoration: none; cursor: pointer;
  background: none; border: 0; padding: 0 4px; min-height: 36px; display: inline-flex; align-items: center; }}
.{P}lnk-d.{P}hapus {{ color: {T.TEKS_GALAT}; }}
.{P}buat-sesi > summary {{ list-style: none; cursor: pointer; display: flex; justify-content: space-between;
  align-items: center; gap: {T.SP_2}; font: 800 {T.UKURAN_BAGIAN_DEWASA} {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}buat-sesi > summary::-webkit-details-marker {{ display: none; }}
.{P}buat-sesi > summary::after {{ content: "Buka"; font: 800 {T.UKURAN_TEKS_CATATAN} {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; }}
.{P}buat-sesi[open] > summary::after {{ content: "Tutup"; }}
.{P}buat-sesi[open] > summary {{ margin-bottom: {T.SP_3}; }}
.{P}form-sesi {{ display: flex; flex-direction: column; gap: 14px; }}
.{P}set-dua {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: {T.SP_2}; }}
.{P}set-dua .{P}set {{ cursor: pointer; background: {T.LATAR_KARTU}; border: 1.5px solid {T.ANAK_BORDER};
  border-radius: 14px; padding: 10px 12px; }}
.{P}set-dua .{P}set input {{ position: absolute; opacity: 0; width: 1px; height: 1px; }}
.{P}set-dua .{P}set {{ position: relative; }}
.{P}set-dua .{P}set:has(input:checked) {{ border: 2px solid {T.AKSEN_TEAL_TUA}; background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.{P}set-dua .{P}set:has(input:checked) .{P}bulat {{ border: 5px solid {T.AKSEN_TEAL_TUA}; }}
.{P}set-dua .{P}set:focus-within {{ outline: 3px solid {T.AKSEN_TEAL_TUA}; outline-offset: 2px; }}
.{P}form-sesi .{P}lbl {{ margin-bottom: {T.SP_1}; }}
.{P}sesi-list {{ list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; }}
.{P}sesi-r {{ display: grid; grid-template-columns: minmax(0, 1fr) 44px auto auto; gap: 6px 12px; align-items: center;
  padding: 12px 0; border-top: 1px solid {T.ANAK_BORDER}; }}
.{P}sesi-r:first-child {{ border-top: 0; }}
.{P}sesi-r.{P}perlu, .{P}sesi-r.{P}sorot {{ background: {T.LAPORAN_V3_KORAL_MUDA}; margin: 0 -10px; padding: 12px 10px;
  border-radius: 12px; border-top-color: transparent; }}
.{P}sesi-r.{P}sorot:not(.{P}perlu) {{ background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.{P}sesi-r.{P}perlu + .{P}sesi-r, .{P}sesi-r.{P}sorot + .{P}sesi-r {{ border-top-color: transparent; }}
.{P}sr-utama b {{ display: block; font: 800 {T.UKURAN_TEKS_BANTUAN} {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}sr-utama small {{ font-size: {T.UKURAN_TEKS_META}; color: {T.PG_SUBTLE}; }}
.{P}sr-skor {{ font: 800 {T.UKURAN_TEKS_BANTUAN} {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; text-align: right; }}
.{P}sr-aksi {{ display: flex; align-items: center; gap: 4px; justify-content: flex-end; flex-wrap: wrap; }}
.{P}sr-aksi form {{ margin: 0; display: inline-flex; }}
.{P}sr-sakelar {{ position: absolute; opacity: 0; width: 1px; height: 1px; }}
.{P}sr-sakelar:focus-visible + label {{ outline: 3px solid {T.AKSEN_TEAL_TUA}; outline-offset: 2px; }}
.{P}sr-laci {{ grid-column: 1/-1; display: none; flex-wrap: wrap; gap: 6px; padding-top: 4px; }}
.{P}sr-laci.{P}hapus {{ flex-direction: column; align-items: stretch; background: {T.LAPORAN_V3_KORAL_MUDA};
  border: 1px solid {T.LAPORAN_V3_BATANG_SALAH}; border-radius: 12px; padding: 10px 12px; font-size: {T.UKURAN_TEKS_CATATAN};
  color: {T.TEKS_GALAT}; }}
.{P}sr-laci.{P}hapus p {{ margin: 0; }}
.{P}sr-laci.{P}hapus b {{ font-family: {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}sesi-r:has(.{P}sk-cetak:checked) .{P}sr-laci.{P}cetak,
.{P}sesi-r:has(.{P}sk-hapus:checked) .{P}sr-laci.{P}hapus {{ display: flex; }}
.{P}sr-catat {{ grid-column: 1/-1; margin: 0; font-size: {T.UKURAN_TEKS_META}; color: {T.PG_SUBTLE}; }}
.{P}sr-catat::before {{ content: "🔒 "; }}
.{P}t-hapus {{ background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; border: 0; }}
.{P}bantu {{ font-size: {T.UKURAN_TEKS_META}; color: {T.PG_SUBTLE}; margin: {T.SP_1} 0 0; }}
.{P}urut .{P}sub-b {{ display: block; font: 400 {T.UKURAN_TEKS_META} {T.FONT_BODY}; color: {T.PG_SUBTLE}; }}
.{P}bar-m .{P}bar i.{P}hijau {{ background: {T.LAPORAN_V3_HIJAU}; }}
.{P}bar-m .{P}bar i.{P}amber {{ background: {T.AKSEN_MURID_AMBER}; }}
.{P}bar-m .{P}bar i.{P}koral {{ background: {T.AKSEN_MURID_KORAL}; }}
.{P}bar-m.{P}bar-peta {{ grid-template-columns: minmax(96px, 1fr) 1.3fr 112px; }}
.{P}bar-m.{P}bar-peta .{P}n {{ white-space: nowrap; }}
.{P}kode-ring {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: {T.SP_2}; }}
.{P}kode-ring span {{ background: {T.ANAK_LATAR_KARTU_HALUS}; border: 1px solid {T.ANAK_BORDER}; border-radius: 12px;
  padding: {T.SP_2} 10px; font: 800 {T.UKURAN_BAGIAN_STITCH} {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums; color: {T.TEKS_JUDUL}; }}
.{P}kode-ring b {{ display: inline-grid; place-items: center; width: 22px; height: 22px; border-radius: 6px;
  background: {T.TEKS_JUDUL}; color: {T.TEKS_PUTIH}; font-size: {T.UKURAN_TEKS_META}; margin-right: 6px; vertical-align: 3px; }}
.{P}kode-ring small {{ display: block; font: 600 {T.UKURAN_TEKS_META} {T.FONT_BODY}; color: {T.PG_SUBTLE}; }}
@container app (max-width: 44rem) {{
  .{P}set-dua {{ grid-template-columns: 1fr; }}
  .{P}sesi-r {{ grid-template-columns: minmax(0, 1fr) auto; }}
  .{P}sesi-r .{P}sr-skor {{ text-align: left; }}
  .{P}sesi-r .{P}sr-aksi {{ grid-column: 1/-1; justify-content: flex-start; }}
  .{P}kode-ring {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
}}
</style>"""


GAYA_TINJAU = f"""<style>
main.{P}tinjau-v2.sesi-badan-st {{ max-width: none; width: 100%; padding: 0; margin: 0; }}
.{P}tinjau-v2 .sesi-jejak-st {{ margin: 0 0 {T.SP_3}; }}
.{P}judul-t {{ margin: 0 0 {T.SP_3}; }}
.{P}judul-t-h {{ font: 800 {T.UKURAN_JUDUL_STITCH} {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; margin: 0; letter-spacing: -.01em; }}
.{P}judul-t .{P}sub {{ margin: 2px 0 0; font-size: {T.UKURAN_TEKS_BANTUAN}; color: {T.TEKS_VARIAN}; }}
.{P}tinjau-g {{ margin: 0; }}
.{P}tinjau-g .{P}kolom {{ display: flex; flex-direction: column; gap: {T.SP_3}; min-width: 0; }}
.{P}tinjau-g .{P}k {{ margin: 0; }}
.{P}tinjau-g .{P}ring-periksa .{P}sub {{ margin: 0; font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.{P}soal-t {{ grid-template-columns: 34px minmax(0, 1fr); }}
.{P}soal-isi {{ display: flex; flex-direction: column; gap: {T.SP_2}; min-width: 0; }}
.{P}soal-t .{P}tanya {{ font: 700 {T.UKURAN_TEKS_BANTUAN} {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}soal-t .{P}tanya p {{ margin: 0; }}
.{P}soal-t .{P}jwb {{ margin: 0; font-size: {T.UKURAN_TEKS_CATATAN}; }}
.{P}cara-t {{ margin: 0; background: {T.LATAR_KARTU}; border: 1px solid {T.ANAK_BORDER}; border-radius: 10px;
  padding: {T.SP_2} 10px; font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_JUDUL}; }}
.{P}coret {{ margin: {T.SP_2} 0 0; }}
.{P}coret img {{ display: block; max-width: 100%; height: auto; background: {T.ANAK_ABU_HANGAT};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.{P}coret figcaption {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; margin-top: {T.SP_1}; }}
.{P}kode-pilih {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; }}
.{P}kode-pilih label, .{P}usul {{ font: 800 {T.UKURAN_TEKS_CATATAN} {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}usul {{ color: {T.TEKS_VARIAN}; display: inline-flex; align-items: center; gap: {T.SP_1}; }}
.pendamping-editorial-st .{P}tinjau-v2 .{P}soal-t select.{P}pilih-kode.{P}pilih-kode {{ width: auto; min-width: 12rem;
  height: 42px; min-height: 42px; border: 1.5px solid {T.BORDER_KONTROL}; border-radius: 10px; padding: 0 10px;
  font: 700 {T.UKURAN_TEKS_LABEL} {T.FONT_BODY}; color: {T.TEKS_JUDUL}; background: {T.LATAR_KARTU}; max-width: 100%; }}
.{P}soal-t .koreksi-status-dugaan-st {{ display: none; }}
.{P}soal-t .usulan-st, .{P}soal-t .koreksi-status-st {{ margin: 0; }}
.{P}rinci-t > summary {{ cursor: pointer; font: 800 {T.UKURAN_TEKS_META} {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA};
  min-height: 32px; display: flex; align-items: center; }}
.{P}rinci-isi {{ display: flex; flex-direction: column; gap: {T.SP_2}; padding-top: {T.SP_2};
  border-top: 1px dashed {T.ANAK_BORDER}; font-size: {T.UKURAN_TEKS_CATATAN}; }}
.{P}lain-t > summary {{ list-style: none; cursor: pointer; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN};
  display: flex; align-items: center; gap: {T.SP_1}; flex-wrap: wrap; }}
.{P}lain-t > summary::-webkit-details-marker {{ display: none; }}
.{P}lain-t .{P}lnk-d {{ font: 800 {T.UKURAN_TEKS_CATATAN} {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; }}
.{P}lain-t[open] > summary .{P}lnk-d {{ visibility: hidden; }}
.{P}lain-t > .{P}soal-list {{ margin-top: {T.SP_2}; }}
.{P}leg-kode {{ display: grid; grid-template-columns: auto 1fr; gap: {T.SP_2} 10px; margin: 0; align-items: start;
  font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_JUDUL}; }}
.{P}leg-kode dd {{ margin: 0; }}
.{P}leg-kode .{P}chip {{ min-width: 22px; justify-content: center; }}
.{P}tinjau-g .koreksi-legenda-st {{ margin-top: {T.SP_2}; font-size: {T.UKURAN_TEKS_CATATAN}; }}
.{P}k.{P}konfirmasi {{ border: 2px solid {T.AKSEN_TEAL_TUA}; }}
.{P}k.{P}konfirmasi .{P}sub {{ font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.{P}konf-status {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2}; flex-wrap: wrap;
  margin-top: {T.SP_3}; font: 700 {T.UKURAN_TEKS_CATATAN} {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.{P}konf-aksi button.{P}t-koral {{ background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; border: 0; }}
.{P}konf-aksi button.{P}t-garis {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; border: 1.5px solid {T.AKSEN_TEAL_TUA}; }}
.{P}konf-aksi {{ display: flex; justify-content: flex-end; gap: {T.SP_2}; flex-wrap: wrap; margin-top: {T.SP_3}; }}
.{P}k.{P}konfirmasi .koreksi-persetujuan-st {{ display: flex; gap: {T.SP_2}; align-items: center; margin-top: {T.SP_2};
  font: 700 {T.UKURAN_TEKS_CATATAN} {T.FONT_HEADLINE}; }}
.{P}tinjau-v2 .danger-zone-st {{ margin-top: {T.SP_4}; }}
@container app (max-width: 44rem) {{
  .{P}soal-t {{ grid-template-columns: 30px minmax(0, 1fr); }}
  .{P}konf-aksi .{P}t {{ flex: 1 1 auto; }}
}}
</style>"""

"""CSS halaman bahan TKA (`/tka/bahan`) dan tawaran Mini Class di dalamnya. Kelas ber-namespace `bm-`.

Dipakai bersama `tka_landing_style.GAYA_TKA` (dasar, tombol, bilah atas) di bawah `.tka-halaman`. Latar tiap bagian
selebar layar; lebar isinya `--tka-lebar` milik `tka_landing_style`, dan mulai layar 60rem kartunya berdampingan. Warna hanya lewat `design_tokens`.
"""
from __future__ import annotations

import design_tokens as T

_SISI = "max(20px,calc((100% - var(--tka-lebar))/2))"

GAYA_BAHAN = f"""
.bm-atas{{background:{T.AKSEN_MURID_AMBER};padding:8px {_SISI} 96px}}
.bm-atas h1{{margin-top:8px}}
.bm-jalur form{{margin:0}}
.bm-jalur{{position:relative;display:grid;grid-template-columns:repeat(3,1fr);margin-top:92px}}
.bm-jalur::before{{content:"";position:absolute;left:16%;right:16%;top:39px;border-top:6px dotted {T.TEKS_JUDUL};opacity:.35}}
.tka-halaman .bm-batu{{position:relative;display:grid;width:100%;margin:0;text-decoration:none;justify-items:center;gap:8px;border:0;background:none;padding:0;color:{T.TEKS_JUDUL};font:700 {T.TKA_UKURAN_RINCI}/1.3 {T.FONT_BODY}}}
.bm-batu b{{display:grid;place-items:center;text-align:center;width:84px;height:84px;border-radius:50%;background:{T.LATAR_KARTU};box-shadow:0 6px 0 {T.PG_AMBER_TEPI};font:800 {T.TKA_UKURAN_JUDUL_BAGIAN}/1 {T.FONT_HEADLINE}}}
.bm-batu b small{{display:block;font:600 13px/1.2 {T.FONT_BODY}}}
.bm-batu.bm-selesai b{{background:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH};box-shadow:0 6px 0 {T.AKSEN_TEAL_HOVER}}}
.bm-batu.bm-kini b{{background:{T.AKSEN_KORAL_TUA};color:{T.TEKS_PUTIH};box-shadow:0 6px 0 {T.TKA_TOMBOL_TEPI_KORAL};font-size:{T.TKA_UKURAN_SUBJUDUL};animation:bm-denyut 1.8s ease-in-out infinite}}
.tka-halaman .bm-batu img{{position:absolute;bottom:100px;width:92px;animation:bm-lompat 1.8s ease-in-out infinite}}
.bm-naik{{margin:-64px {_SISI} 0;position:relative}}
.bm-kartu{{background:{T.LATAR_KARTU};border-radius:26px;padding:20px 18px;box-shadow:0 10px 30px {T.LAPORAN_SIMBOL_TEAL}}}
.bm-deret{{margin-top:16px}}
.bm-deret p{{display:flex;justify-content:space-between;font-weight:700}}
.bm-titik{{display:flex;gap:3px;margin-top:8px}}
.bm-titik i{{flex:1;aspect-ratio:1;border-radius:50%;border:2.5px solid {T.AKSEN_MURID_KORAL};animation:bm-pop .4s backwards}}
.bm-titik i.bm-ya{{background:{T.AKSEN_TEAL_TUA};border-color:{T.AKSEN_TEAL_TUA}}}
.tka-halaman .bm-ket{{margin-top:12px;font-size:14px;color:{T.TEKS_VARIAN}}}
.tka-halaman .bm-nama{{margin-top:22px;font-weight:700}}
.bm-nama+.bm-jalur{{margin-top:12px}}
.bm-kartu .tka-tombol{{margin-top:18px}}

.bm-temani{{margin-top:44px;background:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH};padding:40px {_SISI} 46px}}
.bm-geser{{display:grid;grid-template-columns:1fr 1fr;margin-top:18px;padding:5px;border-radius:20px;background:{T.AKSEN_TEAL_HOVER}}}
.bm-geser button{{min-height:64px;border:0;border-radius:16px;background:none;color:{T.TEKS_PUTIH};font:700 {T.TKA_UKURAN_ANTAR}/1.25 {T.FONT_BODY}}}
.bm-geser small{{display:block;font-size:14px;font-weight:600}}
.bm-geser button[aria-pressed=true]{{background:{T.AKSEN_MURID_AMBER};color:{T.TEKS_JUDUL}}}
.bm-geser button:focus-visible,.bm-minggu button:focus-visible{{outline-color:{T.TEKS_PUTIH}}}
.bm-isi{{margin-top:22px;animation:tka-muncul .35s ease-out}}
.bm-kelas{{border-radius:24px;padding:10px;background:{T.TEKS_JUDUL}}}
.bm-papan{{position:relative;display:flex;align-items:center;min-height:168px;border-radius:16px;background:{T.LATAR_MURID};color:{T.TEKS_JUDUL};padding:14px 118px 14px 14px;overflow:hidden}}
.bm-papan svg{{display:block;width:100%;max-width:190px}}
.tka-halaman .bm-papan img{{position:absolute;right:4px;bottom:-6px;width:122px}}
.bm-label{{position:absolute;right:10px;top:8px;border-radius:8px;padding:2px 8px;background:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH};font-size:12px;font-weight:700}}
.bm-kursi{{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin-top:6px}}
.bm-kursi div{{position:relative;height:74px;border-radius:12px;overflow:hidden;display:grid;place-items:end center}}
.tka-halaman .bm-kursi img{{width:56px}}
.bm-kursi .bm-anak{{outline:3px solid {T.TEKS_PUTIH};outline-offset:-3px}}
.bm-kursi .bm-anak span{{position:absolute;top:5px;max-width:94%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;border-radius:8px;padding:0 7px;background:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH};font-size:12px;font-weight:700}}
.tka-halaman .bm-judul{{margin-top:16px;text-align:center;color:{T.TEKS_PUTIH};font:800 {T.TKA_UKURAN_SUBJUDUL}/1.3 {T.FONT_HEADLINE}}}
.bm-buku{{margin-top:20px;border-radius:24px;background:{T.LATAR_MURID};color:{T.TEKS_JUDUL};padding:18px}}
.bm-minggu{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}}
.bm-minggu div{{display:grid;gap:6px;justify-items:center;border-radius:16px;padding:8px 0 10px;background:{T.LATAR_KARTU};font-size:13px;font-weight:600}}
.bm-minggu button{{width:46px;height:46px;padding:0;border:2px solid {T.AKSEN_TEAL_TUA};border-radius:50%;background:none;color:{T.AKSEN_TEAL_TUA};font:800 18px/1 {T.FONT_HEADLINE}}}
.bm-minggu button.bm-lewat{{background:{T.ANAK_BAIK_LATAR}}}
.bm-minggu button[aria-pressed=true]{{background:{T.AKSEN_KORAL_TUA};border-color:{T.AKSEN_KORAL_TUA};color:{T.TEKS_PUTIH};transform:scale(1.1)}}
.bm-minggu button:focus-visible{{outline-color:{T.AKSEN_TEAL_TUA}}}
.bm-catat{{position:relative;margin-top:14px;min-height:112px;border-radius:18px 18px 18px 4px;background:{T.AKSEN_MURID_AMBER};padding:14px 92px 14px 16px}}
.bm-catat b{{display:block;margin-top:2px;font:800 {T.TKA_UKURAN_SUBJUDUL}/1.25 {T.FONT_HEADLINE}}}
.tka-halaman .bm-catat p{{margin-top:6px}}
.bm-catat small{{font-size:13px;font-weight:700}}
.tka-halaman .bm-catat img{{position:absolute;right:4px;bottom:0;width:86px}}
.bm-tiket{{position:relative;margin-top:20px;border-radius:24px;background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};padding:20px 18px 14px;text-align:center}}
.bm-tiket>b{{display:block;font:800 {T.TKA_UKURAN_ANGKA_TIKET}/1 {T.FONT_HEADLINE};letter-spacing:-.03em}}
.tka-halaman .bm-tiket>p{{margin-top:6px;color:{T.TEKS_JUDUL};font-weight:600}}
.bm-tiket .tka-tombol{{margin-top:16px}}
.tka-halaman .bm-tiket>p.bm-pil{{display:inline-block;margin-top:10px;padding:5px 16px;border-radius:20px;background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.bm-tiket summary{{min-height:44px;display:grid;place-items:center;font-weight:700;color:{T.AKSEN_TEAL_TUA};cursor:pointer;list-style:none}}
.bm-tiket summary::-webkit-details-marker{{display:none}}
.bm-tiket ul{{margin:0;padding:0 0 10px 20px;text-align:left;display:grid;gap:6px}}
.bm-sendiri{{border-radius:24px;background:{T.LATAR_MURID};color:{T.TEKS_JUDUL};padding:20px 18px;text-align:center}}
.tka-halaman .bm-sendiri img{{width:150px;margin:0 auto 8px}}
.tka-halaman .bm-sendiri p{{margin:6px 0 16px;color:{T.TEKS_JUDUL}}}

.bm-bahan{{padding:44px {_SISI}}}
.bm-ubin{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px}}
.tka-halaman .bm-ubin a{{position:relative;display:flex;flex-direction:column;justify-content:space-between;min-height:148px;border-radius:22px;padding:14px;color:{T.TEKS_JUDUL};font:800 {T.TKA_UKURAN_ANTAR}/1.2 {T.FONT_HEADLINE};text-decoration:none;transition:transform .15s}}
.bm-ubin a:active{{transform:scale(.97)}}
.bm-ubin img,.bm-ubin svg{{width:76px!important;height:76px;object-fit:contain;align-self:flex-end}}
.tka-halaman a.bm-panduan{{position:relative;display:flex;align-items:center;min-height:120px;margin-top:12px;border-radius:22px;background:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH};padding:16px 130px 16px 18px;text-decoration:none;font:800 {T.TKA_UKURAN_SUBJUDUL}/1.25 {T.FONT_HEADLINE};overflow:hidden}}
.tka-halaman .bm-panduan img{{position:absolute;right:10px;bottom:-8px;width:112px}}
@keyframes bm-denyut{{50%{{transform:scale(1.07)}}}}
@keyframes bm-lompat{{50%{{transform:translateY(-8px)}}}}
@keyframes bm-pop{{from{{transform:scale(0)}}}}
.tka-halaman .bm-panggil{{margin-top:20px}}
@media (min-width:60rem){{
.bm-atas{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,34rem);column-gap:4rem;align-items:center;padding-top:16px;padding-bottom:120px}}
.bm-atas .tka-atas{{grid-column:1/-1}}
.tka-halaman .bm-atas h1{{font-size:{T.TKA_UKURAN_ANGKA};line-height:1.08}}
.bm-kartu{{padding:28px 32px}}
.bm-kartu .tka-tombol{{max-width:22rem}}
#bm-hasil-isi{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 3rem}}
.tka-halaman a.bm-panduan{{margin-top:16px;padding-left:20px}}
.bm-temani{{padding-top:56px;padding-bottom:64px}}
.bm-geser{{max-width:34rem}}
.bm-isi[data-isi="guru"]{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:auto auto 1fr;gap:0 2rem;align-items:start}}
.bm-isi[data-isi="guru"]>:is(.bm-kelas,.bm-judul,.bm-tiket){{grid-column:1}}
.bm-isi[data-isi="guru"]>.bm-buku{{grid-column:2;grid-row:1/4;margin-top:0;padding:28px}}
.bm-sendiri{{max-width:34rem}}
.bm-ubin{{grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}}
.tka-halaman .bm-ubin a{{min-height:190px;padding:20px}}
.bm-bahan .bm-panggil{{max-width:22rem}}
}}
@media (prefers-reduced-motion:reduce){{.tka-halaman *,.tka-halaman *::before{{animation:none!important;transition:none!important}}}}
"""

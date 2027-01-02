"""CSS halaman Tryout TKA kelas 6: utamakan HP, target sentuh besar; mulai layar 60rem memakai dua kolom (`_LEBAR`). Semua kelas ber-namespace `tka-`.

Selektor diawali `.tka-tryout` supaya menang atas aturan elemen `GAYA_STITCH` tanpa bocor ke halaman lain.
Warna hanya lewat `design_tokens`.
"""
from __future__ import annotations

import design_tokens as T

_KERANGKA = f"""
.tka-tryout{{min-height:100vh;background:{T.LATAR_MURID};color:{T.TEKS_JUDUL};font:{T.UKURAN_BADAN_LAYAR}/{T.LINE_HEIGHT} {T.FONT_BODY};overflow-wrap:anywhere}}
.tka-tryout *{{box-sizing:border-box;min-width:0}}
.tka-tryout [hidden]{{display:none!important}}
.tka-tryout main{{max-width:40rem;margin:0 auto;padding:0 {T.SP_4} {T.SP_6}}}
.tka-tryout h1,.tka-tryout h2,.tka-tryout h3,.tka-tryout h4{{font-family:{T.FONT_HEADLINE};color:inherit;line-height:1.3;margin:0 0 {T.SP_3}}}
.tka-tryout h1{{font-size:{T.UKURAN_JUDUL_STITCH}}}
.tka-tryout h2{{font-size:{T.UKURAN_BAGIAN_STITCH}}}
.tka-tryout h3{{font-size:{T.UKURAN_BAGIAN_DEWASA}}}
.tka-tryout h4{{font-size:{T.UKURAN_TEKS_LABEL};margin:{T.SP_4} 0 {T.SP_1}}}
.tka-tryout p{{margin:0 0 {T.SP_3}}}
.tka-tryout :focus-visible{{outline:{T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN};outline-offset:2px}}
.tka-tryout h1:focus,.tka-tryout h2:focus{{outline:none}}
.tka-t-atas{{display:flex;justify-content:space-between;align-items:center;gap:{T.SP_3};max-width:40rem;margin:0 auto;padding:{T.SP_2} {T.SP_4};font-weight:700}}
.tka-tryout .tka-t-atas .tka-merek{{display:inline-flex;align-items:center;gap:{T.SP_2};min-height:{T.TARGET_SENTUH};color:{T.AKSEN_TEAL_TUA};font:800 {T.TKA_UKURAN_SUBJUDUL}/1.3 {T.FONT_HEADLINE};letter-spacing:-.02em;text-decoration:none}}
.tka-t-nama{{display:block}}
.tka-tryout .tka-t-atas small{{display:block;color:{T.TEKS_VARIAN};font:500 {T.UKURAN_TEKS_META}/1.3 {T.FONT_BODY};letter-spacing:0}}
.tka-t-atas-nomor{{white-space:nowrap}}
.tka-tryout .tka-t-kaki{{max-width:40rem;margin:0 auto;padding:0 {T.SP_4} {T.SP_6};color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_META}}}
.tka-tryout p.tka-t-pita{{margin:0 0 {T.SP_3};padding:{T.SP_2} {T.SP_4};background:{T.AKSEN_MURID_AMBER};text-align:center;font-weight:700;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-kartu{{background:{T.LATAR_KARTU};border:{T.TEBAL_GARIS} solid {T.ANAK_BORDER};border-radius:{T.RADIUS_KARTU_BESAR};padding:{T.SP_5} {T.SP_4};margin-bottom:{T.SP_4}}}
.tka-tryout p.tka-t-peringatan,.tka-tryout p.tka-t-tenang{{padding:{T.SP_3} {T.SP_4};border-radius:{T.RADIUS_SEDANG};background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-tryout p.tka-t-peringatan:empty,.tka-tryout p.tka-t-tenang:empty,.tka-tryout p.tka-t-lanjutan:empty,.tka-tryout p.tka-t-usai:empty,#tka-saran-pesan:empty,.tka-tryout .tka-t-puncak p#tka-jumlah-kosong:empty{{display:none}}
"""

_TOMBOL = f"""
.tka-tryout .tka-t-tombol{{display:inline-flex;align-items:center;justify-content:center;width:100%;min-height:{T.TINGGI_CTA};margin:0;padding:{T.SP_3} {T.SP_4};border:{T.TEBAL_FOKUS} solid {T.AKSEN_TEAL_TUA};border-radius:{T.RADIUS_SEDANG};background:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH};font:700 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE};text-align:center;text-decoration:none;cursor:pointer}}
.tka-tryout .tka-t-tombol:hover{{background:{T.AKSEN_TEAL_HOVER}}}
.tka-tryout .tka-t-kedua{{background:{T.LATAR_KARTU};color:{T.AKSEN_TEAL_TUA}}}
.tka-tryout .tka-t-kedua:hover{{background:{T.ANAK_AKSEN_LATAR}}}
.tka-tryout .tka-t-tombol:disabled{{background:{T.ANAK_NETRAL_LATAR};border-color:{T.ANAK_NETRAL_LATAR};color:{T.ANAK_TEKS_REDUP};cursor:not-allowed}}
.tka-t-aksi,.tka-t-nav{{display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:{T.SP_3}}}
.tka-t-nav{{position:sticky;bottom:0;margin:0 -{T.SP_4};padding:{T.SP_3} {T.SP_4} calc({T.SP_3} + env(safe-area-inset-bottom,0px));background:{T.LATAR_MURID};border-top:{T.TEBAL_GARIS} solid {T.ANAK_BORDER}}}
"""

_BAGIAN = f"""
.tka-t-buka-atas{{display:flex;justify-content:space-between;align-items:flex-end;gap:{T.SP_2};margin:{T.SP_3} 0 {T.SP_4}}}
.tka-tryout .tka-t-buka-atas h1{{margin:0 0 {T.SP_2}}}
.tka-tryout .tka-t-buka-atas p{{margin:0}}
.tka-tryout .tka-t-buka-atas img{{flex:none;width:7rem;height:auto}}
.tka-tryout p.tka-t-usai{{padding:{T.SP_3} {T.SP_4};border-radius:{T.RADIUS_KARTU};background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS};font-weight:700}}
.tka-tryout .tka-t-jejak{{display:grid;gap:{T.SP_3};list-style:none;margin:0 0 {T.SP_4};padding:0}}
.tka-tryout button.tka-t-jj{{display:flex;align-items:center;gap:{T.SP_3};width:100%;min-height:{T.TINGGI_CTA};margin:0;padding:{T.SP_3} {T.SP_4};border:{T.TEBAL_FOKUS} solid {T.ANAK_BORDER};border-bottom-width:5px;border-radius:{T.RADIUS_KARTU_BESAR};background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};font:700 {T.UKURAN_BADAN_LAYAR}/1.4 {T.FONT_BODY};text-align:left;cursor:pointer}}
.tka-tryout button.tka-t-jj.tka-t-jj-kini{{border-color:{T.AKSEN_TEAL_TUA}}}
.tka-tryout button.tka-t-jj:disabled{{border-bottom-width:{T.TEBAL_FOKUS};border-style:dashed;background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};cursor:not-allowed}}
.tka-tryout button.tka-t-jj-usai:disabled{{border-style:solid}}
.tka-t-jj-n{{flex:none;display:grid;place-items:center;width:{T.TINGGI_CTA};height:{T.TINGGI_CTA};border-radius:{T.RADIUS_BULAT};background:{T.ANAK_NETRAL_LATAR};font:800 {T.TKA_UKURAN_TANGGAL} {T.FONT_HEADLINE}}}
.tka-t-jj-kini .tka-t-jj-n{{background:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH}}}
.tka-t-jj-usai .tka-t-jj-n{{background:{T.AKSEN_MURID_AMBER};color:{T.TEKS_JUDUL}}}
.tka-t-jj b{{display:block}}
.tka-t-jj-ket{{display:block;color:{T.TEKS_VARIAN};font-weight:500;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout p.tka-t-siapkan{{margin:0;font-weight:600}}
.tka-tryout p.tka-t-ujian-ket{{margin:0;color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout .tka-t-tautan{{display:block;width:100%;min-height:{T.TINGGI_KONTROL};margin:{T.SP_2} 0 0;padding:{T.SP_3};border:0;background:none;color:{T.AKSEN_TEAL_TUA};font:700 {T.UKURAN_BADAN_LAYAR} {T.FONT_BODY};text-decoration:underline;text-underline-offset:3px;cursor:pointer}}
.tka-t-ruas{{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:{T.SP_1};margin-bottom:{T.SP_3}}}
.tka-t-ruas i{{height:12px;border-radius:{T.RADIUS_PIL};background:{T.ANAK_NETRAL_LATAR}}}
.tka-t-ruas i.tka-t-ruas-isi{{background:{T.AKSEN_TEAL_TUA}}}
.tka-t-ruas i.tka-t-ruas-kini{{box-shadow:0 0 0 {T.TEBAL_FOKUS} {T.TEKS_JUDUL}}}
"""

_SOAL = f"""
.tka-t-bilah{{display:flex;justify-content:space-between;align-items:center;gap:{T.SP_3};margin-bottom:{T.SP_3}}}
.tka-t-bilah div{{display:flex;flex-direction:column}}
.tka-t-bilah span{{color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout .tka-t-bilah .tka-t-tombol{{width:auto;min-height:{T.TARGET_SENTUH};padding:0 {T.SP_4};white-space:nowrap}}
.tka-tryout p.tka-t-tanya{{font-size:{T.UKURAN_SOAL};font-weight:{T.BOBOT_SOAL};line-height:{T.LINE_HEIGHT_SOAL};white-space:pre-line}}
.tka-t-gambar svg{{display:block;width:100%;max-width:26rem;height:auto;margin:0 auto {T.SP_4}}}
.tka-tryout fieldset{{border:0;margin:0 0 {T.SP_3};padding:0}}
.tka-tryout legend{{padding:0;margin-bottom:{T.SP_2};font-size:{T.UKURAN_TEKS_LABEL};color:{T.TEKS_VARIAN}}}
.tka-tryout p.tka-t-petunjuk{{font-size:{T.UKURAN_TEKS_LABEL};color:{T.TEKS_VARIAN}}}
.tka-tryout label.tka-t-opsi,.tka-tryout label.tka-t-ragu{{display:flex;align-items:center;gap:{T.SP_3};min-height:{T.TARGET_SENTUH};margin:0 0 {T.SP_2};padding:{T.SP_3};font-size:{T.UKURAN_BADAN_LAYAR};cursor:pointer}}
.tka-tryout label.tka-t-opsi{{min-height:{T.TINGGI_CTA};border:{T.TEBAL_GARIS} solid {T.BORDER_KONTROL};border-radius:{T.RADIUS_SEDANG};background:{T.LATAR_KARTU}}}
.tka-tryout label.tka-t-opsi:has(:checked){{border-color:{T.AKSEN_TEAL_TUA};background:{T.ANAK_AKSEN_LATAR};box-shadow:inset 0 0 0 1px {T.AKSEN_TEAL_TUA}}}
.tka-tryout label.tka-t-opsi input,.tka-tryout label.tka-t-ragu input{{width:22px;height:22px;min-height:0;margin:0;flex:none;accent-color:{T.AKSEN_TEAL_TUA}}}
.tka-tryout fieldset.tka-t-nyata{{display:grid;grid-template-columns:1fr 1fr;column-gap:{T.SP_2};border-top:{T.TEBAL_GARIS} solid {T.ANAK_BORDER};padding-top:{T.SP_3}}}
.tka-tryout fieldset.tka-t-nyata legend{{float:left;grid-column:1/-1;width:100%;font-size:{T.UKURAN_BADAN_LAYAR};font-weight:600;color:{T.TEKS_JUDUL}}}
.tka-tryout label.tka-t-ragu{{margin:0;padding-left:0}}
.tka-tryout p.tka-t-ragu-ket{{margin:0;padding-left:calc(22px + {T.SP_3});color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout input{{scroll-margin-bottom:{T.SP_8};scroll-margin-top:{T.SP_8}}}
.tka-tryout .tka-t-lekat{{position:sticky;top:0;z-index:2;margin-inline:-{T.SP_4};padding:{T.SP_2} {T.SP_4};background:{T.LATAR_MURID};border-bottom:{T.TEBAL_GARIS} solid {T.ANAK_BORDER}}}
.tka-badan:has(.tka-tryout [data-layar="muat"]:not([hidden])) .banner-offline-st{{display:none}}
"""

_BACAAN = f"""
.tka-tryout .tka-t-bacaan{{padding:{T.SP_4}}}
.tka-tryout p.tka-t-bacaan-ket{{margin:0 0 {T.SP_1};color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL};font-weight:700}}
.tka-tryout .tka-t-bacaan h3{{margin:0}}
.tka-tryout .tka-t-bacaan .tka-t-bacaan-lipat{{margin:0;padding:{T.SP_2} 0;text-align:left}}
.tka-t-bacaan.tka-t-terlipat .tka-t-bacaan-isi{{display:none}}
.tka-tryout .tka-t-bacaan-isi p,.tka-tryout .tka-t-bacaan-lipatan p{{font-size:{T.TKA_UKURAN_ANTAR};line-height:{T.LINE_HEIGHT};margin:0 0 {T.SP_3}}}
.tka-tryout p.tka-t-bait{{white-space:pre-line}}
.tka-tryout .tka-t-bacaan-lipatan{{margin-bottom:{T.SP_3};border-block:{T.TEBAL_GARIS} solid {T.ANAK_BORDER}}}
.tka-t-bacaan-lipatan summary{{min-height:{T.TARGET_SENTUH};padding:{T.SP_3} 0;font-weight:700;color:{T.AKSEN_TEAL_TUA};cursor:pointer}}
.tka-tryout .tka-t-sisi-soal{{display:contents}}
"""

_DAFTAR = f"""
.tka-t-legenda{{display:flex;flex-wrap:wrap;gap:{T.SP_2};list-style:none;margin:0 0 {T.SP_4};padding:0;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-legenda li{{padding:{T.SP_1} {T.SP_3};border:{T.TEBAL_GARIS} solid {T.BORDER_KONTROL};border-radius:{T.RADIUS_KECIL}}}
.tka-t-legenda .tka-t-l-terisi,.tka-tryout button.tka-t-nomor.tka-t-terisi{{background:{T.AKSEN_TEAL_TUA};border-color:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH}}}
.tka-t-legenda .tka-t-l-separuh,.tka-tryout button.tka-t-nomor.tka-t-separuh{{background:{T.ANAK_AKSEN_LATAR};border:{T.TEBAL_FOKUS} dashed {T.AKSEN_TEAL_TUA}}}
.tka-t-legenda .tka-t-l-ragu,.tka-tryout button.tka-t-nomor.tka-t-diragukan{{background:{T.AKSEN_MURID_AMBER};border-color:{T.ANAK_PERHATIAN_TEKS};color:{T.TEKS_JUDUL}}}
.tka-t-kisi{{display:grid;grid-template-columns:repeat(auto-fill,minmax({T.TINGGI_KONTROL},1fr));gap:{T.SP_2};list-style:none;margin:0 0 {T.SP_4};padding:0}}
.tka-tryout button.tka-t-nomor{{width:100%;min-height:{T.TINGGI_KONTROL};margin:0;padding:0;border:{T.TEBAL_GARIS} solid {T.BORDER_KONTROL};border-radius:{T.RADIUS_KECIL};background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};font:700 {T.UKURAN_BADAN_LAYAR} {T.FONT_BODY};cursor:pointer}}
.tka-tryout button.tka-t-diragukan::after{{content:" ?"}}
.tka-tryout button[aria-current="step"]{{box-shadow:0 0 0 3px {T.TEKS_JUDUL}}}
"""

_LEBAR = f"""
.tka-tryout .tka-t-samping{{display:none}}
@media(min-width:60rem){{
.tka-tryout main,.tka-t-atas,.tka-tryout .tka-t-kaki{{max-width:70rem}}
.tka-tryout main>section:is([data-layar="daftar"],[data-layar="yakin"],[data-layar="muat"]){{max-width:40rem;margin-inline:auto}}
.tka-tryout .tka-t-buka-atas{{margin:{T.SP_5} 0 {T.SP_5}}}
.tka-tryout .tka-t-buka-atas h1{{font-size:{T.TKA_UKURAN_ANGKA};line-height:1.1}}
.tka-tryout .tka-t-buka-atas p{{font-size:{T.TKA_UKURAN_SOAL}}}
.tka-tryout .tka-t-buka-atas img{{width:9.5rem}}
.tka-tryout .tka-t-jejak{{grid-template-columns:repeat(3,minmax(0,1fr));gap:{T.SP_4};margin-bottom:{T.SP_5}}}
.tka-tryout button.tka-t-jj{{height:100%;padding:{T.SP_5} {T.SP_4}}}
.tka-tryout [data-layar="buka"]>:is(.tka-t-tombol,.tka-t-tautan){{max-width:22rem}}
.tka-tryout [data-layar="kerja"]{{display:grid;grid-template-columns:minmax(0,1fr) 21rem;gap:{T.SP_6};align-items:start;padding-top:{T.SP_4}}}
.tka-tryout .tka-t-samping{{display:block;position:sticky;top:{T.SP_4};margin:0;padding:{T.SP_5}}}
.tka-t-samping .tka-t-kisi{{grid-template-columns:repeat(5,minmax(0,1fr))}}
.tka-tryout .tka-t-bilah #tka-buka-daftar{{display:none}}
.tka-tryout [data-layar="kerja"] .tka-t-kartu{{padding:{T.SP_5} {T.SP_6}}}
.tka-tryout .tka-t-nav{{margin:0;padding:{T.SP_3} 0;border:0}}
.tka-tryout [data-layar="hasil"]{{display:grid;grid-template-columns:25rem minmax(0,1fr);gap:{T.SP_6};align-items:start;padding-top:{T.SP_4}}}
.tka-tryout .tka-t-puncak{{margin:0 0 {T.SP_4};border-radius:{T.RADIUS_KARTU_BESAR}}}
.tka-tryout .tka-t-lekat{{margin-inline:0;padding-inline:0}}
.tka-tryout.tka-t-berbacaan [data-layar="kerja"]{{grid-template-columns:minmax(0,1fr)}}
.tka-tryout.tka-t-berbacaan .tka-t-samping{{display:none}}
.tka-tryout.tka-t-berbacaan .tka-t-bilah #tka-buka-daftar{{display:inline-flex}}
.tka-tryout .tka-t-belah{{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:{T.SP_5};align-items:start}}
.tka-tryout .tka-t-sisi-soal{{display:block}}
.tka-tryout .tka-t-bacaan{{position:sticky;top:{T.SP_8};display:flex;flex-direction:column;max-height:calc(100vh - {T.SP_8} - {T.SP_6});margin:0}}
.tka-tryout .tka-t-bacaan .tka-t-bacaan-lipat{{display:none}}
.tka-tryout .tka-t-bacaan .tka-t-bacaan-isi{{display:block;min-height:0;overflow:auto;margin-top:{T.SP_3}}}
}}
@media(min-width:75rem){{
.tka-tryout.tka-t-berbacaan main,.tka-t-berbacaan .tka-t-atas,.tka-t-berbacaan .tka-t-kaki{{max-width:80rem}}
.tka-tryout.tka-t-berbacaan [data-layar="kerja"]{{grid-template-columns:minmax(0,1fr) 16rem}}
.tka-tryout.tka-t-berbacaan .tka-t-samping{{display:block}}
.tka-tryout.tka-t-berbacaan [data-layar="kerja"] .tka-t-samping{{padding-inline:{T.SP_4}}}
.tka-tryout.tka-t-berbacaan .tka-t-samping .tka-t-kisi{{grid-template-columns:repeat(4,minmax(0,1fr))}}
.tka-tryout.tka-t-berbacaan .tka-t-bilah #tka-buka-daftar{{display:none}}
}}
"""

_HASIL = f"""
.tka-t-puncak{{margin:0 -{T.SP_4} {T.SP_4};padding:{T.SP_4} {T.SP_4} {T.SP_5};background:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH};text-align:center}}
.tka-tryout .tka-t-puncak img{{display:block;width:8.5rem;height:auto;margin:0 auto {T.SP_1}}}
.tka-tryout p.tka-t-skor{{margin:0;font:800 {T.TKA_UKURAN_SKOR}/1.1 {T.FONT_HEADLINE}}}
.tka-t-skor strong{{font:inherit}}
.tka-tryout .tka-t-puncak h2{{margin:{T.SP_2} 0 0;color:{T.TEKS_DI_NAVY_REDUP}}}
.tka-tryout .tka-t-puncak p#tka-jumlah-kosong{{margin:{T.SP_2} 0 0;color:{T.TEKS_DI_NAVY_REDUP}}}
.tka-t-kira{{margin-top:{T.SP_4};padding-top:{T.SP_3};border-top:{T.TEBAL_GARIS} solid {T.TEKS_DI_NAVY_REDUP}}}
.tka-tryout .tka-t-kira p{{margin:0;color:{T.TEKS_DI_NAVY_REDUP};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout .tka-t-kira p.tka-t-kira-judul{{color:{T.TEKS_PUTIH};font-weight:700}}
.tka-tryout .tka-t-kira p.tka-t-kira-rentang{{color:{T.TEKS_PUTIH};font:800 {T.UKURAN_JUDUL_STITCH}/1.3 {T.FONT_HEADLINE}}}
.tka-tryout .tka-t-kira p.tka-t-kira-rentang:empty{{display:none}}
.tka-tryout .tka-t-kira p.tka-t-kira-banding{{margin-top:{T.SP_2}}}
.tka-tryout .tka-t-kira .tka-t-isi-kosong{{margin:{T.SP_3} 0}}
.tka-t-saran-kotak{{margin-bottom:{T.SP_4};padding:{T.SP_4};border-radius:{T.RADIUS_KARTU_BESAR};background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-tryout .tka-t-saran-kotak p{{margin:0}}
.tka-tryout .tka-t-saran-kotak h3{{margin:0 0 {T.SP_2};font-size:{T.TKA_UKURAN_TANGGAL}}}
.tka-tryout .tka-t-saran-kotak p.tka-t-urutan-judul{{margin-top:{T.SP_2};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout .tka-t-saran{{margin:0;padding-left:{T.SP_5};font-weight:600}}
.tka-t-saran li{{margin-top:{T.SP_2}}}
.tka-t-saran span,.tka-t-saran small{{display:block}}
.tka-t-saran small{{font-weight:500;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-batang + .tka-t-batang{{margin-top:{T.SP_3}}}
.tka-t-baris{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:0 {T.SP_3};font-weight:600}}
.tka-t-baris span:last-child{{margin-left:auto;text-align:right}}
.tka-t-rel{{height:16px;margin-top:{T.SP_1};border-radius:{T.RADIUS_KECIL};background:{T.ANAK_NETRAL_LATAR};overflow:hidden}}
.tka-t-rel i{{display:block;height:100%;background:{T.AKSEN_TEAL_TUA}}}
.tka-t-rel i.tka-t-disarankan{{background:{T.AKSEN_MURID_KORAL}}}
.tka-tryout .tka-t-ajakan{{margin-bottom:{T.SP_6};padding:{T.SP_5} {T.SP_4};border-radius:{T.RADIUS_KARTU_BESAR};background:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH}}}
.tka-tryout .tka-t-ajakan p{{color:{T.TEKS_DI_NAVY_REDUP}}}
.tka-tryout .tka-t-tombol.tka-t-koral{{border-color:{T.AKSEN_KORAL_TUA};border-bottom:5px solid {T.TKA_TOMBOL_TEPI_KORAL};background:{T.AKSEN_KORAL_TUA};color:{T.TEKS_PUTIH}}}
.tka-tryout .tka-t-tombol.tka-t-koral:hover{{border-color:{T.AKSEN_KORAL_HOVER};border-bottom-color:{T.TKA_TOMBOL_TEPI_KORAL};background:{T.AKSEN_KORAL_HOVER}}}
.tka-tryout .tka-t-kisi-hasil{{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:{T.SP_2};list-style:none;margin:0 0 {T.SP_3};padding:0}}
.tka-tryout button.tka-t-h{{position:relative;width:100%;min-height:{T.TINGGI_KONTROL};margin:0;padding:0;border:{T.TEBAL_FOKUS} solid transparent;border-radius:{T.RADIUS_SEDANG};font:700 {T.UKURAN_BADAN_LAYAR} {T.FONT_BODY};cursor:pointer}}
.tka-tryout .tka-t-h.tka-t-h-benar{{background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-tryout .tka-t-h.tka-t-h-keliru{{background:{T.ANAK_PERHATIAN_LATAR};border:{T.TEBAL_FOKUS} solid {T.ANAK_PERHATIAN_BORDER};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-tryout .tka-t-h.tka-t-h-kosong{{background:{T.LATAR_KARTU};border:{T.TEBAL_GARIS} solid {T.BORDER_KONTROL};color:{T.TEKS_JUDUL}}}
.tka-tryout .tka-t-h.tka-t-h-separuh{{background:{T.LATAR_KARTU};border:{T.TEBAL_FOKUS} dashed {T.BORDER_KONTROL};color:{T.TEKS_JUDUL}}}
.tka-tryout button.tka-t-h::after{{position:absolute;top:2px;right:4px;font-size:{T.UKURAN_TEKS_META};line-height:1}}
.tka-tryout button.tka-t-h-benar::after{{content:"✓"}}
.tka-tryout button.tka-t-h-keliru::after{{content:"!"}}
.tka-tryout button.tka-t-h-kosong::after{{content:"–"}}
.tka-tryout button.tka-t-h-separuh::after{{content:"…"}}
.tka-tryout button.tka-t-h[aria-pressed="true"]{{background:{T.TEKS_JUDUL};border-color:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH}}}
.tka-t-bahas-kartu{{margin-bottom:{T.SP_4};padding:{T.SP_4};background:{T.LATAR_KARTU};border:{T.TEBAL_GARIS} solid {T.ANAK_BORDER};border-radius:{T.RADIUS_KARTU_BESAR};scroll-margin-top:{T.SP_3}}}
.tka-t-kepala{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:{T.SP_2};margin-bottom:{T.SP_2}}}
.tka-tryout .tka-t-kepala h4{{margin:0;font-size:{T.TKA_UKURAN_TANGGAL}}}
.tka-tryout .tka-t-kepala h4:focus{{outline:none}}
.tka-t-tanda{{padding:{T.SP_1} {T.SP_3};border-radius:{T.RADIUS_PIL};font-size:{T.UKURAN_TEKS_LABEL};background:{T.ANAK_NETRAL_LATAR};color:{T.ANAK_NETRAL_TEKS}}}
.tka-t-tanda.tka-t-benar{{background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-t-tanda.tka-t-keliru{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-t-tanda.tka-t-tadi-ragu{{background:{T.AKSEN_MURID_AMBER};color:{T.TEKS_JUDUL}}}
.tka-t-tandaan{{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:{T.SP_2}}}
.tka-tryout p.tka-t-redup{{color:{T.TEKS_VARIAN};white-space:pre-line}}
.tka-tryout .tka-t-bahas-kartu .tka-t-gambar svg{{max-width:15rem;margin-bottom:{T.SP_3}}}
.tka-t-banding{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:{T.SP_2}}}
.tka-t-banding.tka-t-satu,.tka-t-banding.tka-t-tumpuk{{grid-template-columns:minmax(0,1fr)}}
.tka-t-banding div{{padding:{T.SP_2} {T.SP_3};border-radius:{T.RADIUS_KARTU}}}
.tka-t-banding span{{display:block;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-banding b{{display:block;font:800 {T.TKA_UKURAN_HITUNG}/1.3 {T.FONT_HEADLINE}}}
.tka-t-jawabanmu{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-t-yang-tepat{{background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-tryout .tka-t-bahas-kartu h5{{margin:{T.SP_4} 0 0;font:700 {T.UKURAN_BADAN_LAYAR} {T.FONT_HEADLINE}}}
.tka-tryout .tka-t-yang-keliru{{margin-top:{T.SP_2};padding:{T.SP_2} {T.SP_3};border:{T.TEBAL_GARIS} solid {T.ANAK_PERHATIAN_BORDER};border-radius:{T.RADIUS_KARTU}}}
.tka-tryout .tka-t-yang-keliru h5{{margin:0;font-size:{T.UKURAN_TEKS_LABEL};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-t-yang-keliru ul{{list-style:none;margin:0;padding:0}}
.tka-t-yang-keliru li{{padding:{T.SP_1} 0}}
.tka-t-yang-keliru li + li{{border-top:{T.TEBAL_GARIS} solid {T.ANAK_BORDER}}}
.tka-t-yang-keliru span{{display:block;color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-yang-keliru span.tka-t-keliru-opsi{{color:{T.TEKS_JUDUL};font-weight:700}}
.tka-t-yang-keliru b{{display:block;font-size:{T.TKA_UKURAN_HITUNG};line-height:1.4}}
.tka-tryout .tka-t-cara,.tka-tryout .tka-t-cek{{list-style:none;margin:0 0 {T.SP_4};padding:0}}
.tka-t-cara li{{padding:{T.SP_2} 0;border-bottom:{T.TEBAL_GARIS} solid {T.ANAK_BORDER}}}
.tka-t-cara li:last-child{{border-bottom:0}}
.tka-t-cara span{{display:block;color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-cara b{{display:block;font-size:{T.TKA_UKURAN_HITUNG};line-height:1.4}}
.tka-t-cara li:last-child b{{color:{T.AKSEN_TEAL_TUA}}}
.tka-t-cek li{{display:flex;justify-content:space-between;align-items:center;gap:{T.SP_3};padding:{T.SP_2} 0;border-bottom:{T.TEBAL_GARIS} solid {T.ANAK_BORDER}}}
.tka-t-cek li:last-child{{border-bottom:0}}
.tka-t-cek b,.tka-t-cek span,.tka-t-cek small{{display:block}}
.tka-t-cek span{{color:{T.TEKS_VARIAN}}}
.tka-t-cek small{{color:{T.ANAK_PERHATIAN_TEKS};font-size:{T.UKURAN_TEKS_LABEL};font-weight:700}}
.tka-t-cek em{{flex:none;padding:{T.SP_1} {T.SP_3};border-radius:{T.RADIUS_PIL};font-style:normal;font-weight:700;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-cek em.tka-t-benar{{background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-t-cek em.tka-t-keliru{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-tryout p.tka-t-langkah{{white-space:pre-line}}
.tka-tryout p.tka-t-hati{{margin:{T.SP_3} 0;color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout .tka-t-bahas-kartu .tka-t-tombol{{gap:{T.SP_2};min-height:{T.TINGGI_KONTROL}}}
@media(max-width:374px){{.tka-tryout p.tka-t-skor{{font-size:{T.TKA_UKURAN_ANGKA}}}.tka-tryout .tka-t-cara b,.tka-tryout .tka-t-banding b,.tka-tryout .tka-t-yang-keliru b{{font-size:{T.TKA_UKURAN_SOAL}}}}}
@media(prefers-reduced-motion:reduce){{.tka-tryout *{{transition:none!important;animation:none!important;scroll-behavior:auto!important}}}}
"""

GAYA_TRYOUT = _KERANGKA + _TOMBOL + _BAGIAN + _SOAL + _DAFTAR + _HASIL + _BACAAN + _LEBAR

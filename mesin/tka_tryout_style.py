"""CSS halaman Tryout TKA kelas 6: utamakan HP, target sentuh besar. Semua kelas ber-namespace `tka-`.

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
.tka-tryout .tka-t-atas .tka-merek{{display:inline-flex;align-items:center;gap:{T.SP_2};min-height:{T.TARGET_SENTUH};color:{T.AKSEN_TEAL_TUA};font:800 {T.TKA_UKURAN_MEREK}/1.4 {T.FONT_HEADLINE};letter-spacing:-.04em;text-decoration:none}}
.tka-tryout p.tka-t-pita{{margin:0 0 {T.SP_3};padding:{T.SP_2} {T.SP_4};background:{T.AKSEN_MURID_AMBER};text-align:center;font-weight:700;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-kartu{{background:{T.LATAR_KARTU};border:{T.TEBAL_GARIS} solid {T.ANAK_BORDER};border-radius:{T.RADIUS_KARTU_BESAR};padding:{T.SP_5} {T.SP_4};margin-bottom:{T.SP_4}}}
.tka-tryout p.tka-t-peringatan,.tka-tryout p.tka-t-tenang{{padding:{T.SP_3} {T.SP_4};border-radius:{T.RADIUS_SEDANG};background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-tryout p.tka-t-peringatan:empty,.tka-tryout p.tka-t-tenang:empty,.tka-tryout p.tka-t-lanjutan:empty,#tka-saran-pesan:empty,#tka-jumlah-kosong:empty{{display:none}}
.tka-t-fakta{{padding-left:{T.SP_5};margin:0 0 {T.SP_4};font-weight:600}}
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

_SOAL = f"""
.tka-t-bilah{{display:flex;justify-content:space-between;align-items:center;gap:{T.SP_3};margin-bottom:{T.SP_3}}}
.tka-t-bilah div{{display:flex;flex-direction:column}}
.tka-t-bilah span{{color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout .tka-t-bilah .tka-t-tombol{{width:auto;min-height:{T.TARGET_SENTUH}}}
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
.tka-tryout input{{scroll-margin-bottom:{T.SP_8}}}
"""

_HASIL = f"""
.tka-t-legenda{{display:flex;flex-wrap:wrap;gap:{T.SP_2};list-style:none;margin:0 0 {T.SP_4};padding:0;font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-legenda li{{padding:{T.SP_1} {T.SP_3};border:{T.TEBAL_GARIS} solid {T.BORDER_KONTROL};border-radius:{T.RADIUS_KECIL}}}
.tka-t-legenda .tka-t-l-terisi,.tka-tryout button.tka-t-nomor.tka-t-terisi{{background:{T.AKSEN_TEAL_TUA};border-color:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH}}}
.tka-t-legenda .tka-t-l-separuh,.tka-tryout button.tka-t-nomor.tka-t-separuh{{background:{T.ANAK_AKSEN_LATAR};border:{T.TEBAL_FOKUS} dashed {T.AKSEN_TEAL_TUA}}}
.tka-t-legenda .tka-t-l-ragu,.tka-tryout button.tka-t-nomor.tka-t-diragukan{{background:{T.AKSEN_MURID_AMBER};border-color:{T.ANAK_PERHATIAN_TEKS};color:{T.TEKS_JUDUL}}}
.tka-t-kisi{{display:grid;grid-template-columns:repeat(auto-fill,minmax({T.TINGGI_KONTROL},1fr));gap:{T.SP_2};list-style:none;margin:0 0 {T.SP_4};padding:0}}
.tka-tryout button.tka-t-nomor{{width:100%;min-height:{T.TINGGI_KONTROL};margin:0;padding:0;border:{T.TEBAL_GARIS} solid {T.BORDER_KONTROL};border-radius:{T.RADIUS_KECIL};background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};font:700 {T.UKURAN_BADAN_LAYAR} {T.FONT_BODY};cursor:pointer}}
.tka-tryout button.tka-t-diragukan::after{{content:" ?"}}
.tka-tryout button[aria-current="step"]{{box-shadow:0 0 0 3px {T.TEKS_JUDUL}}}
.tka-tryout p.tka-t-skor{{font-size:{T.UKURAN_BAGIAN_STITCH}}}
.tka-t-skor strong{{font:800 {T.TKA_UKURAN_ANGKA}/1.1 {T.FONT_HEADLINE};color:{T.AKSEN_TEAL_TUA}}}
.tka-t-batang{{margin-top:{T.SP_3}}}
.tka-t-baris{{display:flex;justify-content:space-between;gap:{T.SP_3}}}
.tka-t-rel{{height:16px;margin-top:{T.SP_1};border-radius:{T.RADIUS_KECIL};background:{T.ANAK_NETRAL_LATAR};overflow:hidden}}
.tka-t-rel i{{display:block;height:100%;background:{T.AKSEN_TEAL_TUA}}}
.tka-t-saran{{padding-left:{T.SP_5};margin:0 0 {T.SP_3}}}
.tka-t-saran li{{margin-bottom:{T.SP_2}}}
.tka-t-saran span{{display:block;color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-tryout p.tka-t-hati{{margin:{T.SP_3} 0 0;color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL}}}
.tka-t-bahas details{{margin-bottom:{T.SP_2};background:{T.LATAR_KARTU};border:{T.TEBAL_GARIS} solid {T.ANAK_BORDER};border-radius:{T.RADIUS_KARTU}}}
.tka-t-bahas summary{{display:flex;justify-content:space-between;align-items:center;gap:{T.SP_3};min-height:{T.TINGGI_CTA};padding:{T.SP_2} {T.SP_4};font-weight:700;cursor:pointer}}
.tka-t-tanda{{padding:{T.SP_1} {T.SP_3};border-radius:{T.RADIUS_PIL};font-size:{T.UKURAN_TEKS_LABEL};background:{T.ANAK_NETRAL_LATAR};color:{T.ANAK_NETRAL_TEKS}}}
.tka-t-tanda.tka-t-benar{{background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-t-tanda.tka-t-keliru{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-t-tanda.tka-t-tadi-ragu{{background:{T.AKSEN_MURID_AMBER};color:{T.TEKS_JUDUL}}}
.tka-t-tandaan{{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:{T.SP_2}}}
.tka-t-bahas summary>span:first-child{{white-space:nowrap}}
.tka-t-isi{{padding:0 {T.SP_4} {T.SP_3}}}
.tka-t-isi ul{{margin:0 0 {T.SP_2};padding-left:{T.SP_5}}}
.tka-t-rincian small{{display:block;color:{T.TEKS_VARIAN};font-size:{T.UKURAN_TEKS_LABEL};margin-bottom:{T.SP_2}}}
.tka-tryout p.tka-t-langkah{{white-space:pre-line}}
.tka-t-ajakan{{margin-bottom:{T.SP_4}}}
.tka-tryout .tka-t-ajakan p{{margin:{T.SP_2} 0 0;font-size:{T.UKURAN_TEKS_LABEL};color:{T.TEKS_VARIAN}}}
@media(prefers-reduced-motion:reduce){{.tka-tryout *{{transition:none!important;animation:none!important;scroll-behavior:auto!important}}}}
"""

GAYA_TRYOUT = _KERANGKA + _TOMBOL + _SOAL + _HASIL

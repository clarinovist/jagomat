"""CSS landing `/tka` (desain disetujui Pemilik 30 Des 2026). Semua kelas ber-namespace `tka-`.

Disisipkan setelah `GAYA_STITCH`; selektor diawali `.tka-halaman` supaya tidak bocor ke halaman lain
dan menang atas aturan elemen bawaan. Warna hanya lewat `design_tokens`.
"""
from __future__ import annotations

import design_tokens as T

_SISI = "max(20px,5vw,calc((100vw - 1200px)/2))"

_DASAR = f"""
.tka-halaman{{background:{T.LATAR_MURID};color:{T.TEKS_JUDUL};font:16px/1.6 {T.FONT_BODY};overflow-x:clip;color-scheme:light}}
.tka-halaman *{{box-sizing:border-box;min-width:0}}
.tka-halaman h1,.tka-halaman h2,.tka-halaman h3{{font-family:{T.FONT_HEADLINE};font-weight:800;letter-spacing:-.02em;line-height:1.1;margin:0;color:inherit;text-wrap:balance}}
.tka-halaman h1{{font-size:clamp(36px,4.6vw,58px);line-height:1.05}}
.tka-halaman h2{{font-size:clamp(28px,3.4vw,42px)}}
.tka-halaman h3{{font-size:{T.TKA_UKURAN_SUBJUDUL};line-height:1.3;letter-spacing:-.01em}}
.tka-halaman p{{margin:0}}
.tka-halaman img{{max-width:100%;display:block}}
.tka-halaman a{{color:{T.AKSEN_TEAL_TUA}}}
.tka-halaman :focus-visible{{outline:{T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN};outline-offset:3px;border-radius:6px}}
.tka-pita{{padding:clamp(56px,7vw,104px) {_SISI}}}
.tka-antar{{font-size:{T.TKA_UKURAN_ANTAR};color:{T.TEKS_VARIAN};max-width:60ch}}
.tka-halaman p.tka-antar{{margin-top:16px}}
.tka-halaman .tka-tombol{{display:inline-flex;align-items:center;justify-content:center;min-height:54px;padding:12px 26px;border:0;border-radius:{T.RADIUS_SEDANG};background:{T.AKSEN_KORAL_TUA};color:{T.TEKS_PUTIH};font:700 {T.TKA_UKURAN_ANTAR}/1.25 {T.FONT_HEADLINE};text-decoration:none;text-align:center;cursor:pointer;transition:background {T.DURASI_CEPAT}}}
.tka-halaman .tka-tombol:hover{{background:{T.AKSEN_KORAL_HOVER}}}
.tka-halaman p.tka-kecil{{font-size:14px;color:{T.TEKS_VARIAN};margin-top:12px}}
"""

_PEMBUKA = f"""
.tka-atas{{position:absolute;inset:0 0 auto;display:flex;justify-content:space-between;align-items:center;padding:20px {_SISI};z-index:2}}
.tka-halaman .tka-atas .tka-merek{{display:inline-flex;align-items:center;gap:{T.SP_2};min-height:{T.TARGET_SENTUH};color:{T.AKSEN_TEAL_TUA};font:800 {T.TKA_UKURAN_MEREK}/1.4 {T.FONT_HEADLINE};letter-spacing:-.04em;text-decoration:none}}
.tka-halaman .tka-atas a:last-child{{color:{T.TEKS_JUDUL};font-weight:600;min-height:{T.TARGET_SENTUH};display:inline-flex;align-items:center;text-decoration:none}}
.tka-halaman .tka-atas a:last-child:hover{{text-decoration:underline}}
.tka-buka{{position:relative;display:grid;grid-template-columns:minmax(0,1.02fr) minmax(0,1fr);min-height:720px}}
.tka-kata{{padding:128px clamp(24px,4vw,64px) 72px {_SISI};align-self:center}}
.tka-halaman p.tka-sapa{{font:700 clamp(20px,1.9vw,24px)/1.4 {T.FONT_HEADLINE};letter-spacing:-.01em;margin-top:22px;max-width:30ch}}
.tka-halaman p.tka-lanjutan{{font-size:{T.TKA_UKURAN_ANTAR};color:{T.TEKS_VARIAN};max-width:46ch;margin:14px 0 30px}}
.tka-coba{{background:{T.AKSEN_MURID_AMBER};padding:108px {_SISI} 64px clamp(24px,7vw,120px);display:flex;align-items:center;position:relative}}
.tka-wadah-kuis{{position:relative;width:100%;max-width:560px}}
.tka-lembar{{position:relative;background:{T.LATAR_KARTU};border-radius:{T.RADIUS_KARTU_BESAR};padding:26px 26px 24px;width:100%;max-width:480px;min-height:470px;display:flex;flex-direction:column;z-index:1}}
.tka-halaman img.tka-maskot{{position:absolute;width:156px;height:auto;left:-122px;bottom:-22px;z-index:2;pointer-events:none}}
"""

_KUIS = f"""
.tka-kepala{{display:flex;justify-content:space-between;gap:12px;align-items:center;font-size:14px;color:{T.TEKS_VARIAN};margin-bottom:14px}}
.tka-titik{{display:flex;gap:6px}}
.tka-titik i{{width:26px;height:6px;border-radius:9px;background:{T.ANAK_BORDER}}}
.tka-titik i.tka-isi{{background:{T.AKSEN_TEAL_TUA}}}
.tka-halaman p.tka-soal{{font:700 18px/1.45 {T.FONT_HEADLINE};letter-spacing:-.01em}}
.tka-halaman p.tka-petunjuk{{font-size:14px;color:{T.TEKS_VARIAN};margin:6px 0 12px}}
.tka-pilih{{display:grid;gap:8px}}
.tka-halaman .tka-pilih label{{display:flex;gap:12px;align-items:center;min-height:48px;padding:8px 14px;margin:0;font-size:16px;border:1px solid {T.BORDER_KONTROL};border-radius:{T.RADIUS_SEDANG};cursor:pointer}}
.tka-halaman .tka-pilih label:has(:checked){{border-color:{T.AKSEN_TEAL_TUA};background:{T.ANAK_AKSEN_LATAR};box-shadow:inset 0 0 0 1px {T.AKSEN_TEAL_TUA}}}
.tka-halaman .tka-pilih input,.tka-halaman .tka-nyata input{{width:20px;height:20px;min-height:0;accent-color:{T.AKSEN_TEAL_TUA};margin:0;flex:none}}
.tka-nyata{{display:grid;grid-template-columns:minmax(0,1fr) auto auto;font-size:{T.TKA_UKURAN_RINCI}}}
.tka-nyata>*{{border-top:1px solid {T.ANAK_BORDER};padding:9px 0;display:flex;align-items:center}}
.tka-halaman .tka-nyata label{{padding:9px 6px 9px 12px;margin:0;font-size:{T.TKA_UKURAN_RINCI};gap:6px;min-height:46px;cursor:pointer}}
.tka-contoh{{list-style:none;margin:0;padding:0;display:grid;gap:8px}}
.tka-contoh li{{min-height:48px;display:flex;align-items:center;padding:8px 14px;border:1px solid {T.BORDER_VARIAN};border-radius:{T.RADIUS_SEDANG}}}
.tka-diagram{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;align-items:end;height:92px;margin:10px 0 28px;text-align:center;font-size:13px}}
.tka-diagram div{{background:{T.AKSEN_TEAL_TUA};border-radius:5px 5px 0 0;position:relative;color:{T.TEKS_PUTIH};font-weight:700;padding-top:2px}}
.tka-diagram span{{position:absolute;top:100%;inset-inline:0;color:{T.TEKS_VARIAN};font-weight:400;padding-top:3px}}
.tka-bawah{{margin-top:auto;padding-top:16px;display:flex;justify-content:flex-end;flex-wrap:wrap;gap:10px}}
.tka-bawah-pisah{{justify-content:space-between}}
.tka-halaman .tka-bawah .tka-tombol{{min-height:48px;padding:10px 22px;font-size:16px}}
.tka-halaman .tka-bawah button.tka-tombol{{background:{T.AKSEN_TEAL_TUA}}}
.tka-halaman .tka-bawah button.tka-tombol:hover{{background:{T.AKSEN_TEAL_HOVER}}}
.tka-halaman .tka-bawah button.tka-tombol:disabled{{background:{T.ANAK_NETRAL_LATAR};color:{T.ANAK_TEKS_REDUP};cursor:not-allowed}}
.tka-halaman .tka-bawah button.tka-tombol-teks{{background:none;color:{T.AKSEN_TEAL_TUA};padding-inline:0}}
.tka-halaman .tka-bawah button.tka-tombol-teks:hover{{background:none;text-decoration:underline}}
.tka-halaman p.tka-kabar{{margin-top:14px;padding:12px 14px;border-radius:{T.RADIUS_SEDANG};font-size:{T.TKA_UKURAN_RINCI};line-height:1.5;background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-halaman p.tka-kabar.tka-belum{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-ringkas{{list-style:none;padding:0;margin:14px 0}}
.tka-ringkas li{{display:flex;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid {T.ANAK_BORDER}}}
.tka-ringkas b{{color:{T.TEKS_TERSIMPAN}}}
.tka-ringkas b.tka-belum{{color:{T.ANAK_PERHATIAN_TEKS}}}
"""

_CERITA = f"""
.tka-malam{{background:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH};display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:clamp(32px,6vw,88px);align-items:center}}
.tka-malam ul{{list-style:none;padding:0;margin:28px 0 0}}
.tka-malam li{{font-size:18px;line-height:1.6;padding:16px 0;border-top:1px solid {T.TKA_MALAM_GARIS};color:{T.TKA_MALAM_TEKS};max-width:54ch}}
.tka-halaman p.tka-peluk{{font:700 clamp(20px,2vw,24px)/1.45 {T.FONT_HEADLINE};color:{T.TKA_MALAM_SOROT_TEKS};margin-top:22px;max-width:36ch}}
.tka-kamar{{position:relative;max-width:460px;width:100%;margin-inline:auto}}
.tka-kamar svg{{display:block;width:100%;height:auto}}
.tka-halaman .tka-kamar img{{position:absolute;width:47%;height:auto;left:20%;bottom:15.5%}}
.tka-dinding{{fill:{T.TKA_MALAM_DINDING}}}
.tka-jendela{{fill:{T.TKA_MALAM_JENDELA}}}
.tka-bulan{{fill:{T.TKA_MALAM_BULAN}}}
.tka-bintang{{fill:{T.TEKS_PUTIH}}}
.tka-kusen{{stroke:{T.TKA_MALAM_KUSEN};stroke-width:7}}
.tka-ambang{{fill:{T.TKA_MALAM_KUSEN}}}
.tka-sorot-atas{{stop-color:{T.TKA_MALAM_SOROT};stop-opacity:.55}}
.tka-sorot-bawah{{stop-color:{T.AKSEN_MURID_AMBER};stop-opacity:.1}}
.tka-meja{{fill:{T.TKA_MALAM_MEJA}}}
.tka-meja-tepi{{fill:{T.TKA_MALAM_MEJA_TEPI}}}
.tka-meja-bawah{{fill:{T.TEKS_JUDUL}}}
.tka-lampu-tiang{{fill:none;stroke:{T.AKSEN_MURID_UTAMA};stroke-width:9;stroke-linecap:round;stroke-linejoin:round}}
.tka-lampu-kap{{fill:{T.AKSEN_MURID_UTAMA}}}
.tka-lampu-alas{{fill:{T.AKSEN_TEAL_TUA}}}
.tka-buku-bawah{{fill:{T.AKSEN_MURID_KORAL}}}
.tka-buku-atas{{fill:{T.LATAR_MURID}}}
.tka-dua{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(28px,5vw,72px);margin-top:44px}}
.tka-anak{{border-top:3px solid {T.TEKS_JUDUL};padding-top:18px}}
.tka-anak header{{display:flex;justify-content:space-between;align-items:baseline;gap:12px;margin-bottom:16px}}
.tka-anak header strong{{font:800 {T.TKA_UKURAN_SKOR_CONTOH}/1 {T.FONT_HEADLINE}}}
.tka-baris{{margin:14px 0}}
.tka-baris div{{display:flex;justify-content:space-between;gap:12px;font-size:{T.TKA_UKURAN_RINCI}}}
.tka-halaman svg.tka-rel{{display:block;width:100%;height:16px;border-radius:5px;background:{T.ANAK_NETRAL_LATAR};margin-top:5px}}
.tka-rel rect{{fill:{T.AKSEN_TEAL_TUA}}}
.tka-rel.tka-dulu rect{{fill:{T.AKSEN_MURID_KORAL}}}
.tka-halaman p.tka-mulai{{margin-top:20px;font-weight:600}}
"""

_ISI = f"""
.tka-paket{{background:{T.LATAR_KARTU};display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.15fr);gap:clamp(32px,6vw,96px);align-items:start}}
.tka-halaman p.tka-nol{{font:800 clamp(64px,8vw,104px)/1 {T.FONT_HEADLINE};letter-spacing:-.04em;margin:24px 0 6px}}
.tka-halaman .tka-paket p.tka-antar{{margin:0 0 26px}}
.tka-daftar-isi{{list-style:none;margin:0;padding:0}}
.tka-daftar-isi li{{display:grid;grid-template-columns:92px minmax(0,1fr);gap:20px;padding:24px 0;border-bottom:1px solid {T.ANAK_BORDER}}}
.tka-daftar-isi li:first-child{{padding-top:0}}
.tka-daftar-isi li:last-child{{border:0}}
.tka-daftar-isi strong{{font:800 {T.TKA_UKURAN_ANGKA}/.95 {T.FONT_HEADLINE};color:{T.AKSEN_TEAL_TUA};letter-spacing:-.04em}}
.tka-halaman .tka-daftar-isi p{{color:{T.TEKS_VARIAN};margin-top:6px}}
.tka-cara{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:clamp(20px,3vw,44px);list-style:none;padding:0;margin:40px 0 0;counter-reset:tka-l}}
.tka-cara li{{counter-increment:tka-l}}
.tka-cara li::before{{content:counter(tka-l);display:grid;place-items:center;width:44px;height:44px;border-radius:{T.RADIUS_BULAT};background:{T.AKSEN_MURID_AMBER};font:800 20px/1 {T.FONT_HEADLINE};margin-bottom:16px}}
.tka-halaman .tka-cara p{{color:{T.TEKS_VARIAN};margin-top:8px}}
.tka-kal{{background:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH}}}
.tka-halaman .tka-kal p.tka-antar{{color:{T.TKA_TOSKA_TEKS_LEMBUT}}}
.tka-halaman svg.tka-ombak{{display:block;width:100%;height:74px;margin-top:38px}}
.tka-ombak path{{fill:none;stroke:{T.AKSEN_MURID_AMBER};stroke-width:7;stroke-linecap:round}}
.tka-jalur{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:22px;list-style:none;margin:6px 0 0;padding:0}}
.tka-jalur time{{font:800 {T.TKA_UKURAN_TANGGAL}/1.2 {T.FONT_HEADLINE};display:block;letter-spacing:-.01em}}
.tka-jalur b{{display:block;margin:4px 0 10px;color:{T.TKA_MALAM_SOROT_TEKS}}}
.tka-halaman .tka-jalur p{{font-size:{T.TKA_UKURAN_RINCI};line-height:1.5}}
.tka-halaman .tka-kal p.tka-kecil{{color:{T.TKA_TOSKA_TEKS_LEMBUT};margin-top:32px;max-width:76ch}}
"""

_PENUTUP = f"""
.tka-harga{{background:{T.ANAK_AKSEN_LATAR}}}
.tka-tangga{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin-top:40px;max-width:860px;align-items:stretch}}
.tka-tangga article{{background:{T.LATAR_KARTU};border-radius:{T.RADIUS_KARTU_BESAR};padding:28px}}
.tka-halaman p.tka-rp{{font:800 {T.TKA_UKURAN_HARGA}/1.1 {T.FONT_HEADLINE};letter-spacing:-.03em;margin:12px 0 2px}}
.tka-tangga small{{font-size:14px;color:{T.TEKS_VARIAN}}}
.tka-tangga ul{{margin:16px 0 0;padding-left:18px}}
.tka-tangga li{{margin:7px 0}}
.tka-tanya{{display:grid;grid-template-columns:minmax(0,.7fr) minmax(0,1.3fr);gap:clamp(28px,5vw,80px)}}
.tka-tanya details{{border-bottom:1px solid {T.ANAK_BORDER}}}
.tka-tanya summary{{cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:16px;align-items:center;min-height:60px;padding:12px 0;font:700 {T.TKA_UKURAN_ANTAR}/1.4 {T.FONT_HEADLINE}}}
.tka-tanya summary::-webkit-details-marker{{display:none}}
.tka-tanya summary::after{{content:"";flex:none;width:10px;height:10px;border:solid {T.AKSEN_TEAL_TUA};border-width:0 2.5px 2.5px 0;transform:rotate(45deg);transition:transform {T.DURASI_CEPAT}}}
.tka-tanya details[open] summary::after{{transform:rotate(225deg)}}
.tka-halaman .tka-tanya details p{{color:{T.TEKS_VARIAN};padding:0 32px 20px 0;max-width:66ch}}
.tka-tutup{{background:{T.AKSEN_MURID_AMBER};display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:40px;align-items:center}}
.tka-halaman .tka-tutup p{{font-size:18px;max-width:50ch;margin:16px 0 26px}}
.tka-halaman .tka-tutup p.tka-kecil{{font-size:14px;color:{T.TEKS_JUDUL};margin:12px 0 0}}
.tka-kaki{{background:{T.TEKS_JUDUL};color:{T.TKA_MALAM_TEKS};padding:24px {_SISI} 44px;font-size:14px}}
.tka-kaki .landing-footer-st{{border:0;padding:0}}
.tka-kaki .landing-footer-isi-st{{max-width:none;color:{T.TKA_MALAM_TEKS};font-size:14px}}
.tka-halaman .tka-kaki a{{color:{T.TEKS_PUTIH}}}
.tka-halaman .tka-kaki p.tka-bukan{{max-width:80ch;margin-top:16px}}
.tka-lekat{{position:fixed;inset:auto 0 0;padding:10px 16px calc(10px + env(safe-area-inset-bottom,0px));background:{T.LATAR_KARTU};border-top:1px solid {T.ANAK_BORDER};z-index:9;display:none}}
.tka-halaman .tka-lekat .tka-tombol{{width:100%}}
"""

_RESPONSIF = f"""
@media(max-width:980px){{
 .tka-buka{{grid-template-columns:minmax(0,1fr);min-height:0}}
 .tka-kata{{padding:104px {_SISI} 40px}}
 .tka-coba{{padding:104px {_SISI} 48px;justify-content:center}}
 .tka-lembar{{max-width:560px}}
 .tka-halaman img.tka-maskot{{width:118px;left:auto;right:14px;bottom:auto;top:-88px;z-index:0}}
 .tka-paket,.tka-tanya,.tka-malam{{grid-template-columns:minmax(0,1fr)}}
 .tka-halaman svg.tka-ombak{{display:none}}
 .tka-jalur{{grid-template-columns:minmax(0,1fr);gap:0;margin-top:28px}}
 .tka-jalur li{{border-left:3px solid {T.AKSEN_MURID_AMBER};padding:0 0 26px 20px}}
 .tka-jalur li:last-child{{padding-bottom:0}}
}}
@media(max-width:640px){{
 .tka-dua,.tka-cara,.tka-tangga,.tka-tutup{{grid-template-columns:minmax(0,1fr)}}
 .tka-cara li{{display:grid;grid-template-columns:44px minmax(0,1fr);column-gap:16px;align-content:start}}
 .tka-cara li::before{{grid-row:1/3}}
 .tka-lembar{{padding:20px 18px;min-height:0}}
 .tka-daftar-isi li{{grid-template-columns:62px minmax(0,1fr);gap:14px}}
 .tka-daftar-isi strong{{font-size:{T.TKA_UKURAN_ANGKA_HP}}}
 .tka-halaman .tka-kata .tka-tombol,.tka-halaman .tka-paket .tka-tombol,.tka-halaman .tka-tutup .tka-tombol{{width:100%}}
 .tka-halaman .tka-tutup img{{width:180px;order:-1}}
 .tka-tampil .tka-lekat{{display:block}}
 .tka-tampil .tka-kaki{{padding-bottom:110px}}
}}
@media(prefers-reduced-motion:reduce){{.tka-halaman *{{transition:none!important;scroll-behavior:auto!important}}}}
"""

GAYA_TKA = _DASAR + _PEMBUKA + _KUIS + _CERITA + _ISI + _PENUTUP + _RESPONSIF

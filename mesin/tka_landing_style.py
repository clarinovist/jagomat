"""CSS `/tka` (halaman depan, kuis, hasil). Semua kelas ber-namespace `tka-`.

Disisipkan setelah `GAYA_STITCH`; selektor diawali `.tka-halaman` supaya tidak bocor ke halaman lain
dan menang atas aturan elemen bawaan. Latar tiap bagian selebar layar;
lebar isinya `--tka-lebar`: 34rem satu kolom, dan 68rem dua kolom mulai layar 60rem (`_LEBAR`).
Warna hanya lewat `design_tokens`.
"""
from __future__ import annotations

import design_tokens as T

_SISI = "max(20px,calc((100% - var(--tka-lebar))/2))"
_JUMLAH_KERTAS = 16
_WARNA_KERTAS = (T.AKSEN_KORAL_TUA, T.AKSEN_TEAL_TUA, T.LATAR_KARTU, T.TEKS_JUDUL)

_DASAR = f"""
.tka-halaman{{--tka-lebar:34rem;background:{T.LATAR_MURID};color:{T.TEKS_JUDUL};font:16px/1.55 {T.FONT_BODY};overflow-x:clip;color-scheme:light}}
.tka-halaman *{{box-sizing:border-box;min-width:0}}
.tka-halaman [hidden]{{display:none!important}}
.tka-halaman h1,.tka-halaman h2,.tka-halaman h3{{font-family:{T.FONT_HEADLINE};font-weight:800;letter-spacing:-.02em;line-height:1.15;margin:0;color:inherit;text-wrap:balance}}
.tka-halaman h1{{font-size:{T.TKA_UKURAN_JUDUL_HP}}}
.tka-halaman h2{{font-size:{T.TKA_UKURAN_JUDUL_BAGIAN}}}
.tka-halaman h3{{font-size:{T.TKA_UKURAN_SUBJUDUL};letter-spacing:-.01em}}
.tka-halaman p{{margin:0}}
.tka-halaman img{{max-width:100%;height:auto;display:block}}
.tka-halaman a{{color:{T.AKSEN_TEAL_TUA}}}
.tka-halaman :focus-visible{{outline:{T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN};outline-offset:3px;border-radius:6px}}
.tka-halaman [tabindex="-1"]:focus{{outline:none}}
.tka-halaman p.tka-kecil{{font-size:14px;color:{T.TEKS_VARIAN};margin-top:12px}}
.tka-halaman button{{cursor:pointer}}
.tka-halaman button:disabled{{cursor:default}}
"""

_TOMBOL = f"""
.tka-halaman .tka-tombol{{display:flex;align-items:center;justify-content:center;width:100%;min-height:56px;margin:0;padding:12px 18px;border:0;border-radius:16px;background:{T.AKSEN_KORAL_TUA};color:{T.TEKS_PUTIH};font:700 {T.TKA_UKURAN_ANTAR}/1.25 {T.FONT_BODY};text-decoration:none;text-align:center;box-shadow:0 5px 0 {T.TKA_TOMBOL_TEPI_KORAL};cursor:pointer;transition:transform {T.DURASI_CEPAT}}}
.tka-halaman .tka-tombol:hover{{background:{T.AKSEN_KORAL_HOVER}}}
.tka-halaman .tka-tombol:active{{transform:translateY(3px)}}
.tka-halaman .tka-tombol.tka-teal{{background:{T.AKSEN_TEAL_TUA};box-shadow:0 5px 0 {T.AKSEN_TEAL_HOVER}}}
.tka-halaman .tka-tombol.tka-teal:hover{{background:{T.AKSEN_TEAL_HOVER}}}
.tka-halaman .tka-tombol:disabled{{background:{T.ANAK_NETRAL_LATAR};color:{T.ANAK_TEKS_REDUP};box-shadow:none;transform:none}}
.tka-halaman .tka-teks{{display:block;width:100%;min-height:48px;margin:0;padding:12px;border:0;background:none;color:{T.AKSEN_TEAL_TUA};font:700 16px/1.2 {T.FONT_BODY};text-decoration:underline;text-underline-offset:3px}}
"""

_SOAL = f"""
.tka-kartu{{position:relative;background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};border-radius:24px;padding:18px}}
.tka-halaman p.tka-info,.tka-info{{display:flex;justify-content:space-between;gap:12px;align-items:center;font-size:14px;font-weight:600;color:{T.TEKS_VARIAN}}}
.tka-halaman .tka-info h2{{font:600 14px/1.55 {T.FONT_BODY};letter-spacing:0}}
.tka-halaman p.tka-tanya{{font-size:{T.TKA_UKURAN_SOAL};line-height:1.4;font-weight:700;margin:8px 0 14px}}
.tka-halaman p.tka-petunjuk{{font-size:14px;color:{T.TEKS_VARIAN};margin:-6px 0 12px}}
.tka-opsi{{display:grid;gap:10px}}
.tka-opsi.tka-dua-kolom{{grid-template-columns:1fr 1fr}}
.tka-halaman .tka-op{{width:100%;min-height:56px;margin:0;padding:10px 14px;border:2px solid {T.ANAK_BORDER};border-bottom-width:5px;border-radius:16px;background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};font:700 {T.TKA_UKURAN_ANTAR}/1.25 {T.FONT_BODY};text-align:left}}
.tka-halaman .tka-dua-kolom .tka-op{{text-align:center}}
.tka-halaman .tka-op:not(:disabled):hover,.tka-halaman .tka-op[aria-pressed="true"]{{background:{T.ANAK_AKSEN_LATAR};border-color:{T.AKSEN_TEAL_TUA}}}
.tka-halaman .tka-op.tka-benar{{background:{T.ANAK_BAIK_LATAR};border-color:{T.TKA_BENAR_TEPI};color:{T.ANAK_BAIK_TEKS}}}
.tka-halaman .tka-op.tka-benar>span::after{{content:" ✓"}}
.tka-halaman .tka-op small{{display:block;margin-top:2px;font:600 13px/1.3 {T.FONT_BODY}}}
.tka-halaman .tka-op small:empty{{display:none}}
.tka-halaman .tka-op.tka-keliru{{background:{T.ANAK_PERHATIAN_LATAR};border-color:{T.ANAK_PERHATIAN_BORDER};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-halaman .tka-op.tka-samar{{background:{T.LATAR_KARTU};color:{T.ANAK_TEKS_REDUP}}}
.tka-nyata{{border-top:1px solid {T.ANAK_BORDER};padding:12px 0}}
.tka-halaman .tka-nyata p{{font-weight:600;margin-bottom:8px}}
.tka-halaman .tka-kartu>.tka-tombol{{margin-top:16px}}
.tka-gbr svg{{display:block;width:100%;max-width:22rem;height:auto;margin:0 auto 14px}}
.tka-g-tanah{{fill:{T.ANAK_BAIK_LATAR};stroke:{T.AKSEN_TEAL_TUA};stroke-width:5}}
.tka-g-batang-pohon{{stroke:{T.ANAK_PERHATIAN_TEKS};stroke-width:6}}
.tka-g-daun{{fill:{T.AKSEN_TEAL_TUA}}}
.tka-g-teks{{fill:currentColor;font-size:18px;font-weight:700}}
.tka-g-genap{{fill:{T.AKSEN_MURID_AMBER}}}
.tka-g-ganjil{{fill:{T.AKSEN_TEAL_TUA}}}
"""

_DEPAN = f"""
.tka-buka{{background:{T.AKSEN_MURID_AMBER};padding:8px {_SISI} 20px}}
.tka-atas{{display:flex;justify-content:space-between;align-items:center;gap:12px}}
.tka-halaman .tka-atas a{{display:inline-flex;align-items:center;gap:{T.SP_2};min-height:{T.TARGET_SENTUH};min-width:{T.TARGET_SENTUH};color:{T.TEKS_JUDUL};font-weight:700;text-decoration:none}}
.tka-halaman .tka-atas a.tka-merek{{font:800 {T.TKA_UKURAN_MEREK}/1.4 {T.FONT_HEADLINE};letter-spacing:-.04em}}
.tka-halaman .tka-buka h1{{margin-top:10px}}
.tka-halaman p.tka-sapa{{margin-top:10px;font-weight:500;text-wrap:pretty}}
.tka-panggung{{position:relative;margin-top:76px}}
.tka-halaman .tka-panggung img.tka-maskot{{position:absolute;right:6px;top:-80px;width:100px;pointer-events:none;z-index:1}}
.tka-halaman .tka-sapaan>.tka-tombol{{margin-top:20px}}
.tka-halaman #tka-depan .tka-teks{{margin-top:8px;padding:12px 0;font-size:{T.TKA_UKURAN_RINCI};font-weight:600;letter-spacing:-.01em;line-height:1.4;text-wrap:balance}}
.tka-baris span:last-child{{flex:none}}
.tka-halaman #tka-depan .tka-buka .tka-teks,.tka-halaman .tka-buka noscript a{{color:{T.TEKS_JUDUL}}}
.tka-halaman .tka-contoh h2{{font-size:{T.TKA_UKURAN_JUDUL_CONTOH}}}
.tka-halaman p.tka-nilai{{margin-top:8px;font-weight:600}}
.tka-nilai b{{font:800 {T.TKA_UKURAN_JUDUL_LEBAR}/1 {T.FONT_HEADLINE}}}
.tka-halaman .tka-bahas{{margin-top:20px;border:1px solid {T.ANAK_BORDER}}}
.tka-banding{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.tka-banding div{{border-radius:14px;padding:10px 14px;background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-banding div.tka-belum{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-banding span,.tka-cara span{{display:block;font-size:14px}}
.tka-banding b,.tka-cara b{{font-size:{T.TKA_UKURAN_HITUNG}}}
.tka-cara{{list-style:none;margin:6px 0 0;padding:0}}
.tka-cara li{{padding:9px 0;border-top:1px solid {T.ANAK_BORDER}}}
.tka-cara li:first-child{{border:0}}
.tka-cara li:last-child b{{color:{T.AKSEN_TEAL_TUA}}}
.tka-halaman .tka-dapat{{padding-top:0}}
.tka-dapat ul{{list-style:none;display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:16px 0 24px;padding:0}}
.tka-dapat li{{border-radius:18px;padding:14px 8px;background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS};text-align:center;font-size:14px;font-weight:600;line-height:1.3}}
.tka-dapat li b{{display:block;font:800 {T.TKA_UKURAN_JUDUL_LEBAR}/1.1 {T.FONT_HEADLINE}}}
.tka-halaman p.tka-label{{margin-top:8px;font-size:14px;font-weight:700}}
.tka-halaman .tka-label+h1{{margin-top:4px}}
.tka-halaman p.tka-lega{{margin-top:18px;text-align:center;font:800 {T.TKA_UKURAN_SUBJUDUL}/1.3 {T.FONT_HEADLINE}}}
.tka-buka-cara{{margin-top:14px}}
.tka-buka-cara summary{{list-style:none}}
.tka-buka-cara summary::-webkit-details-marker{{display:none}}
.tka-halaman .tka-buka-cara[open] summary.tka-tombol.tka-teal{{min-height:{T.TARGET_SENTUH};padding:0;justify-content:flex-start;background:none;box-shadow:none;color:{T.AKSEN_TEAL_TUA}}}
.tka-buka-cara .tka-cara li,.tka-oh{{animation:tka-muncul .5s ease-out backwards}}
.tka-buka-cara .tka-cara li:last-child{{animation-delay:.6s}}
.tka-oh{{display:flex;align-items:center;gap:10px;margin-top:8px;animation-delay:1.3s;font:800 {T.TKA_UKURAN_SUBJUDUL}/1.3 {T.FONT_HEADLINE}}}
.tka-halaman .tka-oh img{{width:84px;flex:none}}
@keyframes tka-muncul{{from{{opacity:0;transform:translateY(10px)}}}}
.tka-halaman a.tka-wa{{display:flex;align-items:center;justify-content:center;min-height:{T.TARGET_SENTUH};margin-top:14px;color:{T.AKSEN_TEAL_TUA};font-size:{T.TKA_UKURAN_RINCI};font-weight:600;text-align:center}}
.tka-bag{{padding:40px {_SISI}}}
.tka-halaman .tka-bag h2+p{{margin-top:10px}}
.tka-halaman .tka-batang{{display:block;width:100%;margin:8px 0 0;padding:10px 12px 12px;border:2px solid {T.ANAK_BORDER};border-radius:16px;background:{T.LATAR_KARTU};color:{T.TEKS_JUDUL};font:600 16px/1.4 {T.FONT_BODY};text-align:left}}
.tka-halaman .tka-batang[aria-pressed="true"]{{border-color:{T.AKSEN_TEAL_TUA};background:{T.ANAK_AKSEN_LATAR}}}
.tka-baris{{display:flex;justify-content:space-between;gap:12px}}
.tka-halaman svg.tka-rel{{display:block;width:100%;height:16px;border-radius:8px;background:{T.ANAK_NETRAL_LATAR};margin-top:6px}}
.tka-rel rect{{fill:{T.AKSEN_TEAL_TUA};transform-origin:left;animation:tka-isi .9s ease-out}}
@keyframes tka-isi{{from{{transform:scaleX(0)}}}}
.tka-rel.tka-dulu rect{{fill:{T.AKSEN_MURID_KORAL}}}
.tka-saran{{margin-top:18px;border-radius:18px;background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS};padding:16px}}
.tka-saran b{{display:block;font:800 {T.TKA_UKURAN_SOAL}/1.25 {T.FONT_HEADLINE};margin-top:2px}}
.tka-toska{{background:{T.AKSEN_TEAL_TUA};color:{T.TEKS_PUTIH}}}
.tka-halaman .tka-toska p{{color:{T.TEKS_DI_TEAL}}}
.tka-langkah{{list-style:none;margin:22px 0 0;padding:0;counter-reset:tka-l}}
.tka-langkah li{{position:relative;counter-increment:tka-l;min-height:44px;padding:10px 0 32px 62px}}
.tka-langkah li:last-child{{padding-bottom:0}}
.tka-langkah li::before{{content:counter(tka-l);position:absolute;left:0;top:0;width:44px;height:44px;border-radius:{T.RADIUS_BULAT};background:{T.AKSEN_MURID_AMBER};color:{T.TEKS_JUDUL};display:grid;place-items:center;font:800 {T.TKA_UKURAN_SOAL}/1 {T.FONT_HEADLINE};z-index:1}}
.tka-langkah li:not(:last-child)::after{{content:"";position:absolute;left:20px;top:44px;bottom:0;width:4px;background:{T.AKSEN_MURID_AMBER}}}
.tka-tanggal{{margin-top:18px}}
.tka-tanggal div{{display:flex;justify-content:space-between;gap:12px;padding:14px 0;border-top:1px solid {T.ANAK_BORDER}}}
.tka-tanggal b{{flex:none;text-align:right}}
.tka-tanya-jawab{{margin:28px 0 26px}}
.tka-tanya-jawab details{{border-top:1px solid {T.ANAK_BORDER}}}
.tka-tanya-jawab summary{{min-height:{T.TARGET_SENTUH};padding:15px 0;font-weight:700;cursor:pointer}}
.tka-halaman .tka-tanya-jawab details p{{padding:0 0 16px;color:{T.TEKS_VARIAN}}}
"""

_KUIS = f"""
.tka-main{{min-height:100vh;min-height:100dvh;background:{T.AKSEN_TEAL_TUA};display:flex;flex-direction:column}}
.tka-isi-kuis{{flex:1;padding:12px max(16px,calc((100% - 34rem)/2)) 24px}}
.tka-maju{{display:flex;gap:8px;align-items:center}}
.tka-halaman .tka-maju button{{width:{T.TARGET_SENTUH};height:{T.TARGET_SENTUH};flex:none;margin:0;padding:0;border:0;background:none;color:{T.TEKS_PUTIH};font-size:24px}}
.tka-ruas{{flex:1;display:grid;grid-template-columns:repeat(5,1fr);gap:6px}}
.tka-ruas i{{height:12px;border-radius:6px;background:{T.LATAR_BENING_PUTIH}}}
.tka-ruas i.tka-r-kini{{background:{T.TEKS_DI_TEAL_REDUP}}}
.tka-ruas i.tka-r-tepat{{background:{T.AKSEN_MURID_AMBER}}}
.tka-ruas i.tka-r-belum{{background:{T.TKA_RUAS_KELIRU}}}
.tka-halaman .tka-maju button:focus-visible{{outline-color:{T.TEKS_PUTIH}}}
.tka-bicara{{display:flex;align-items:flex-end;gap:10px;margin:8px 0 -10px}}
.tka-halaman .tka-bicara img{{width:96px;flex:none;position:relative;z-index:1}}
.tka-halaman p.tka-balon{{background:{T.AKSEN_TEAL_HOVER};color:{T.TEKS_PUTIH};border-radius:18px 18px 18px 4px;padding:12px 16px;margin-bottom:26px;font-weight:600}}
.tka-bawah{{position:sticky;bottom:0;z-index:8}}
.tka-lembar{{background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS};border-radius:26px 26px 0 0;padding:18px max(20px,calc((100% - 34rem)/2)) calc(24px + env(safe-area-inset-bottom,0px));animation:tka-naik {T.DURASI_STANDAR} ease-out}}
.tka-lembar.tka-keliru{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
.tka-halaman .tka-lembar h3{{font-size:{T.TKA_UKURAN_HITUNG}}}
.tka-lembar dl{{margin:8px 0 16px}}
.tka-lembar dl div{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:2px 12px;padding:8px 0;border-top:1px solid {T.ANAK_BORDER_PIL}}}
.tka-lembar dl div:first-child{{border:0}}
.tka-lembar dt{{font-size:{T.TKA_UKURAN_RINCI}}}
.tka-lembar dd{{margin:0 0 0 auto;font-weight:700;font-size:{T.TKA_UKURAN_ANTAR};text-align:right}}
.tka-lompat{{animation:tka-lompat .6s}}
@keyframes tka-naik{{from{{transform:translateY(100%)}}}}
@keyframes tka-lompat{{35%{{transform:translateY(-16px) rotate(-4deg)}}70%{{transform:translateY(0)}}85%{{transform:translateY(-5px)}}}}
"""

_HASIL = f"""
.tka-puncak{{position:relative;overflow:hidden;background:{T.AKSEN_MURID_AMBER};text-align:center;padding:20px {_SISI} 28px}}
.tka-halaman .tka-puncak img.tka-piala{{width:138px;margin:0 auto 4px}}
.tka-halaman h2.tka-skor{{font-size:{T.TKA_UKURAN_SKOR};line-height:1}}
.tka-halaman p.tka-pujian{{margin-top:8px;font:800 {T.TKA_UKURAN_SUBJUDUL}/1.3 {T.FONT_HEADLINE}}}
.tka-kertas i{{position:absolute;width:12px;height:18px;border-radius:3px;top:-24px;animation:tka-jatuh 1.7s ease-in forwards}}
@keyframes tka-jatuh{{to{{transform:translateY(400px) rotate(300deg);opacity:0}}}}
#tka-hasil .tka-bag{{padding-top:28px}}
#tka-hasil .tka-saran{{margin-top:0}}
.tka-daftar-materi{{list-style:none;margin:16px 0 0;padding:0}}
.tka-daftar-materi li{{display:flex;justify-content:space-between;gap:12px;align-items:center;padding:13px 0;border-top:1px solid {T.ANAK_BORDER};font-weight:600}}
.tka-cap{{flex:none;font-size:14px;padding:4px 12px;border-radius:{T.RADIUS_PIL};background:{T.ANAK_BAIK_LATAR};color:{T.ANAK_BAIK_TEKS}}}
.tka-cap.tka-belum{{background:{T.ANAK_PERHATIAN_LATAR};color:{T.ANAK_PERHATIAN_TEKS}}}
#tka-hasil .tka-bag>.tka-tombol{{margin-top:22px}}
.tka-ajak{{margin:22px 0 14px;background:{T.TEKS_JUDUL};color:{T.TEKS_PUTIH};border-radius:24px;padding:22px 20px 26px}}
.tka-halaman .tka-ajak p{{color:{T.TEKS_DI_NAVY_REDUP};margin:8px 0 18px}}
"""

_KAKI = f"""
.tka-kaki{{background:{T.TEKS_JUDUL};color:{T.TEKS_DI_NAVY};padding:20px {_SISI} 32px;font-size:14px}}
.tka-kaki .landing-footer-st{{border:0;padding:0}}
.tka-kaki .landing-footer-isi-st{{max-width:none;color:{T.TEKS_DI_NAVY};font-size:14px}}
.tka-halaman .tka-kaki a{{display:inline-block;padding:12px 0;color:{T.TEKS_PUTIH}}}
.tka-halaman .tka-kaki p.tka-bukan{{margin-top:12px}}
.tka-halaman[data-layar="kuis"] .tka-kaki,.tka-halaman:not([data-layar="depan"]) .landing-lewati-st{{display:none}}
"""

_LEBAR = f"""
@media(min-width:60rem){{
.tka-halaman{{--tka-lebar:68rem}}
.tka-halaman #tka-hasil{{--tka-lebar:40rem}}
.tka-halaman h2{{font-size:{T.TKA_UKURAN_JUDUL_LEBAR}}}
.tka-buka{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,29rem);column-gap:5rem;align-items:center;padding-top:16px;padding-bottom:56px}}
.tka-buka .tka-atas{{grid-column:1/-1}}
.tka-halaman .tka-buka h1{{font-size:{T.TKA_UKURAN_SKOR};line-height:1.06}}
.tka-halaman .tka-buka p.tka-label{{font-size:{T.TKA_UKURAN_ANTAR}}}
.tka-halaman .tka-label+h1{{margin-top:14px}}
.tka-halaman .tka-buka h1+p.tka-kecil{{margin-top:22px}}
.tka-halaman p.tka-sapa{{margin-top:20px;max-width:27rem;font-size:{T.TKA_UKURAN_HITUNG}}}
.tka-halaman .tka-sapaan>.tka-tombol{{max-width:21rem;margin-top:30px}}
.tka-halaman #tka-depan .tka-buka .tka-teks{{max-width:21rem}}
.tka-dua{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4rem;padding:72px {_SISI}}}
.tka-halaman .tka-dua>.tka-bag{{padding:0}}
.tka-dapat ul{{margin:20px 0 28px}}
.tka-dapat li{{padding:26px 8px}}
.tka-toska,.tka-akhir{{padding-top:60px;padding-bottom:64px}}
.tka-langkah{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin-top:30px}}
.tka-langkah li,.tka-langkah li:last-child{{padding:60px 24px 0 0}}
.tka-langkah li:not(:last-child)::after{{left:44px;right:0;top:20px;bottom:auto;width:auto;height:4px}}
.tka-akhir{{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);grid-template-rows:auto 1fr;gap:28px 5rem}}
.tka-akhir .tka-tanya-jawab{{grid-column:2;grid-row:1/3;margin:0}}
}}
"""

_GERAK = """
@media(prefers-reduced-motion:reduce){.tka-halaman *{animation:none!important;transition:none!important}.tka-halaman .tka-kertas{display:none}}
"""


def _sebaran_kertas() -> str:
    """Posisi, warna, dan jeda tiap kertas konfeti."""
    return "".join(
        f".tka-kertas i:nth-child({n + 1}){{left:{4 + n * 6}%;background:{_WARNA_KERTAS[n % len(_WARNA_KERTAS)]};"
        f"animation-delay:{n % 5 * 12 / 100}s}}"
        for n in range(_JUMLAH_KERTAS))


GAYA_TKA = _DASAR + _TOMBOL + _SOAL + _DEPAN + _KUIS + _HASIL + _sebaran_kertas() + _KAKI + _LEBAR + _GERAK

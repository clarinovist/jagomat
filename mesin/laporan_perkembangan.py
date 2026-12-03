"""Kartu "Laporan Perkembangan" di halaman orang tua (Fase 2): cek pertama vs cek ulang setelah paket + ringkasan paket.

Data dari `cek_ulang.laporan` (skor, kategori, ringkasan nama materi kedua cek, snapshot paket, nama guru paket). Sejak Fase 7 (sakelar
`laporan_lengkap_aktif`) kunci `lengkap` dari `laporan_perkembangan_data` menambah halaman 2 cetak: riwayat skor semua
cek, aspek berpikir (hanya bila kedua cek 20 soal), perilaku belajar, dan catatan guru akhir paket (bila sudah diisi). Tanpa kunci, jawaban, malrule,
atau kode diagnosis. Tampil di `/murid/orang-tua` dan `/ortu/<token>` (keduanya halaman orang tua, PIN tirai berlaku di
akun murid). Cetak = dialog cetak browser (CSS print), tanpa JS. Semua teks di-escape. Susunan dan teks berpola mengikuti
mockup Ruang Kerja `laporan-perkembangan.html` (4 Des 2026); bagian bawah ada di `laporan_perkembangan_bawah`.
"""
from __future__ import annotations

import html
from typing import List, Optional

import brand
import design_tokens as T
import harian_langganan_dasar as h
import laporan_perkembangan_materi as lpm
import laporan_perkembangan_bawah as lpb
from peta_browser import SKRIP_CETAK

ID = "ortu-perkembangan"
JUDUL = "Laporan Perkembangan"
NAMA_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
COPY_CETAK = "Unduh PDF"
COPY_DISCLAIMER = "Hasil ini membaca pola dari soal yang dikerjakan, bukan ujian menyeluruh atau tes psikologi."
COPY_GRAFIK = "Riwayat skor"
COPY_GRAFIK_KET = "Garis ini bertambah setiap kali %s cek ulang."
COPY_GRAFIK_NANTI = "cek berikutnya"
IKON_CETAK = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M7 9V3h10v6"/>'
              '<rect x="3" y="9" width="18" height="8" rx="2"/><path d="M7 14h10v7H7z"/></svg>')
NOSCRIPT_CETAK = "<noscript><style>.lp-cetak{display:none}</style></noscript>"
PANJANG_CINCIN = 87.96  # keliling lingkaran r=14
GAYA = f"""
.lp-kartu {{ background: none; border: 0; padding: 0; gap: {T.SP_3}; container: lp-kartu / inline-size; }}
.lp-merek {{ display: none; align-items: center; gap: {T.SP_2}; font: 800 {T.UKURAN_TEKS_LABEL}/1.1 {T.FONT_HEADLINE}; }}
.lp-merek small {{ display: block; font: 700 {T.UKURAN_TEKS_META}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN}; }}
.lp-atas {{ display: grid; gap: {T.SP_3}; align-items: stretch; }}
.lp-kepala {{ display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: {T.SP_3}; }}
.lp-kepala > div {{ display: grid; gap: {T.SP_1}; min-width: 0; }}
.lp-kepala h2 {{ margin: 0; font: 800 {T.UKURAN_JUDUL_STITCH}/1.2 {T.FONT_HEADLINE}; letter-spacing: -.02em; }}
.lp-kepala h2 span {{ color: {T.AKSEN_TEAL_TUA}; }}
.lp-kepala p {{ margin: 0; }}
.lp-blok {{ display: grid; gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4}; background: {T.LATAR_KARTU};
  border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; min-width: 0; container-type: inline-size; }}
.lp-blok > :is(h3, p, ul, ol, table, svg, div) {{ margin: 0; }}
.lp-blok h3 {{ font: 800 {T.UKURAN_BAGIAN_DEWASA}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lp-sosok {{ display: grid; grid-template-columns: 72px 1fr; grid-template-areas: "img kepala" "teks teks"; gap: {T.SP_2} {T.SP_3};
  align-items: end; background: linear-gradient(135deg, {T.LAPORAN_TINT_MINT}, {T.ANAK_LATAR_KARTU_HALUS} 75%);
  border-color: {T.LAPORAN_BORDER_MINT}; }}
.lp-maskot {{ grid-area: img; width: 72px; height: auto; display: block; }}
.lp-sosok-kepala {{ grid-area: kepala; display: grid; gap: {T.SP_2}; }}
.lp-sosok-teks {{ grid-area: teks; margin: 0; color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; }}
.lp-gelembung {{ justify-self: start; padding: 5px {T.SP_3}; background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA};
  border: 1px solid {T.LAPORAN_BORDER_MINT}; border-radius: {T.RADIUS_KARTU} {T.RADIUS_KARTU} {T.RADIUS_KARTU} 4px;
  font: 700 {T.UKURAN_TEKS_CATATAN}/1.3 {T.FONT_HEADLINE}; }}
.lp-kat {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; font-family: {T.FONT_HEADLINE}; margin: 0; }}
.lp-kat-lama {{ font-weight: 700; color: {T.TEKS_VARIAN}; text-decoration: line-through; text-decoration-color: {T.LAPORAN_V3_RATA}; }}
.lp-kat-baru {{ font: 800 1.4rem/1.1 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL};
  background: linear-gradient(transparent 58%, {T.ANAK_BAIK_LATAR} 58%); padding: 0 4px; }}
.lp-skor {{ display: grid; grid-template-columns: 1fr 1fr; gap: {T.SP_3}; align-items: start; justify-items: center; }}
.lp-cincin-kolom {{ display: grid; gap: 2px; justify-items: center; text-align: center; }}
.lp-cincin-kolom p {{ margin: 0; }}
.lp-cincin {{ position: relative; width: 5.25rem; height: 5.25rem; }}
.lp-cincin svg {{ width: 100%; height: 100%; transform: rotate(-90deg); }}
.lp-cincin-alas {{ fill: none; stroke: {T.ANAK_NETRAL_LATAR}; stroke-width: 4.2; }}
.lp-cincin-isi {{ fill: none; stroke: {T.LAPORAN_V3_HIJAU}; stroke-width: 4.2; stroke-linecap: round; }}
.lp-lama .lp-cincin-isi {{ stroke: {T.LAPORAN_V3_RATA}; }}
.lp-cincin span {{ position: absolute; inset: 0; display: grid; place-content: center; text-align: center; line-height: 1; }}
.lp-cincin b {{ font: 800 1.6rem/1 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lp-lama .lp-cincin b {{ color: {T.TEKS_VARIAN}; }}
.lp-cincin small {{ margin-top: 3px; font: 700 {T.UKURAN_TEKS_META}/1 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN}; }}
.lp-cincin-ket {{ font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN}; }}
.lp-kat-kecil {{ font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.lp-naik {{ grid-column: 1 / -1; display: grid; gap: {T.SP_1}; justify-self: start; }}
.lp-naik p {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.lp-besar {{ font: 800 1.9rem/1 {T.FONT_HEADLINE}; color: {T.LAPORAN_V3_HIJAU}; font-variant-numeric: tabular-nums; }}
.lp-turun {{ color: {T.TEKS_GALAT}; }}
.lp-tabel {{ width: 100%; border-collapse: collapse; font-size: {T.UKURAN_TEKS_LABEL}; }}
.lp-tabel th {{ font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN}; }}
.lp-tabel th, .lp-tabel td {{ text-align: left; padding: {T.SP_2} {T.SP_2}; border-bottom: 1px solid {T.ANAK_BORDER}; }}
.lp-materi {{ list-style: none; padding: 0; margin: 0; display: grid; }}
.lp-materi li {{ display: grid; grid-template-columns: 1fr auto; grid-template-areas: "nm angka" "jalur jalur" "status status";
  gap: {T.SP_2} {T.SP_3}; align-items: center; padding: {T.SP_3} 0; border-top: 1px solid {T.ANAK_BORDER}; }}
.lp-materi li:first-child {{ border-top: 0; }}
.lp-nm {{ grid-area: nm; display: grid; gap: 2px; }}
.lp-nm b {{ font: 800 {T.UKURAN_BADAN_LAYAR}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lp-materi small {{ font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.lp-jalur {{ grid-area: jalur; display: block; width: 100%; max-width: 24rem; height: auto; }}
.lp-jalur-alas {{ fill: {T.ANAK_NETRAL_LATAR}; }}
.lp-jalur-bar-kuasai {{ fill: {T.LAPORAN_V3_HIJAU}; }}
.lp-jalur-bar-perlu {{ fill: {T.AKSEN_MURID_AMBER}; }}
.lp-jalur-awal {{ fill: {T.LATAR_KARTU}; stroke: {T.LAPORAN_V3_RATA}; stroke-width: 3; }}
.lp-jalur-akhir-kuasai {{ fill: {T.LAPORAN_V3_HIJAU}; stroke: {T.LATAR_KARTU}; stroke-width: 3; }}
.lp-jalur-akhir-perlu {{ fill: {T.AKSEN_MURID_AMBER}; stroke: {T.LATAR_KARTU}; stroke-width: 3; }}
.lp-angka {{ grid-area: angka; font: 800 {T.UKURAN_TEKS_LABEL}/1.2 {T.FONT_HEADLINE}; font-variant-numeric: tabular-nums;
  white-space: nowrap; color: {T.TEKS_JUDUL}; }}
.lp-status {{ grid-area: status; justify-self: start; padding: 3px {T.SP_3}; border-radius: {T.RADIUS_PIL};
  font: 700 {T.UKURAN_TEKS_META}/1.3 {T.FONT_HEADLINE}; background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; }}
.lp-s-kuasai {{ background: {T.ANAK_BAIK_LATAR}; color: {T.ANAK_BAIK_TEKS}; }}
.lp-s-perlu {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.lp-s-turun {{ background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; }}
.lp-leg {{ display: flex; flex-wrap: wrap; gap: {T.SP_1} {T.SP_4}; font-size: {T.UKURAN_TEKS_CATATAN}; color: {T.TEKS_VARIAN}; }}
.lp-leg span {{ display: inline-flex; align-items: center; gap: {T.SP_2}; }}
.lp-leg i {{ display: inline-block; width: 12px; height: 12px; border-radius: {T.RADIUS_BULAT}; }}
.lp-leg .lp-i-awal {{ background: {T.LATAR_KARTU}; border: 3px solid {T.LAPORAN_V3_RATA}; }}
.lp-leg .lp-i-kuasai {{ background: {T.LAPORAN_V3_HIJAU}; }}
.lp-leg .lp-i-perlu {{ background: {T.AKSEN_MURID_AMBER}; }}
.lp-tanggal {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; color: {T.TEKS_VARIAN}; }}
.lp-cetak {{ margin: 0; display: flex; justify-content: flex-end; }}
.lp-cetak .ortu-peta-cetak-st {{ display: inline-flex; align-items: center; gap: {T.SP_2}; white-space: nowrap; background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; border: 1px solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_PIL}; }}
.lp-grafik {{ display: block; width: 100%; height: auto; }}
.lp-grafik-kisi {{ stroke: {T.ANAK_BORDER}; stroke-width: 1; }}
.lp-grafik-garis {{ fill: none; stroke: {T.LAPORAN_V3_HIJAU}; stroke-width: 3; stroke-linecap: round; stroke-linejoin: round; }}
.lp-grafik-titik {{ fill: {T.LAPORAN_V3_HIJAU}; }}
.lp-grafik-nilai {{ font-family: {T.FONT_HEADLINE}; font-weight: 800; fill: {T.TEKS_JUDUL}; }}
.lp-grafik-label {{ fill: {T.TEKS_VARIAN}; }}
.lp-kotak-grafik {{ display: grid; gap: {T.SP_1}; padding: {T.SP_2} {T.SP_3}; background: {T.ANAK_LATAR_KARTU_HALUS};
  border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU}; }}
.lp-kotak-grafik > * {{ margin: 0; }}
.lp-kotak-grafik h3 {{ font: 700 {T.UKURAN_TEKS_CATATAN}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_VARIAN}; }}
.lp-legenda {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: {T.SP_2}; list-style: none; padding: 0; margin: 0; }}
.lp-legenda li {{ padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_LATAR_KARTU_HALUS};
  border: 1px solid {T.ANAK_BORDER}; font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.3; color: {T.TEKS_VARIAN}; }}
.lp-legenda b {{ display: block; font: 800 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lp-titik {{ display: inline-block; width: 10px; height: 10px; margin-right: 5px; border-radius: {T.RADIUS_BULAT}; }}
.lp-t-hijau {{ background: {T.LAPORAN_V3_HIJAU}; }}
.lp-t-amber {{ background: {T.AKSEN_MURID_AMBER}; }}
.lp-t-koral {{ background: {T.AKSEN_MURID_KORAL}; }}
.lp-hal2 {{ display: grid; gap: {T.SP_3}; }}
.lp-disclaimer {{ font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.lp-sr-only {{ position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden;
  clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }}
{lpb.GAYA_BAWAH}
@container (min-width: 20rem) {{
  .lp-skor {{ grid-template-columns: auto auto minmax(0, 1fr); align-items: center; }}
  .lp-naik {{ grid-column: auto; }}
}}
.lp-grafik-nanti {{ fill: {T.LATAR_KARTU}; stroke: {T.LAPORAN_V3_RATA}; stroke-width: 2; stroke-dasharray: 2 2; }}
.lp-grafik-putus {{ fill: none; stroke: {T.LAPORAN_V3_RATA}; stroke-width: 2; stroke-dasharray: 4 4; }}
@container (min-width: 30rem) {{
  .lp-materi li {{ grid-template-columns: minmax(7.5rem, 10.5rem) minmax(5rem, 1fr) 3.5rem 8.5rem;
    grid-template-areas: "nm jalur angka status"; }}
}}
@container lp-kartu (min-width: 40rem) {{
  .lp-atas {{ grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr); }}
  .lp-dua {{ grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }}
  .lp-atas .lp-sosok {{ grid-template-columns: 6.5rem minmax(0, 1fr); grid-template-areas: "img kepala" "img teks";
    align-content: center; align-items: start; }}
  .lp-atas .lp-maskot {{ width: 6.5rem; align-self: end; }}
}}
@page {{ size: A4 portrait; margin: 8mm; }}
@media print {{
  #{ID} {{ break-inside: avoid; }}
  .lp-sosok, .lp-materi li, .lp-kotak-grafik {{ break-inside: avoid; }}
  .lp-hal2 {{ break-before: page; }}
  .lp-cetak {{ display: none; }}
  /* CETAK-1: halaman 1 dipadatkan supaya "Perubahan per materi" tidak meluber ke halaman 2 dan total tetap 2 halaman. */
  .lp-kartu {{ gap: 5px; }}
  .lp-kepala {{ gap: 2px 8px; }}
  .lp-kepala h2 {{ font-size: 1.2rem; }}
  .lp-blok {{ padding: 5px 9px; gap: 3px; border-radius: 10px; }}
  .lp-sosok {{ grid-template-columns: 40px 1fr; gap: 3px 8px; }}
  .lp-maskot {{ width: 40px; }}
  .lp-kat-baru {{ font-size: 1.1rem; }}
  .lp-skor {{ grid-template-columns: 1fr 1fr auto; gap: 6px; align-items: center; }}
  .lp-naik {{ grid-column: auto; justify-self: stretch; padding-left: 4px; }}
  .lp-cincin {{ width: 3.4rem; height: 3.4rem; }}
  .lp-cincin b {{ font-size: 1.15rem; }}
  .lp-besar {{ font-size: 1.4rem; }}
  .lp-kotak-grafik {{ padding: 3px 7px; }}
  .lp-grafik {{ max-width: 280px; margin-inline: auto; }}
  .lp-materi li {{ padding: 4px 0; gap: 2px 8px; }}
  .lp-jalur {{ max-width: 16rem; }}
  .lp-legenda li {{ padding: 2px 5px; }}
  .lp-merek {{ display: flex; }}
  .lp-atas .lp-sosok {{ grid-template-columns: 40px 1fr; gap: 3px 8px; }}
  .lp-atas .lp-maskot {{ width: 40px; }}
  /* Halaman 2 dipadatkan: aspek satu baris, urutan/catatan/penutup ringkas (kasus terberat tetap 2 halaman). */
  .lp-hal2 {{ gap: 6px; }}
  .lp-dua {{ gap: 6px; }}
  .lp-aspek-daftar li {{ grid-template-columns: 5.5rem minmax(2.5rem, 1fr) 2.5rem 4.75rem;
    grid-template-areas: "nm jalur angka status"; padding: 2px 0; gap: 2px 6px; }}
  .lp-urutan {{ gap: 4px; }}
  .lp-urutan li {{ padding: 3px 8px; }}
  .lp-catatan {{ padding: 4px 8px; font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.4; }}
  .lp-penutup p {{ font-size: {T.UKURAN_BADAN_LAYAR}; }}
  .lp-ubin {{ gap: 4px; }}
  .lp-ubin li, .lp-penutup {{ padding: 4px 8px; }}
  .lp-maskot-penutup {{ width: 40px; }}
}}
"""



def _e(nilai) -> str:
    return html.escape(str(nilai))


def _tanggal(teks) -> str:
    """Tanggal WIB pendek "14 Nov" dari stempel waktu baku; kosong bila tidak terbaca."""
    if not isinstance(teks, str) or not teks:
        return ""
    try:
        nilai = h.tanggal_wib(teks)
    except (TypeError, ValueError):
        return ""
    return f"{nilai.day} {NAMA_BULAN[nilai.month - 1]}"


def _poin_grafik(data: dict) -> List[dict]:
    """Titik grafik: seluruh riwayat bila ada (sakelar lengkap), selain itu dua cek yang dibandingkan."""
    riwayat = (data.get("lengkap") or {}).get("riwayat") or []
    if len(riwayat) >= 2:
        return [{"skor": int(r["skor"]), "tanggal": _tanggal(r.get("waktu")), "label": str(r.get("label") or "")}
                for r in riwayat]
    awal, akhir = data["awal"], data["akhir"]
    return [{"skor": int(awal["skor"]), "tanggal": _tanggal(awal.get("selesai_pada")), "label": "Cek pertama"},
            {"skor": int(akhir["skor"]), "tanggal": _tanggal(akhir.get("selesai_pada")), "label": "Cek ulang"}]


def _grafik(data: dict, nama_anak: str) -> str:
    """Grafik garis riwayat skor + titik putus-putus "cek berikutnya" (mockup), SVG server-side tanpa JS."""
    poin = _poin_grafik(data)
    if len(poin) < 2:
        return ""
    jumlah = len(poin)
    kiri, kanan = 30, 286
    nilai = [p["skor"] for p in poin]
    bawah, atas = min(nilai) - 5, max(nilai) + 5
    rentang = max(1, atas - bawah)

    def _x(i: int) -> float:
        return kiri + (kanan - kiri) * i / jumlah  # slot terakhir = cek berikutnya

    def _y(skor: int) -> float:
        return 50 - (max(bawah, min(atas, skor)) - bawah) / rentang * 32

    isi = []
    for i, p in enumerate(poin):
        x, y = _x(i), _y(p["skor"])
        label = p["tanggal"] or (p["label"] if i in (0, jumlah - 1) else f"Cek {i + 1}")
        isi.append(f'<circle class="lp-grafik-titik" cx="{x:.1f}" cy="{y:.1f}" r="4"/>'
                   f'<text class="lp-grafik-nilai" x="{x:.1f}" y="{y - 10:.1f}" text-anchor="middle" '
                   f'font-size="12">{p["skor"]}</text>'
                   f'<text class="lp-grafik-label" x="{x:.1f}" y="68" text-anchor="middle" font-size="10">'
                   f'{_e(label)}</text>')
    xn, yn = _x(jumlah), _y(poin[-1]["skor"]) - 8
    nanti = (f'<line class="lp-grafik-putus" x1="{_x(jumlah - 1):.1f}" y1="{_y(poin[-1]["skor"]):.1f}" x2="{xn:.1f}" '
             f'y2="{yn:.1f}"/><ellipse class="lp-grafik-nanti" cx="{xn:.1f}" cy="{yn:.1f}" rx="4" ry="4"/>'
             f'<text class="lp-grafik-label" x="{min(xn + 18, 316):.1f}" y="68" text-anchor="end" font-size="10">'
             f'{_e(COPY_GRAFIK_NANTI)}</text>')
    garis = " ".join(f"{_x(i):.1f},{_y(p['skor']):.1f}" for i, p in enumerate(poin))
    aria = "; ".join(f"{p['tanggal'] or p['label']} skor {p['skor']}" for p in poin)
    return (f'<div class="lp-kotak-grafik"><h3 class="funnel-sub-judul-st">{_e(COPY_GRAFIK)}</h3>'
            f'<svg class="lp-grafik" viewBox="0 0 320 74" role="img" aria-label="{_e(aria)}">'
            f'<title>{_e(aria)}</title>'
            f'<line class="lp-grafik-kisi" x1="{kiri}" y1="56" x2="{kanan}" y2="56"/>'
            f'<polyline class="lp-grafik-garis" points="{garis}"/>{"".join(isi)}{nanti}</svg>'
            f'<p class="ortu-catatan-st">{_e(COPY_GRAFIK_KET % nama_anak)}</p></div>')


def _legenda(per_materi: Optional[dict]) -> str:
    """Hitungan kategori per materi awal -> akhir (4 soal per materi): Dikuasai, Perlu diperkuat, Belum dikuasai."""
    baris = (per_materi or {}).get("baris") or []
    if not baris:
        return ""
    kelompok = (("Dikuasai", "lp-t-hijau", lambda b: b["akhir"] >= b["total"], lambda b: b["awal"] >= b["total"]),
                ("Perlu diperkuat", "lp-t-amber", lambda b: 0 < b["akhir"] < b["total"], lambda b: 0 < b["awal"] < b["total"]),
                ("Belum dikuasai", "lp-t-koral", lambda b: b["akhir"] == 0, lambda b: b["awal"] == 0))
    butir = "".join(f'<li><i class="lp-titik {titik}"></i>{_e(nama)} <b>{sum(1 for b in baris if awal(b))} → {sum(1 for b in baris if kini(b))}</b></li>'
                    for nama, titik, kini, awal in kelompok)
    return f'<ul class="lp-legenda">{butir}</ul>'


def _kelas(data: dict) -> Optional[int]:
    nilai = data.get("kelas") or (data.get("per_materi") or {}).get("kelas")
    try:
        return int(nilai) if nilai else None
    except (TypeError, ValueError):
        return None


def _tanggal_baris(data: dict) -> str:
    """Baris "Cek 14 Nov → cek ulang 26 Des · setelah N sesi bersama <guru> · Kelas K SD"; kosong bila tanggal kosong."""
    awal, akhir = _tanggal(data["awal"].get("selesai_pada")), _tanggal(data["akhir"].get("selesai_pada"))
    if not awal or not akhir:
        return ""
    sesi = (data.get("paket") or {}).get("jumlah")
    try:
        ekor = f" · setelah {int(sesi)} sesi" if sesi is not None else ""
    except (TypeError, ValueError):
        ekor = ""
    if ekor and data.get("guru"):
        ekor += f' bersama {data["guru"]}'
    kelas = _kelas(data)
    if kelas:
        ekor += f" · Kelas {kelas} {'SD' if kelas <= 6 else 'SMP'}"
    return f'<p class="lp-tanggal">Cek {_e(awal)} → cek ulang {_e(akhir)}{_e(ekor)}</p>'


def _tombol_cetak() -> str:
    """Tombol "Unduh PDF" = dialog cetak browser lewat SKRIP_CETAK (berhash CSP); tanpa JS tombol disembunyikan."""
    return (f'<p class="lp-cetak"><button type="button" class="ortu-peta-cetak-st" data-peta-cetak>'
            f'{IKON_CETAK}{_e(COPY_CETAK)}</button></p>{NOSCRIPT_CETAK}')


def teks_selisih(awal: int, akhir: int) -> str:
    beda = akhir - awal
    if beda > 0:
        return f"Naik {beda} poin dari cek pertama."
    if beda < 0:
        return f"Turun {-beda} poin dari cek pertama. Guru akan membahas bagian yang perlu diulang."
    return "Sama dengan cek pertama."


def kelompok_materi(awal: dict, akhir: dict) -> dict:
    """`naik` = dulu perlu, sekarang kuat; `masih` = masih perlu; `kuat` = kuat sekarang (selain yang naik)."""
    naik = [m for m in akhir["kuat"] if m in awal["perlu"]]
    return {"naik": naik, "masih": list(akhir["perlu"]), "kuat": [m for m in akhir["kuat"] if m not in naik]}


def _jalur(awal: int, akhir: int, total: int) -> str:
    return lpb.jalur(awal, akhir, total)


def _kelas_status(status: str) -> str:
    if status in (lpm.STATUS_DIKUASAI, STATUS_TETAP_KUAT):
        return "lp-s-kuasai"
    if status in (lpm.STATUS_TERBENTUK, lpm.STATUS_IKUT_NAIK):
        return "lp-s-perlu"
    return "lp-s-turun" if status == lpm.STATUS_TURUN else ""


STATUS_TETAP_KUAT = "Tetap kuat"
COPY_KUAT_SEJAK_AWAL = "Sudah kuat sejak awal"


def _baris_materi(b: dict) -> str:
    """Satu materi. Penuh di kedua cek = "Tetap kuat" (ambang dikuasai tetap 4/4 dari `lpm`)."""
    status, kecil = b["status"], b["dilatih"] or ""
    if int(b["awal"]) >= int(b["total"]) and int(b["akhir"]) >= int(b["total"]):
        status = STATUS_TETAP_KUAT
        if not kecil or kecil == lpm.COPY_BELUM_DILATIH:
            kecil = COPY_KUAT_SEJAK_AWAL
    return lpb.baris_db(b["materi"], kecil, b["awal"], b["akhir"], b["total"], status, _kelas_status(status))


COPY_LEG_AWAL = "Cek pertama"
COPY_LEG_KUASAI = "Cek ulang, dikuasai"
COPY_LEG_PERLU = "Cek ulang, perlu diperkuat"


def _per_materi(data: dict) -> str:
    """Perubahan per materi: "Dilatih di sesi N–M", benar awal -> akhir dari 4, jalur, status. Kosong bila tak ada."""
    per_materi = data.get("per_materi")
    if not per_materi:
        return ""
    t1, t2 = _tanggal(data["awal"].get("selesai_pada")), _tanggal(data["akhir"].get("selesai_pada"))
    sub = "Soal benar dari 4 soal per materi."
    if t1 and t2:
        sub += f" Titik abu-abu = cek {t1}, titik berwarna = cek ulang {t2}."
    leg_awal = f"Cek {t1}" if t1 else COPY_LEG_AWAL
    butir = "".join(_baris_materi(b) for b in per_materi["baris"])
    legenda = (f'<div class="lp-leg"><span><i class="lp-i-awal"></i>{_e(leg_awal)}</span>'
               f'<span><i class="lp-i-kuasai"></i>{_e(COPY_LEG_KUASAI)}</span>'
               f'<span><i class="lp-i-perlu"></i>{_e(COPY_LEG_PERLU)}</span></div>')
    return (f'<section class="lp-blok" aria-labelledby="lp-h-materi"><h3 id="lp-h-materi">Perubahan per materi</h3>'
            f'<p class="lp-sub">{_e(sub)}</p><ul class="lp-materi">{butir}</ul>{legenda}</section>')


def _benar(per_materi: Optional[dict]) -> Optional[tuple]:
    """(benar awal, benar akhir, total soal) dari baris per materi (blueprint 20 soal); None bila tak ada."""
    baris = (per_materi or {}).get("baris") or []
    if not baris:
        return None
    return (sum(int(b["awal"]) for b in baris), sum(int(b["akhir"]) for b in baris), sum(int(b["total"]) for b in baris))


def _masih(data: dict, materi: dict) -> List[str]:
    """Materi yang belum dikuasai untuk urutan berikutnya. Dengan per materi: SEMUA baris di bawah 4/4 (ringkasan cek
    hanya memuat maksimal dua butir di bawah ambang perlu, jadi materi 3/4 bisa hilang), urut ringkasan "perlu" dulu."""
    baris = (data.get("per_materi") or {}).get("baris")
    if not baris:
        return list(materi["masih"])
    belum = [b["materi"] for b in baris if b["akhir"] < b["total"]]
    return [m for m in materi["masih"] if m in belum] + [m for m in belum if m not in materi["masih"]]


def _dikuasai_baru(data: dict, materi: dict) -> List[str]:
    """Materi yang dulu belum penuh dan sekarang dikuasai (per materi bila ada, selain itu ringkasan kuat/perlu)."""
    baris = (data.get("per_materi") or {}).get("baris")
    if baris:
        return [b["materi"] for b in baris if b["akhir"] >= b["total"] > b["awal"]]
    return list(materi["naik"])


def _sosok(data: dict, materi: dict, nama_anak: str) -> str:
    """Kartu sapaan: maskot, "Perubahan setelah N sesi", kategori lama -> baru, kalimat berpola dari data."""
    awal, akhir = data["awal"], data["akhir"]
    try:
        gelembung = f'Perubahan setelah {int((data.get("paket") or {})["jumlah"])} sesi'
    except (KeyError, TypeError, ValueError):
        gelembung = "Perubahan setelah satu paket"
    baris = (data.get("per_materi") or {}).get("baris")
    kalimat = []
    if baris:
        baru = _dikuasai_baru(data, materi)
        if baru:
            kalimat.append(f"{lpb.gabung(baru)} yang dulu belum dikuasai sekarang benar semua.")
        lanjut = []
        terbentuk = [b["materi"] for b in baris if b["status"] == lpm.STATUS_TERBENTUK]
        if terbentuk:
            lanjut.append(f"{lpb.gabung(terbentuk)} mulai terbentuk")
        if lpb.tebak_hilang((data.get("lengkap") or {}).get("perilaku")):
            lanjut.append(f"{_e(nama_anak)} tidak lagi menebak asal")
        if lanjut:
            teks = ", dan ".join(lanjut) + "."
            kalimat.append(teks[:1].upper() + teks[1:])
    elif materi["naik"]:
        kalimat.append(f'{lpb.gabung(materi["naik"])} yang dulu perlu dilatih sekarang sudah kuat.')
    isi = " ".join(kalimat) or _e(teks_selisih(int(awal["skor"]), int(akhir["skor"])))
    maskot = brand.maskot("merayakan", 96, kelas="lp-maskot")
    return (f'<div class="lp-blok lp-sosok">{maskot}<div class="lp-sosok-kepala"><span class="lp-gelembung">{_e(gelembung)}</span>'
            f'<p class="lp-kat"><span class="lp-kat-lama">{_e(awal["kategori"])}</span><span aria-hidden="true">→</span>'
            f'<span class="lp-kat-baru">{_e(akhir["kategori"])}</span></p></div><p class="lp-sosok-teks">{isi}</p></div>')


def _cincin(skor: int, kelas: str, label: str, tanggal: str) -> str:
    """Donat skor 0-100 (SVG server-side): alas + busur berisi, angka di tengah, tanggal di bawah (mockup)."""
    isi = round(max(0, min(100, int(skor))) / 100 * PANJANG_CINCIN, 2)
    return (f'<div class="lp-cincin-kolom {kelas}"><div class="lp-cincin">'
            '<svg viewBox="0 0 36 36" aria-hidden="true" focusable="false">'
            '<ellipse class="lp-cincin-alas" cx="18" cy="18" rx="14" ry="14"/>'
            f'<ellipse class="lp-cincin-isi" cx="18" cy="18" rx="14" ry="14" stroke-dasharray="{isi} {PANJANG_CINCIN}"/>'
            f'</svg><span><b>{int(skor)}</b><small>/100</small></span></div>'
            f'<p class="lp-cincin-ket"><span class="lp-sr-only">{_e(label)} </span>{_e(tanggal or label)}</p></div>')


def _kalimat_benar(data: dict) -> str:
    """"Soal benar naik dari 5 menjadi 12 dari 20." bila jumlah benar tersedia; selain itu kalimat selisih skor."""
    benar = _benar(data.get("per_materi"))
    if benar is None:
        return f'<strong>{_e(teks_selisih(int(data["awal"]["skor"]), int(data["akhir"]["skor"])))}</strong>'
    a, b, total = benar
    if b > a:
        return f"Soal benar naik dari <b>{a}</b> menjadi <b>{b}</b> dari {total}."
    if b < a:
        return f"Soal benar turun dari <b>{a}</b> menjadi <b>{b}</b> dari {total}."
    return f"Soal benar tetap <b>{b}</b> dari {total}."


def _blok_skor(data: dict, nama_anak: str) -> str:
    awal, akhir = data["awal"], data["akhir"]
    beda = int(akhir["skor"]) - int(awal["skor"])
    besar = f"+{beda} poin" if beda > 0 else (f"−{-beda} poin" if beda < 0 else "Sama")
    kelas_besar = " lp-turun" if beda < 0 else ""
    return ('<div class="lp-blok lp-blok-skor"><div class="lp-skor">'
            + _cincin(awal["skor"], "lp-lama", COPY_LEG_AWAL, _tanggal(awal.get("selesai_pada")))
            + _cincin(akhir["skor"], "lp-baru", "Cek ulang", _tanggal(akhir.get("selesai_pada")))
            + f'<div class="lp-naik"><span class="lp-besar{kelas_besar}">{_e(besar)}</span>'
            f'<p>{_kalimat_benar(data)}</p></div></div>'
            + _grafik(data, nama_anak) + _legenda(data.get("per_materi")) + '</div>')


def _kepala(data: dict, nama_anak: str, kode_murid: Optional[str]) -> str:
    merek = (f'<span class="lp-merek">{brand.mark("topbar")}<span>{_e(T.NAMA_PRODUK)}'
             f'<small>Jago karena tahu caranya</small></span></span>')
    return (f'<div class="lp-kepala">{merek}<div><h2 id="judul-perkembangan">{JUDUL} <span>{_e(nama_anak)}</span></h2>'
            + (f'<p class="ortu-catatan-st">Kode murid: {_e(kode_murid)}</p>' if kode_murid else "")
            + _tanggal_baris(data) + '</div>' + _tombol_cetak() + '</div>')


def _disclaimer(data: dict, catatan) -> str:
    t1, t2 = _tanggal(data["awal"].get("selesai_pada")), _tanggal(data["akhir"].get("selesai_pada"))
    benar = _benar(data.get("per_materi"))
    rinci = []
    if benar is not None:
        rinci.append(f"{benar[2]} soal")
    if t1 and t2:
        rinci.append(f"{t1} dan {t2}")
    kurung = f" ({', '.join(rinci)})" if rinci else ""
    guru = " ditambah catatan guru" if catatan else ""
    return f"Laporan otomatis dari dua kali cek kemampuan{kurung}{guru}. {COPY_DISCLAIMER}"


def kartu_html(data: Optional[dict], nama_anak: str, kode_murid: Optional[str] = None) -> str:
    """Kartu laporan, atau "" bila belum ada cek ulang berskor. Susunan mengikuti mockup Ruang Kerja 4 Des 2026.

    Halaman 1 cetak: kepala, perubahan + skor, per materi. Halaman 2 (`lp-hal2`): aspek | perilaku (bila `lengkap`),
    kartu guru | urutan belajar, penutup."""
    if data is None:
        return ""
    awal, akhir = data["awal"], data["akhir"]
    materi = kelompok_materi(awal["ringkasan"], akhir["ringkasan"])
    lengkap = data.get("lengkap") or {}
    per_materi = data.get("per_materi")
    dua_atas = lpb.aspek(lengkap.get("aspek")) + lpb.perilaku(lengkap.get("perilaku"))
    selesai = _dikuasai_baru(data, materi)
    berikutnya = (per_materi or {}).get("berikutnya")
    dua_bawah = (lpb.kartu_guru(data["paket"], data.get("guru"), nama_anak, lengkap.get("catatan"), not per_materi)
                 + lpb.urutan(selesai, _masih(data, materi), berikutnya, _kelas(data)))
    hal2 = ((f'<div class="lp-dua">{dua_atas}</div>' if dua_atas else "") + f'<div class="lp-dua">{dua_bawah}</div>'
            + lpb.penutup(nama_anak, selesai, int(akhir["skor"]) - int(awal["skor"]), lengkap.get("perilaku")))
    return (f'<style>{GAYA}</style><section class="ortu-kartu-st lp-kartu" id="{ID}" aria-labelledby="judul-perkembangan">'
            + _kepala(data, nama_anak, kode_murid)
            + f'<div class="lp-atas">{_sosok(data, materi, nama_anak)}{_blok_skor(data, nama_anak)}</div>'
            + _per_materi(data) + f'<div class="lp-hal2">{hal2}</div>'
            + f'<p class="lp-disclaimer">{_e(_disclaimer(data, lengkap.get("catatan")))}</p>'
            + f'<script>{SKRIP_CETAK}</script></section>')

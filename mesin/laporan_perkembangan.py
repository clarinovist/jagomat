"""Kartu "Laporan Perkembangan" di halaman orang tua (Fase 2): cek pertama vs cek ulang setelah paket + ringkasan paket.

Data dari `cek_ulang.laporan` (skor, kategori, ringkasan nama materi kedua cek, snapshot paket, nama guru paket). Sejak Fase 7 (sakelar
`laporan_lengkap_aktif`) kunci `lengkap` dari `laporan_perkembangan_data` menambah halaman 2 cetak: riwayat skor semua
cek, aspek berpikir (hanya bila kedua cek 20 soal), perilaku belajar, dan catatan guru akhir paket (bila sudah diisi). Tanpa kunci, jawaban, malrule,
atau kode diagnosis. Tampil di `/murid/orang-tua` dan `/ortu/<token>` (keduanya halaman orang tua, PIN tirai berlaku di
akun murid). Cetak = dialog cetak browser (CSS print), tanpa JS. Semua teks di-escape.
"""
from __future__ import annotations

import html
from datetime import datetime
from typing import List, Optional

import brand
import design_tokens as T
import harian_langganan_dasar as h
import laporan_perkembangan_materi as lpm
import lencana_les
from peta_browser import SKRIP_CETAK

ID = "ortu-perkembangan"
JUDUL = "Laporan Perkembangan"
NAMA_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
COPY_CETAK = "Cetak / simpan PDF"
COPY_PENUTUP = ("Terima kasih sudah menemani belajar. Perubahan kecil yang konsisten lebih berarti daripada satu angka: "
                "pakai laporan ini untuk memilih langkah berikutnya, bukan untuk melabeli anak.")
COPY_DISCLAIMER = ("Laporan otomatis dari dua kali cek kemampuan. Hasil ini membaca pola dari soal yang dikerjakan, "
                   "bukan ujian menyeluruh atau tes psikologi.")
COPY_GRAFIK = "Riwayat skor"
COPY_GRAFIK_KET = "Garis ini bertambah setiap kali anak cek ulang."
NOSCRIPT_CETAK = "<noscript><style>.lp-cetak{display:none}</style></noscript>"
PANJANG_CINCIN = 87.96  # keliling lingkaran r=14
GAYA = f"""
.lp-kartu {{ background: none; border: 0; padding: 0; gap: {T.SP_3}; }}
.lp-kepala {{ display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: {T.SP_3}; }}
.lp-kepala > div {{ display: grid; gap: {T.SP_1}; min-width: 0; }}
.lp-kepala h2 {{ margin: 0; font: 800 {T.UKURAN_JUDUL_STITCH}/1.2 {T.FONT_HEADLINE}; letter-spacing: -.02em; }}
.lp-kepala p {{ margin: 0; }}
.lp-blok {{ display: grid; gap: {T.SP_2}; padding: {T.SP_3} {T.SP_4}; background: {T.LATAR_KARTU};
  border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; min-width: 0; }}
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
.lp-daftar {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; list-style: none; margin: 0; padding: 0; }}
.lp-daftar li {{ padding: 3px {T.SP_3}; border-radius: {T.RADIUS_PIL}; background: {T.ANAK_AKSEN_LATAR}; color: {T.TEKS_JUDUL};
  font: 700 {T.UKURAN_TEKS_CATATAN}/1.4 {T.FONT_HEADLINE}; }}
.lp-riwayat {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; list-style: none; padding: 0; margin: 0; }}
.lp-riwayat li {{ padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KARTU}; background: {T.ANAK_LATAR_KARTU_HALUS};
  border: 1px solid {T.ANAK_BORDER}; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.lp-riwayat b {{ display: block; font: 800 {T.UKURAN_BAGIAN_DEWASA}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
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
.lp-catatan {{ white-space: pre-line; margin: 0; padding: 2px 0 2px {T.SP_3}; border-left: 3px solid {T.AKSEN_MURID_UTAMA};
  color: {T.TEKS_JUDUL}; }}
.lp-tanggal {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; color: {T.TEKS_VARIAN}; }}
.lp-cetak {{ margin: 0; display: flex; justify-content: flex-end; }}
.lp-cetak .ortu-peta-cetak-st {{ white-space: nowrap; background: {T.LATAR_KARTU}; color: {T.TEKS_JUDUL}; border: 1px solid {T.ANAK_BORDER};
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
.lp-penutup {{ margin: 0; }}
.lp-disclaimer {{ font-size: {T.UKURAN_TEKS_CATATAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.lp-aspek-daftar {{ list-style: none; padding: 0; margin: 0; display: grid; gap: {T.SP_2}; }}
.lp-aspek-baris {{ display: grid; grid-template-columns: minmax(0, 1fr) 150px auto; gap: {T.SP_2} {T.SP_3};
  align-items: center; }}
.lp-aspek-nama {{ font: 700 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.lp-aspek-angka {{ font: 700 {T.UKURAN_TEKS_LABEL}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL};
  font-variant-numeric: tabular-nums; white-space: nowrap; }}
.lp-aspek-svg {{ display: block; width: 100%; max-width: 24rem; height: auto; }}
.lp-aspek-garis {{ stroke: {T.LAPORAN_V3_RATA}; stroke-width: 4; stroke-linecap: round; }}
.lp-aspek-awal {{ fill: {T.LATAR_KARTU}; stroke: {T.LAPORAN_V3_RATA}; stroke-width: 3; }}
.lp-aspek-akhir-kuasai {{ fill: {T.LAPORAN_V3_HIJAU}; stroke: {T.LATAR_KARTU}; stroke-width: 3; }}
.lp-aspek-akhir-perlu {{ fill: {T.AKSEN_MURID_AMBER}; stroke: {T.LATAR_KARTU}; stroke-width: 3; }}
.lp-sr-only {{ position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden;
  clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }}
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
  .lp-lain {{ display: block; column-count: 2; column-gap: 18px; }}
  .lp-lain > * {{ break-inside: avoid; }}
  .lp-lain h3 {{ margin: 0 0 2px; break-after: avoid; }}
  .lp-aspek-daftar {{ display: none; }}
  .lp-sr-only {{ position: static; width: auto; height: auto; margin: 0; overflow: visible; clip: auto;
    white-space: normal; }}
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


def _grafik(data: dict) -> str:
    """Grafik garis riwayat skor, SVG server-side tanpa JS (mockup 28 Nov 2026)."""
    poin = _poin_grafik(data)
    if len(poin) < 2:
        return ""
    jumlah = len(poin)
    kiri, kanan = 36, 288
    nilai = [p["skor"] for p in poin]
    bawah = min(nilai) - 5
    atas = max(nilai) + 5
    rentang = max(1, atas - bawah)

    def _x(i: int) -> float:
        return kiri + (kanan - kiri) * i / (jumlah - 1)

    def _y(skor: int) -> float:
        return 92 - (max(bawah, min(atas, skor)) - bawah) / rentang * 64

    isi = []
    for i, p in enumerate(poin):
        x, y = _x(i), _y(p["skor"])
        label = p["tanggal"] or (p["label"] if i in (0, jumlah - 1) else f"Cek {i + 1}")
        isi.append(f'<circle class="lp-grafik-titik" cx="{x:.1f}" cy="{y:.1f}" r="4"/>'
                   f'<text class="lp-grafik-nilai" x="{x:.1f}" y="{y - 10:.1f}" text-anchor="middle" '
                   f'font-size="12">{p["skor"]}</text>'
                   f'<text class="lp-grafik-label" x="{x:.1f}" y="110" text-anchor="middle" font-size="10">'
                   f'{_e(label)}</text>')
    garis = " ".join(f"{_x(i):.1f},{_y(p['skor']):.1f}" for i, p in enumerate(poin))
    aria = "; ".join(f"{p['tanggal'] or p['label']} skor {p['skor']}" for p in poin)
    return (f'<div class="lp-kotak-grafik"><h3 class="funnel-sub-judul-st">{_e(COPY_GRAFIK)}</h3>'
            f'<svg class="lp-grafik" viewBox="0 0 320 120" role="img" aria-label="{_e(aria)}">'
            f'<title>{_e(aria)}</title>'
            f'<line class="lp-grafik-kisi" x1="{kiri}" y1="92" x2="{kanan}" y2="92"/>'
            f'<polyline class="lp-grafik-garis" points="{garis}"/>{"".join(isi)}</svg>'
            f'<p class="ortu-catatan-st">{_e(COPY_GRAFIK_KET)}</p></div>')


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


def _tanggal_baris(data: dict) -> str:
    """Baris "Cek 14 Nov → cek ulang 26 Des · setelah N sesi"; kosong bila tanggal tidak terbaca."""
    awal, akhir = _tanggal(data["awal"].get("selesai_pada")), _tanggal(data["akhir"].get("selesai_pada"))
    if not awal or not akhir:
        return ""
    sesi = (data.get("paket") or {}).get("jumlah")
    try:
        ekor = f" · setelah {int(sesi)} sesi" if sesi is not None else ""
    except (TypeError, ValueError):
        ekor = ""
    return f'<p class="lp-tanggal">Cek {_e(awal)} → cek ulang {_e(akhir)}{_e(ekor)}</p>'


def _tombol_cetak() -> str:
    """Tombol cetak memakai SKRIP_CETAK yang sudah disetujui (berhash CSP); tanpa JS tombol disembunyikan."""
    return (f'<p class="lp-cetak"><button type="button" class="ortu-peta-cetak-st" data-peta-cetak>'
            f'{_e(COPY_CETAK)}</button></p>{NOSCRIPT_CETAK}')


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


def _daftar(judul: str, isi: List[str]) -> str:
    if not isi:
        return ""
    butir = "".join(f"<li>{_e(m)}</li>" for m in isi)
    return f'<h3 class="funnel-sub-judul-st">{_e(judul)}</h3><ul class="lp-daftar">{butir}</ul>'


def _paket(paket: dict, guru: Optional[str] = None) -> str:
    bagian = [f'Hadir {int(paket["hadir"])} dari {int(paket["jumlah"])} pertemuan']
    if paket["tugas"]:
        bagian.append(f'tugas dikirim {int(paket["tugas_terkirim"])} dari {int(paket["tugas"])}')
    bagian.append(f'{int(paket["bintang"])} bintang')
    teks = "; ".join(bagian) + "."
    lencana = [lencana_les.nama(k) for k in paket["lencana"] if k in lencana_les.NAMA]
    baris_lencana = f'<p>Lencana: {_e(", ".join(lencana))}.</p>' if lencana else ""
    baris_guru = f'<p>Guru: {_e(guru)}</p>' if guru else ""
    return (f'<h3 class="funnel-sub-judul-st">Selama paket</h3><p>{_e(teks)}</p>{baris_guru}{baris_lencana}'
            + _daftar("Materi yang dilatih di les", list(paket["topik"])))


def _jalur(awal: int, akhir: int, total: int) -> str:
    """Jalur geser awal -> akhir dalam SVG server-side (tanpa JS dan tanpa atribut gaya): titik awal berongga, titik akhir
    berwarna (hijau bila dikuasai, amber bila belum). Angkanya ada di teks, jadi SVG hanya hiasan."""
    total = max(1, int(total))

    def _x(n: int) -> float:
        return 10 + 300 * max(0, min(total, int(n))) / total
    kuasai = int(akhir) >= total
    kiri, kanan = sorted((_x(awal), _x(akhir)))
    bar = (f'<rect class="{"lp-jalur-bar-kuasai" if kuasai else "lp-jalur-bar-perlu"}" x="{kiri:.1f}" y="7" '
           f'width="{kanan - kiri:.1f}" height="8" rx="4"/>' if kanan > kiri else "")
    return ('<svg class="lp-jalur" viewBox="0 0 320 22" aria-hidden="true" focusable="false">'
            '<rect class="lp-jalur-alas" x="10" y="7" width="300" height="8" rx="4"/>' + bar
            + f'<ellipse class="lp-jalur-awal" cx="{_x(awal):.1f}" cy="11" rx="7" ry="7"/>'
            f'<ellipse class="{"lp-jalur-akhir-kuasai" if kuasai else "lp-jalur-akhir-perlu"}" cx="{_x(akhir):.1f}" '
            'cy="11" rx="7" ry="7"/></svg>')


def _kelas_status(status: str) -> str:
    if status == lpm.STATUS_DIKUASAI:
        return "lp-s-kuasai"
    if status in (lpm.STATUS_TERBENTUK, lpm.STATUS_IKUT_NAIK):
        return "lp-s-perlu"
    return "lp-s-turun" if status == lpm.STATUS_TURUN else ""


def _baris_materi(b: dict) -> str:
    kecil = f'<small>{_e(b["dilatih"])}</small>' if b["dilatih"] else ""
    return (f'<li><span class="lp-nm"><b>{_e(b["materi"])}</b>{kecil}</span>'
            f'<span class="lp-angka">{int(b["awal"])} → {int(b["akhir"])} dari {int(b["total"])}</span>'
            f'{_jalur(b["awal"], b["akhir"], b["total"])}'
            f'<span class="lp-status {_kelas_status(b["status"])}">{_e(b["status"])}</span></li>')


COPY_LEG_AWAL = "Cek pertama"
COPY_LEG_KUASAI = "Cek ulang, dikuasai"
COPY_LEG_PERLU = "Cek ulang, perlu diperkuat"


def _per_materi(per_materi: Optional[dict]) -> str:
    """Perubahan per materi (Fase C): "Dilatih di sesi N–M", benar awal -> akhir dari 4, jalur, status. Kosong bila tak ada."""
    if not per_materi:
        return ""
    butir = "".join(_baris_materi(b) for b in per_materi["baris"])
    legenda = (f'<div class="lp-leg"><span><i class="lp-i-awal"></i>{_e(COPY_LEG_AWAL)}</span>'
               f'<span><i class="lp-i-kuasai"></i>{_e(COPY_LEG_KUASAI)}</span>'
               f'<span><i class="lp-i-perlu"></i>{_e(COPY_LEG_PERLU)}</span></div>')
    return (f'<div class="lp-blok"><h3 class="funnel-sub-judul-st">Perubahan per materi</h3>'
            f'<p class="ortu-catatan-st">Soal benar dari 4 soal per materi: cek pertama → cek ulang.</p>'
            f'<ul class="lp-materi">{butir}</ul>{legenda}</div>')


def _cek_berikutnya(per_materi: Optional[dict]) -> str:
    if not per_materi:
        return ""
    return f'<p><strong>Cek ulang berikutnya:</strong> {_e(per_materi["berikutnya"])}</p>'


def _riwayat(riwayat) -> str:
    if len(riwayat) < 2:
        return ""
    butir = "".join(f'<li>{_e(r["label"])}<b>{int(r["skor"])}</b></li>' for r in riwayat)
    return f'<h3 class="funnel-sub-judul-st">Riwayat skor semua cek</h3><ul class="lp-riwayat">{butir}</ul>'


def _dumbbell(awal: int, akhir: int, total: int) -> str:
    """Dumbbell awal -> akhir untuk satu aspek: titik awal berongga, titik akhir berwarna, garis penghubung.

    Angka ada di teks; SVG hanya hiasan (aria-hidden). Skala memakai total terbesar kedua cek.
    """
    total = max(1, int(total))

    def _x(n: int) -> float:
        return 10 + 300 * max(0, min(total, int(n))) / total

    kiri, kanan = sorted((_x(awal), _x(akhir)))
    garis = (f'<line class="lp-aspek-garis" x1="{kiri:.1f}" y1="11" x2="{kanan:.1f}" y2="11"/>'
             if kanan > kiri else "")
    kelas_akhir = "lp-aspek-akhir-kuasai" if int(akhir) >= total else "lp-aspek-akhir-perlu"
    return ('<svg class="lp-aspek-svg" viewBox="0 0 320 22" aria-hidden="true" focusable="false">' + garis
            + f'<ellipse class="lp-aspek-awal" cx="{_x(awal):.1f}" cy="11" rx="7" ry="7"/>'
            f'<ellipse class="{kelas_akhir}" cx="{_x(akhir):.1f}" cy="11" rx="7" ry="7"/></svg>')


def _aspek(aspek) -> str:
    if not aspek:
        return ""
    from peta_aspek import NAMA_TINGKAT
    awal, akhir = aspek
    teks, visual = [], []
    for a, b in zip(awal, akhir):
        if not (a["total"] or b["total"]):
            continue
        nama = NAMA_TINGKAT.get(a["tingkat"], a["tingkat"])
        teks.append(f'<tr><td>{_e(nama)}</td><td>{a["benar"]}/{a["total"]}</td>'
                    f'<td>{b["benar"]}/{b["total"]}</td></tr>')
        total = max(int(a["total"]), int(b["total"]), 1)
        visual.append(f'<li class="lp-aspek-baris"><span class="lp-aspek-nama">{_e(nama)}</span>'
                      f'{_dumbbell(a["benar"], b["benar"], total)}'
                      f'<span class="lp-aspek-angka">{a["benar"]}/{a["total"]} → {b["benar"]}/{b["total"]}</span></li>')
    if not teks:
        return ""
    tabel = ('<table class="lp-tabel lp-sr-only"><thead><tr><th>Aspek</th>'
             f'<th>Cek pertama</th><th>Cek ulang</th></tr></thead><tbody>{"".join(teks)}</tbody></table>')
    daftar = f'<ul class="lp-aspek-daftar" aria-hidden="true">{"".join(visual)}</ul>'
    return ('<h3 class="funnel-sub-judul-st">Aspek berpikir</h3>' + daftar + tabel)


def _durasi_teks(detik) -> str:
    """Detik menjadi teks ramah ("12 menit 5 detik"); None/tak terbaca = "-" (tanpa perkiraan)."""
    if detik is None:
        return "-"
    try:
        total = int(detik)
    except (TypeError, ValueError):
        return "-"
    if total < 0:
        return "-"
    menit, sisa = divmod(total, 60)
    if menit and sisa:
        return f"{menit} menit {sisa} detik"
    if menit:
        return f"{menit} menit"
    return f"{sisa} detik"


def _perilaku(perilaku) -> str:
    if not perilaku:
        return ""
    from peta_v3_perilaku import _kalimat_periksa

    awal, akhir = perilaku

    def _rata(p) -> str:
        return "-" if p.get("rata_detik") is None else "%d detik" % p["rata_detik"]

    def _kali(p) -> str:
        return "%d kali" % int(p.get("ganti") or 0)

    baris = (f'<tr><td>Soal dilewati</td><td>{awal["dilewati"]}</td><td>{akhir["dilewati"]}</td></tr>'
             f'<tr><td>Rata-rata waktu per soal</td><td>{_rata(awal)}</td><td>{_rata(akhir)}</td></tr>'
             f'<tr><td>Jawaban terburu-buru</td><td>{awal["cepat"]}</td><td>{akhir["cepat"]}</td></tr>'
             f'<tr><td>Memeriksa ulang</td><td>{_kali(awal)}</td><td>{_kali(akhir)}</td></tr>'
             f'<tr><td>Total waktu</td><td>{_durasi_teks(awal.get("durasi_detik"))}</td>'
             f'<td>{_durasi_teks(akhir.get("durasi_detik"))}</td></tr>')
    kalimat = _kalimat_periksa(int(akhir.get("ganti") or 0), int(akhir.get("maks_ganti") or 0))
    return ('<h3 class="funnel-sub-judul-st">Perilaku belajar saat cek</h3><table class="lp-tabel"><thead><tr><th></th>'
            f'<th>Cek pertama</th><th>Cek ulang</th></tr></thead><tbody>{baris}</tbody></table>'
            f'<p class="ortu-catatan-st">{_e(kalimat)}</p>')


def _catatan(catatan) -> str:
    if not catatan:
        return ""
    return f'<h3 class="funnel-sub-judul-st">Catatan guru</h3><p class="lp-catatan">{_e(catatan["teks"])}</p>'


def _lengkap(lengkap: Optional[dict]) -> str:
    """Halaman 2 cetak (Fase 7): riwayat skor, aspek berpikir, perilaku, catatan guru. Kosong bila tidak ada data."""
    if not lengkap:
        return ""
    isi = _riwayat(lengkap["riwayat"]) + _aspek(lengkap["aspek"]) + _perilaku(lengkap["perilaku"]) + \
        _catatan(lengkap["catatan"])
    return f'<div class="lp-hal2"><div class="lp-blok">{isi}</div></div>' if isi else ""


def _gabung(butir: List[str]) -> str:
    """["A", "B", "C"] -> "A, B dan C" (sudah di-escape)."""
    aman = [_e(b) for b in butir]
    return aman[0] if len(aman) == 1 else ", ".join(aman[:-1]) + " dan " + aman[-1]


def _sosok(data: dict, materi: dict) -> str:
    """Kartu sapaan hasil: maskot, "Perubahan setelah N sesi", kategori lama -> baru, satu kalimat dari data."""
    awal, akhir = data["awal"], data["akhir"]
    try:
        gelembung = f'Perubahan setelah {int((data.get("paket") or {})["jumlah"])} sesi'
    except (KeyError, TypeError, ValueError):
        gelembung = "Perubahan setelah satu paket"
    kalimat = (f'{_gabung(materi["naik"])} yang dulu perlu dilatih sekarang sudah kuat.' if materi["naik"]
               else _e(teks_selisih(int(awal["skor"]), int(akhir["skor"]))))
    maskot = brand.maskot("merayakan", 96, kelas="lp-maskot")
    return (f'<div class="lp-blok lp-sosok">{maskot}<div class="lp-sosok-kepala"><span class="lp-gelembung">{_e(gelembung)}</span>'
            f'<p class="lp-kat"><span class="lp-kat-lama">{_e(awal["kategori"])}</span><span aria-hidden="true">→</span>'
            f'<span class="lp-kat-baru">{_e(akhir["kategori"])}</span></p></div><p class="lp-sosok-teks">{kalimat}</p></div>')


def _cincin(skor: int, kelas: str, label: str, tanggal: str, kategori: str) -> str:
    """Donat skor 0-100 (SVG server-side): alas + busur berisi, angka di tengah."""
    isi = round(max(0, min(100, int(skor))) / 100 * PANJANG_CINCIN, 2)
    ket = f"{label} · {tanggal}" if tanggal else label
    return (f'<div class="lp-cincin-kolom {kelas}"><div class="lp-cincin">'
            '<svg viewBox="0 0 36 36" aria-hidden="true" focusable="false">'
            '<ellipse class="lp-cincin-alas" cx="18" cy="18" rx="14" ry="14"/>'
            f'<ellipse class="lp-cincin-isi" cx="18" cy="18" rx="14" ry="14" stroke-dasharray="{isi} {PANJANG_CINCIN}"/>'
            f'</svg><span><b>{int(skor)}</b><small>/100</small></span></div>'
            f'<p class="lp-cincin-ket">{_e(ket)}</p><p class="lp-kat-kecil">{_e(kategori)}</p></div>')


def _blok_skor(data: dict) -> str:
    awal, akhir = data["awal"], data["akhir"]
    beda = int(akhir["skor"]) - int(awal["skor"])
    besar = f"+{beda} poin" if beda > 0 else (f"−{-beda} poin" if beda < 0 else "Sama")
    kelas_besar = " lp-turun" if beda < 0 else ""
    return ('<div class="lp-blok"><div class="lp-skor">'
            + _cincin(awal["skor"], "lp-lama", COPY_LEG_AWAL, _tanggal(awal.get("selesai_pada")), awal["kategori"])
            + _cincin(akhir["skor"], "lp-baru", "Cek ulang", _tanggal(akhir.get("selesai_pada")), akhir["kategori"])
            + f'<div class="lp-naik"><span class="lp-besar{kelas_besar}">{_e(besar)}</span>'
            f'<p><strong>{_e(teks_selisih(int(awal["skor"]), int(akhir["skor"])))}</strong></p></div></div>'
            + _grafik(data) + _legenda(data.get("per_materi")) + '</div>')


def kartu_html(data: Optional[dict], nama_anak: str, kode_murid: Optional[str] = None) -> str:
    """Kartu laporan, atau "" bila belum ada cek ulang berskor. Susunan mengikuti mockup 30 Nov 2026."""
    if data is None:
        return ""
    awal, akhir = data["awal"], data["akhir"]
    materi = kelompok_materi(awal["ringkasan"], akhir["ringkasan"])
    kepala = (f'<div class="lp-kepala"><div><h2 id="judul-perkembangan">{JUDUL}</h2>'
              f'<p>Perbandingan cek kemampuan {_e(nama_anak)} sebelum dan sesudah satu paket les.</p>'
              + (f'<p class="ortu-catatan-st">Kode murid: {_e(kode_murid)}</p>' if kode_murid else "")
              + _tanggal_baris(data) + '</div>' + _tombol_cetak() + '</div>')
    lain = (_daftar("Sekarang sudah kuat (dulu perlu dilatih)", materi["naik"]) + _daftar("Sudah kuat", materi["kuat"])
            + _paket(data["paket"], data.get("guru")) + _daftar("Urutan belajar berikutnya", materi["masih"])
            + _cek_berikutnya(data.get("per_materi")))
    return (f'<style>{GAYA}</style><section class="ortu-kartu-st lp-kartu" id="{ID}" aria-labelledby="judul-perkembangan">'
            + kepala + _sosok(data, materi) + _blok_skor(data) + _per_materi(data.get("per_materi"))
            + f'<div class="lp-blok lp-lain">{lain}</div>' + _lengkap(data.get("lengkap"))
            + f'<p class="lp-penutup">{_e(COPY_PENUTUP)}</p><p class="lp-disclaimer">{_e(COPY_DISCLAIMER)}</p>'
            + f'<script>{SKRIP_CETAK}</script></section>')

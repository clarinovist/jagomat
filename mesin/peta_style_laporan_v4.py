"""CSS bagian versi 4 laporan Peta (DRAF): "Aspek berpikir" dan "Jenis kesalahan" di halaman 2, warna meter, dan cetak.

Warna, jarak, dan huruf datang dari `design_tokens` (`T.*`) dan token `LAPORAN_V3_*`; tidak ada hex atau rgba di sini.
Digabung di `orang_tua_pages` setelah `GAYA_PETA_V3`. Kelas `ortu-peta-v3-*` yang dipakai (kartu, sr-only, meter, sorot)
didefinisikan di `peta_style_laporan_v3`.

Cetak (K8): satu lembar A4 bolak-balik = tepat dua halaman untuk isi tipikal. Semua aturan cetak versi 4 dikunci pada
`:has(.ortu-peta-v4-berpikir-st)`, sehingga layar dan cetak versi 1-3 tidak berubah. Halaman 1 memuat kepala sampai
perilaku; halaman 2 dimulai dengan `break-before: page`. Kartu tidak dipotong (`break-inside: avoid`). Huruf cetak
tidak turun di bawah .72rem (sekitar 8,6pt).
"""
from __future__ import annotations

import design_tokens as T

KUNCI_LEMBAR = ".ortu-peta-v3-st:has(.ortu-peta-v4-berpikir-st)"
KUNCI_ISI = ".ortu-peta-v3-isi-st:has(.ortu-peta-v4-berpikir-st)"
NAMA_HALAMAN_CETAK = "laporan-v4"
# Modifier meter (ambang di `peta_v4_meter`): rendah koral, sedang amber, tinggi hijau seperti mockup v2.
WARNA_METER = (
    ("rendah", T.AKSEN_MURID_KORAL),
    ("sedang", T.AKSEN_MURID_AMBER),
    ("tinggi", T.LAPORAN_V3_HIJAU),
)
BAGIAN_ISIAN_WEBKIT = ("optimum-value", "suboptimum-value", "even-less-good-value")
KARTU_UTUH = (
    ".ortu-peta-v3-kartu-st", ".ortu-peta-v3-pulau-st", ".ortu-peta-v3-perilaku-item-st", ".ortu-peta-v3-langkah-st",
    ".ortu-peta-v3-baris-st", ".ortu-peta-v3-temuan-st li", ".ortu-peta-v4-tingkat-st", ".ortu-peta-v4-salah-item-st",
    ".ortu-peta-v4-positif-st",
)
KARTU_UTUH_TEKS = ", ".join(KARTU_UTUH)
# (pilihan relatif ke KUNCI_ISI, deklarasi): hanya di cetak halaman yang memuat bagian versi 4.
ATURAN_CETAK_ISI = (
    ("", "gap: 6px;"),
    (" .ortu-peta-v3-kartu-st", "padding: 8px 11px;"),
    (" .ortu-peta-v3-kartu-st > h3", "font-size: .92rem; margin-bottom: 5px;"),
    (" .ortu-peta-v3-kepala-st", "gap: 4px 12px;"),
    (" .ortu-peta-v3-judul-st h2", "font-size: 1.15rem;"),
    (" .ortu-peta-v3-atas-st", "grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); gap: 8px;"),
    (" .ortu-peta-v3-hero-st", "grid-template-columns: 56px minmax(0, 1fr); gap: 8px; padding: 9px 11px;"),
    (" .ortu-peta-v3-hero-st p:not(.ortu-peta-v3-kategori-st)", "font-size: .82rem; margin-top: 2px; line-height: 1.3;"),
    (" .ortu-peta-v3-maskot-st", "width: 56px;"),
    (" .ortu-peta-v3-skor-st", "grid-template-columns: 92px minmax(0, 1fr); gap: 8px;"),
    (" .ortu-peta-v3-cincin-st", "width: 92px; height: 92px;"),
    (" .ortu-peta-v3-cincin-angka-st b", "font-size: 1.85rem;"),
    (" .ortu-peta-v3-legenda-st li", "grid-template-columns: 10px minmax(0, 1fr) auto; padding: 2px 0; font-size: .76rem; "
                                    "white-space: nowrap;"),
    (" .ortu-peta-v3-peta-st", "padding: 8px 10px 18px;"),
    (" .ortu-peta-v3-jalur-st", "gap: 10px; margin-top: 8px;"),
    (" .ortu-peta-v3-pulau-st", "padding: 5px 4px; gap: 3px;"),
    (" .ortu-peta-v3-pulau-st:nth-child(even)", "transform: translateY(6px);"),
    (" .ortu-peta-v3-ikon-st", "width: 34px; height: 34px;"),
    (" .ortu-peta-v3-ikon-st svg", "width: 22px; height: 22px;"),
    (" .ortu-peta-v3-bawah-st", "grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr) minmax(0, .9fr); gap: 8px;"),
    (" .ortu-peta-v3-kolom-st", "display: contents;"),
    (" .ortu-peta-v3-halaman2-st .ortu-peta-v3-kolom-st", "display: flex; gap: 6px;"),
    (" .ortu-peta-v3-detail-st", "gap: 4px;"),
    (" .ortu-peta-v3-baris-st", "grid-template-columns: minmax(0, 1fr) auto; grid-template-areas: 'nama angka' 'meter meter'; "
                               "gap: 2px 6px;"),
    (" .ortu-peta-v3-baris-st .ortu-peta-v3-nama-st", "grid-area: nama; flex-direction: row; flex-wrap: wrap; "
                                                     "align-items: center; gap: 2px 6px;"),
    (" .ortu-peta-v3-baris-st .ortu-peta-v3-meter-st", "grid-area: meter;"),
    (" .ortu-peta-v3-baris-st .ortu-peta-v3-angka-st", "grid-area: angka;"),
    (" .ortu-peta-v3-temuan-st", "gap: 4px;"),
    (" .ortu-peta-v3-temuan-st li", "font-size: .78rem; line-height: 1.25; gap: 5px; grid-template-columns: 18px 1fr;"),
    (" .ortu-peta-v3-tanda-st", "width: 18px; height: 18px; font-size: .72rem;"),
    (" .ortu-peta-v3-urutan-st", "gap: 4px;"),
    (" .ortu-peta-v3-langkah-st", "padding: 5px 7px; grid-template-columns: 24px 1fr; font-size: .78rem;"),
    (" .ortu-peta-v3-no-langkah-st", "width: 24px; height: 24px; font-size: .82rem;"),
    (" .ortu-peta-v3-perilaku-st", "grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 5px;"),
    (" .ortu-peta-v3-perilaku-item-st", "padding: 5px 7px; gap: 3px;"),
    (" .ortu-peta-v3-perilaku-item-st p", "font-size: .72rem; line-height: 1.25;"),
    (" .ortu-peta-v3-ik-st", "width: 22px; height: 22px;"),
    (" .ortu-peta-v3-atas-p-st b", "font-size: .76rem;"),
    (" .ortu-peta-v3-halaman2-st", "gap: 5px;"),
    (" .ortu-peta-v3-halaman2-st .ortu-peta-v3-kartu-st", "padding: 8px 10px;"),
    (" .ortu-peta-v4-berpikir-st", "gap: 8px;"),
    (" .ortu-peta-v4-tangga-st", "gap: 3px;"),
    (" .ortu-peta-v4-salah-st", "gap: 4px;"),
    (" .ortu-peta-v4-tingkat-st", "padding: 3px 7px; gap: 0 7px; grid-template-columns: 24px minmax(0, 1fr);"),
    (" .ortu-peta-v4-lv-st", "width: 24px; height: 24px; grid-row: 1 / 3; font-size: .78rem;"),
    (" .ortu-peta-v4-meter-st", "flex: 0 1 68px; width: 68px;"),
    (" .ortu-peta-v4-deskripsi-st", "font-size: .72rem; line-height: 1.22;"),
    (" .ortu-peta-v3-sub-st", "margin: 0 0 4px; font-size: .76rem;"),
    (" .ortu-peta-v3-sorot-st", "margin-top: 4px; padding: 5px 7px; font-size: .76rem;"),
    (" .ortu-peta-v4-tumpuk-st", "height: 12px; margin: 2px 0 4px;"),
    (" .ortu-peta-v4-salah-item-st", "font-size: .76rem; gap: 2px 5px;"),
    (" .ortu-peta-v4-teks-st b", "font-size: .8rem;"),
    (" .ortu-peta-v4-jml-st", "font-size: .8rem;"),
    (" .ortu-peta-v3-ubin-st", "grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 5px; margin-bottom: 4px;"),
    (" .ortu-peta-v3-ubin-st li", "padding: 4px 7px;"),
    (" .ortu-peta-v3-ubin-st b", "font-size: .92rem;"),
    (" .ortu-peta-v3-waktu-st", "height: 62px; margin-top: 2px;"),
    (" .ortu-peta-v3-leg-st", "margin-top: 3px; gap: 2px 8px; font-size: .72rem;"),
    (" .ortu-peta-v3-dua-st", "gap: 8px; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);"),
    (" .ortu-peta-v3-saran-st", "gap: 4px;"),
    (" .ortu-peta-v3-saran-st li", "padding: 4px 7px; font-size: .75rem; line-height: 1.25;"),
    (" .ortu-peta-v3-rekom-kartu-st p", "font-size: .8rem; line-height: 1.3;"),
    (" .ortu-peta-v3-catatan-st", "font-size: .72rem; line-height: 1.25;"),
    (" .ortu-peta-v3-penutup-st", "padding: 6px 10px;"),
    (" .ortu-peta-v3-penutup-st p", "font-size: .86rem; line-height: 1.25;"),
)


def _gaya_meter() -> str:
    """Bar meter per modifier: trek netral, isian berwarna status; WebKit lewat bagian isian, Gecko lewat `::-moz-meter-bar`."""
    aturan = []
    for nama, warna in WARNA_METER:
        kelas = f".ortu-peta-v4-meter-{nama}-st"
        aturan.append(f"{kelas} {{ -webkit-appearance: none; appearance: none; border: 0; border-radius: 999px; "
                      f"background: {T.ANAK_NETRAL_LATAR}; }}")
        aturan.append(f"{kelas}::-webkit-meter-bar {{ background: {T.ANAK_NETRAL_LATAR}; border: 0; border-radius: 999px; }}")
        for bagian in BAGIAN_ISIAN_WEBKIT:
            aturan.append(f"{kelas}::-webkit-meter-{bagian} {{ background: {warna}; border-radius: 999px; }}")
        aturan.append(f"{kelas}::-moz-meter-bar {{ background: {warna}; border-radius: 999px; }}")
    return "\n".join(aturan)


def _aturan_cetak_isi() -> str:
    return "\n".join(f"  {KUNCI_ISI}{pilihan} {{ {deklarasi} }}" for pilihan, deklarasi in ATURAN_CETAK_ISI)


GAYA_CETAK_V4 = f"""
@page {NAMA_HALAMAN_CETAK} {{ size: A4 portrait; margin: 8mm; }}
@media print {{
  {KUNCI_LEMBAR} {{ page: {NAMA_HALAMAN_CETAK}; padding: 0; border: 0; box-shadow: none; }}
  .murid-wadah-st:has(.ortu-peta-v4-berpikir-st) {{ max-width: none; padding-inline: 0; }}
  {KUNCI_ISI} .ortu-peta-v3-halaman2-st {{ break-before: page; page-break-before: always; }}
  {KUNCI_ISI} :is({KARTU_UTUH_TEKS}) {{ break-inside: avoid; page-break-inside: avoid; }}
{_aturan_cetak_isi()}
}}
"""

GAYA_PETA_V4 = f"""
.ortu-peta-v4-berpikir-st > :only-child {{ grid-column: 1 / -1; }}
.ortu-peta-v4-tangga-st, .ortu-peta-v4-salah-st {{ list-style: none; display: flex; flex-direction: column; gap: {T.SP_2}; }}
.ortu-peta-v4-tingkat-st {{ display: grid; grid-template-columns: 34px minmax(0, 1fr); gap: 4px {T.SP_3}; align-items: center;
  padding: 10px 12px; border-radius: 14px; background: {T.ANAK_LATAR_KARTU_HALUS}; border: 1px solid {T.ANAK_BORDER}; }}
.ortu-peta-v4-lv-st {{ grid-row: 1 / 3; position: relative; width: 34px; height: 34px; border-radius: 10px; display: grid;
  place-items: center; font: 800 .85rem {T.FONT_HEADLINE}; background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.ortu-peta-v4-atas-st {{ display: flex; flex-wrap: wrap; align-items: center; gap: {T.SP_2}; min-width: 0; }}
.ortu-peta-v4-nama-st {{ flex: 1 1 7rem; font: 800 .95rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-peta-v4-meter-st {{ flex: 0 1 96px; width: 96px; height: 10px; }}
.ortu-peta-v4-angka-st {{ font: 800 .95rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums;
  white-space: nowrap; }}
.ortu-peta-v4-belum-st {{ font-size: .8rem; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-deskripsi-st {{ grid-column: 2; font-size: .8rem; line-height: 1.4; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-positif-st {{ font-size: .92rem; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-tumpuk-st {{ display: block; width: 100%; height: 22px; margin: 4px 0 {T.SP_3}; border-radius: 999px;
  overflow: hidden; }}
.ortu-peta-v4-salah-item-st {{ display: grid; grid-template-columns: 14px minmax(0, 1fr) auto; gap: 4px {T.SP_2};
  align-items: start; font-size: .86rem; color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-titik-st {{ width: 14px; height: 14px; margin-top: 3px; border-radius: 999px; }}
.ortu-peta-v4-teks-st b {{ display: block; font: 800 .92rem/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.ortu-peta-v4-ket-st {{ display: block; line-height: 1.4; }}
.ortu-peta-v4-soal-st {{ display: block; margin-top: 2px; font-weight: 700; color: {T.TEKS_JUDUL}; }}
.ortu-peta-v4-jml-st {{ font: 800 .95rem {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; font-variant-numeric: tabular-nums; }}
.ortu-peta-v4-nol-st .ortu-peta-v4-teks-st b, .ortu-peta-v4-nol-st .ortu-peta-v4-jml-st {{ color: {T.TEKS_VARIAN}; }}
.ortu-peta-v4-warna-konsep-st {{ background: {T.LAPORAN_V3_JENIS_KONSEP}; fill: {T.LAPORAN_V3_JENIS_KONSEP}; }}
.ortu-peta-v4-warna-cepat-st {{ background: {T.LAPORAN_V3_BATANG_CEPAT}; fill: {T.LAPORAN_V3_BATANG_CEPAT}; }}
.ortu-peta-v4-warna-langkah-st {{ background: {T.LAPORAN_V3_JENIS_LANGKAH}; fill: {T.LAPORAN_V3_JENIS_LANGKAH}; }}
.ortu-peta-v4-warna-teliti-st {{ background: {T.LAPORAN_V3_JENIS_TELITI}; fill: {T.LAPORAN_V3_JENIS_TELITI}; }}
{_gaya_meter()}
{GAYA_CETAK_V4}
"""

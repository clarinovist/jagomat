"""Render Panel Guru: beranda mockup 28 Nov (Halo, Jadwal hari ini, Minggu ini, Perlu kamu kerjakan) + menu samping.

Murni render, tanpa I/O. Semua teks di-escape; tanpa kontak, kunci, malrule, atau kode diagnosis. Menu samping CSS
saja (tanpa JS): kolom kiri di layar lebar, baris geser di HP. Item menu hanya muncul bila gerbang fiturnya hidup.
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta
from typing import Mapping, Optional, Sequence

import design_tokens as T
from guru_panel_ikon import IKON_BAWAAN, IKON_MENU, ikon
from guru_v2_shell import HREF_BILAH_HP, IKON_LAINNYA, LABEL_LAINNYA, RUTE_AKUN
from teacher_shell import _halaman_stitch

KELAS_BUNGKUS = "panel-guru-st"
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
NAMA_PAKET = {"kelompok": "Mini Class", "privat": "Private"}

GAYA = f"""<style>
.pg-tata {{ display: grid; grid-template-columns: 13.5rem minmax(0, 1fr); align-items: stretch; min-width: 0;
  background: {T.LATAR_MURID}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR};
  overflow: hidden; }}
.pg-tata > * {{ min-width: 0; }}
.pg-tata > :not(.pg-menu) {{ padding: {T.SP_5}; }}
.pg-menu {{ display: grid; align-content: start; gap: {T.SP_1}; padding: {T.SP_4} {T.SP_3};
  background: {T.LATAR_KARTU}; border-right: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.pg-menu a {{ display: flex; align-items: center; gap: {T.SP_3}; min-height: {T.TARGET_SENTUH};
  padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_SEDANG}; color: {T.TEKS_JUDUL}; text-decoration: none;
  font-weight: 600; }}
.pg-menu a > span:not(.pg-lencana) {{ flex: 1; min-width: 0; }}
.pg-menu a:hover {{ background: {T.LATAR_SEKUNDER_LEMBUT}; }}
.pg-menu a[aria-current="page"] {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.pg-menu a:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.pg-ik {{ flex: none; color: {T.TEKS_VARIAN}; }}
.pg-menu a[aria-current="page"] .pg-ik {{ color: {T.AKSEN_TEAL_TUA}; }}
.pg-lencana {{ min-width: 1.5rem; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; text-align: center;
  background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; }}
.pg-profil-menu {{ margin-top: auto; padding: {T.SP_3}; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; display: grid; gap: {T.SP_1}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.pg-profil-menu a {{ min-height: auto; padding: 0; color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.pg-kepala-v2 {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: {T.SP_3}; }}
.pg-cari {{ position: relative; display: flex; gap: {T.SP_2}; align-items: center; max-width: 24rem; width: 100%; }}
.pg-cari input {{ flex: 1; min-width: 0; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3};
  border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_SEDANG}; background: {T.LATAR_KARTU}; font: inherit; }}
.pg-cari button {{ min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3}; border: 0; border-radius: {T.RADIUS_SEDANG};
  background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font: 700 .85rem {T.FONT_HEADLINE}; cursor: pointer; }}
.pg-cari-hasil {{ position: absolute; top: calc(100% + 4px); left: 0; right: 0; z-index: 20;
  background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_SEDANG};
  display: grid; max-height: 16rem; overflow-y: auto; }}
.pg-cari-item {{ display: grid; gap: 2px; padding: {T.SP_2} {T.SP_3}; text-decoration: none; color: {T.TEKS_JUDUL};
  border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.pg-cari-item:first-child {{ border-top: 0; }}
.pg-cari-item:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.pg-cari-item span {{ font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_VARIAN}; }}
.pg-angka-v2 {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: {T.SP_3}; }}
.pg-angka-v2 .pg-kartu {{ border-radius: {T.RADIUS_KARTU}; gap: 2px; }}
.pg-angka-v2 strong {{ display: block; font: 800 1.25rem/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.pg-sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
@media (max-width: 62rem) {{ .pg-angka-v2 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}
.pg-isi {{ display: grid; gap: {T.SP_4}; align-content: start; }}
.pg-isi h1 {{ margin: 0; font-size: 1.5rem; letter-spacing: -.01em; }}
.pg-isi h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; display: flex; align-items: center;
  justify-content: space-between; gap: {T.SP_2}; flex-wrap: wrap; }}
.pg-meta {{ margin: 0; color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.pg-grid2 {{ display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
.pg-kolom {{ display: grid; gap: {T.SP_4}; min-width: 0; align-content: start; }}
.pg-bagian {{ display: grid; gap: {T.SP_3}; background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_4}; min-width: 0; align-content: start; }}
.pg-kartu {{ background: {T.ANAK_LATAR_KARTU_HALUS}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_3} {T.SP_4}; display: grid; gap: {T.SP_2}; }}
.pg-sesi {{ grid-template-columns: 5rem minmax(0, 1fr); align-items: center; gap: {T.SP_3}; }}
.pg-sesi-kini {{ border: 2px solid {T.AKSEN_MURID_AMBER}; background: {T.ANAK_PERHATIAN_LATAR}; }}
.pg-jam {{ font: 800 1.2rem/1.1 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; display: grid; gap: {T.SP_1};
  justify-items: center; text-align: center; }}
.pg-pil {{ display: inline-block; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_LABEL};
  background: {T.LATAR_SEKUNDER_NETRAL}; color: {T.TEKS_JUDUL}; font-weight: 600; width: fit-content;
  white-space: nowrap; }}
.pg-pil-segera {{ background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; font-weight: 700; }}
.pg-judul {{ margin: 0; font: 800 1rem/1.3 {T.FONT_HEADLINE}; }}
.pg-aksi {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin-top: {T.SP_1}; }}
.pg-tombol {{ display: inline-flex; align-items: center; justify-content: center; gap: {T.SP_2};
  min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_4}; border-radius: {T.RADIUS_SEDANG};
  background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font: 800 .9rem {T.FONT_HEADLINE}; text-decoration: none;
  white-space: nowrap; }}
.pg-tombol:hover {{ background: {T.AKSEN_TEAL_HOVER}; }}
.pg-tombol-amber {{ background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; box-shadow: 0 3px 0 {T.ANAK_PERHATIAN_TEKS}; }}
.pg-tombol-amber:hover {{ background: {T.AKSEN_MURID_AMBER}; filter: brightness(.96); }}
.pg-tombol-garis {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA}; }}
.pg-tombol-garis:hover {{ background: {T.ANAK_AKSEN_LATAR}; }}
.pg-angka {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: {T.SP_3}; }}
.pg-angka .pg-kartu {{ border-radius: {T.RADIUS_KARTU}; gap: 0; }}
.pg-angka strong {{ display: block; font: 800 1.5rem/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.pg-perlu {{ list-style: none; margin: 0; padding: 0; display: grid; }}
.pg-perlu li {{ display: grid; grid-template-columns: 2rem minmax(0, 1fr) auto; align-items: center; gap: {T.SP_3};
  padding: {T.SP_3} 0; border-top: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
.pg-perlu li:first-child {{ border-top: 0; }}
.pg-perlu li div {{ display: grid; gap: {T.SP_1}; min-width: 0; }}
.pg-ik-ubin {{ width: 2rem; height: 2rem; border-radius: {T.RADIUS_SEDANG}; display: grid; place-items: center; }}
.pg-ik-koral {{ background: {T.LAPORAN_V3_KORAL_MUDA}; color: {T.TEKS_GALAT}; }}
.pg-ik-teal {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.pg-ik-amber {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.pg-lnk {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_1};
  color: {T.AKSEN_TEAL_TUA}; font: 800 .85rem {T.FONT_HEADLINE}; text-decoration: none; }}
.pg-lnk:hover {{ text-decoration: underline; }}
.pg-lnk:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.pg-isi h2 .pg-lencana {{ background: {T.LAPORAN_V3_KORAL_MUDA}; color: {T.TEKS_GALAT}; }}
.pg-lainnya-hp {{ display: none; }}
@media (max-width: 62rem) {{
  .pg-grid2 {{ grid-template-columns: minmax(0, 1fr); }}
}}
@media (max-width: {T.ANAK_BATAS_HP}) {{
  .pg-tata {{ grid-template-columns: minmax(0, 1fr); border-radius: {T.RADIUS_KARTU}; }}
  .pg-tata > :not(.pg-menu) {{ padding: {T.SP_3}; }}
  .pg-menu {{ display: flex; overflow-x: auto; gap: {T.SP_2}; padding: {T.SP_2} {T.SP_3};
    border-right: 0; border-bottom: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
  .pg-menu a {{ flex: none; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; }}
  .pg-menu {{ flex-wrap: wrap; overflow-x: visible; }}
  .pg-menu > a.pg-hp-lainnya {{ display: none; }}
  .pg-lainnya-hp {{ display: block; flex: none; }}
  .pg-lainnya-hp[open] {{ flex-basis: 100%; }}
  .pg-lainnya-hp > summary {{ display: flex; align-items: center; gap: {T.SP_2}; min-height: {T.TARGET_SENTUH};
    padding: 0 {T.SP_3}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU};
    cursor: pointer; list-style: none; font-weight: 700; }}
  .pg-lainnya-hp > summary::-webkit-details-marker {{ display: none; }}
  .pg-lainnya-hp > summary:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
  .pg-lainnya-isi {{ display: grid; gap: {T.SP_1}; margin-top: {T.SP_2}; }}
  .pg-lainnya-isi a {{ border: 0; }}
  .pg-angka {{ grid-template-columns: repeat(3, minmax(0, 1fr)); gap: {T.SP_2}; }}
  .pg-angka strong {{ font-size: 1.15rem; }}
  .pg-sesi {{ grid-template-columns: 4.75rem minmax(0, 1fr); gap: {T.SP_2}; }}
  .pg-sesi .pg-pil {{ white-space: normal; text-align: center; }}
  .pg-perlu li {{ grid-template-columns: 2rem minmax(0, 1fr); }}
  .pg-perlu li .pg-lnk {{ grid-column: 2; justify-self: start; }}
}}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _wib(baku: str) -> datetime:
    return datetime.strptime(baku, FORMAT_BAKU) + timedelta(hours=7)


def tanggal_panjang(baku: str) -> str:
    """'2026-12-10T02:00:00' -> 'Kamis, 10 Des 2026' (WIB)."""
    w = _wib(baku)
    return "%s, %d %s %d" % (_HARI[w.weekday()], w.day, _BULAN[w.month - 1], w.year)


def tanggal_pendek(baku: str) -> str:
    """-> 'Selasa, 8 Des' (WIB)."""
    w = _wib(baku)
    return "%s, %d %s" % (_HARI[w.weekday()], w.day, _BULAN[w.month - 1])


def jam(baku: str) -> str:
    return _wib(baku).strftime("%H.%M")


def _blok_profil_menu(nama: Optional[str], wa: Optional[str]) -> str:
    if not nama:
        return ""
    teks_wa = _e(wa) if wa else "Belum diisi"
    return ('<div class="pg-profil-menu"><strong>%s</strong>'
            '<span class="pg-meta">WA: %s</span>'
            '<a href="/akun/kontak">Ubah nomor WA</a></div>' % (_e(nama), teks_wa))


def _tautan_menu(i: Mapping, aktif: str, kelas: str = "") -> str:
    tanda = ' aria-current="page"' if i["href"] == aktif else ""
    lencana = '<span class="pg-lencana">%d</span>' % i["lencana"] if i.get("lencana") else ""
    gambar = ikon(IKON_MENU.get(i["href"], IKON_BAWAAN))
    atribut_kelas = ' class="%s"' % kelas if kelas else ""
    return '<a href="%s"%s%s>%s<span>%s</span>%s</a>' % (
        _e(i["href"]), atribut_kelas, tanda, gambar, _e(i["label"]), lencana)


def _laci_lainnya(item: Sequence[Mapping], aktif: str) -> str:
    """Laci "Lainnya" khusus HP (T4d, `<details>` tanpa JS): item di luar bilah v2 (`HREF_BILAH_HP`) plus Akun.

    Di layar lebar tersembunyi; di HP item itu disembunyikan dari baris menu dan muncul di sini, sama dengan Panel Guru v2.
    """
    di_laci = [i for i in item if i["href"] not in HREF_BILAH_HP]
    akun = {"href": RUTE_AKUN, "label": "Akun"}
    isi = "".join(_tautan_menu(i, aktif) for i in di_laci) + _tautan_menu(akun, aktif)
    return ('<details class="pg-lainnya-hp"><summary>%s<span>%s</span></summary><div class="pg-lainnya-isi">%s</div></details>'
            % (IKON_LAINNYA, _e(LABEL_LAINNYA), isi))


def menu(aktif: str, item: Sequence[Mapping], *, nama: Optional[str] = None, wa: Optional[str] = None) -> str:
    """Menu samping. `item`: {href, label, lencana (int|None)}; `aktif` = href halaman ini.

    Di HP hanya item bilah (`HREF_BILAH_HP`) yang tampil di baris menu; sisanya di laci "Lainnya".
    """
    tautan = "".join(_tautan_menu(i, aktif, "" if i["href"] in HREF_BILAH_HP else "pg-hp-lainnya") for i in item)
    return '<nav class="pg-menu" aria-label="Menu Panel Guru">%s%s%s</nav>' % (
        tautan, _laci_lainnya(item, aktif), _blok_profil_menu(nama, wa))


def menu_dengan_gaya(aktif: str, item: Sequence[Mapping]) -> str:
    """Menu samping + gayanya, untuk halaman guru lain yang memakai `<div class="pg-tata">`."""
    return GAYA + menu(aktif, item)


def _pil_waktu(s: Mapping) -> str:
    if s.get("berlangsung"):
        return '<span class="pg-pil pg-pil-segera">Berlangsung</span>'
    if s.get("menit_lagi") is not None:
        return '<span class="pg-pil pg-pil-segera">%d mnt lagi</span>' % s["menit_lagi"]
    return '<span class="pg-pil">%s</span>' % _e(NAMA_PAKET.get(s["jenis"], ""))


def _aksi_sesi(s: Mapping) -> str:
    aksi = []
    if s.get("masuk"):
        kini = s.get("berlangsung") or s.get("menit_lagi") is not None
        aksi.append('<a class="pg-tombol%s" href="%s" target="_blank" rel="noopener noreferrer">%sMasuk kelas</a>'
                    % (" pg-tombol-amber" if kini else "", _e(s["masuk"]), ikon("video", 18, "pg-ik-tombol")))
    elif s.get("buka_pada"):
        aksi.append('<span class="pg-meta">Masuk kelas bisa ditekan mulai %s</span>' % _e(jam(s["buka_pada"])))
    if s.get("lihat_href"):
        aksi.append('<a class="pg-tombol pg-tombol-garis" href="%s">%s</a>' % (_e(s["lihat_href"]), _e(s["lihat_label"])))
    return '<div class="pg-aksi">%s</div>' % "".join(aksi) if aksi else ""


def _kartu_sesi(s: Mapping) -> str:
    ke = "Pertemuan %d" % s["ke"] + (" dari %d" % s["total"] if s.get("total") else "")
    meta = [ke] + ([s["anggota"]] if s.get("anggota") else [])
    pengganti = '<p class="pg-meta">Anda guru pengganti untuk sesi ini.</p>' if s.get("pengganti") else ""
    tugas_k = '<p class="pg-meta">%s</p>' % _e(s["konteks_tugas"]) if s.get("konteks_tugas") else ""
    kini = " pg-sesi-kini" if s.get("berlangsung") or s.get("menit_lagi") is not None else ""
    return ('<article class="pg-kartu pg-sesi%s"><div class="pg-jam">%s%s</div><div>'
            '<p class="pg-judul">%s</p><p class="pg-meta">%s</p>%s%s%s</div></article>'
            % (kini, _e(jam(s["mulai"])), _pil_waktu(s), _e(s["judul"]), _e(" · ".join(meta)),
               pengganti, tugas_k, _aksi_sesi(s)))


def _angka(nilai: Optional[int], akhiran: str = "") -> str:
    return "–" if nilai is None else "%d%s" % (nilai, akhiran)


# aksi -> (ikon, warna ubin); aksi lain memakai ubin teal beriokon periksa.
def kotak_cari(q: str = "") -> str:
    """Kotak cari murid bilah atas v2; fallback form GET native, enhancement JS K11 via `data-cari-murid-v2`."""
    return ('<form class="pg-cari" method="get" action="/guru/cari" data-cari-murid-v2 role="search">'
            '<label class="pg-sr" for="pg-cari-q">Cari murid</label>'
            '<input id="pg-cari-q" type="search" name="q" value="%s" placeholder="Cari nama atau kode JM…" maxlength="60" autocomplete="off">'
            '<button type="submit">Cari</button>'
            '<div class="pg-cari-hasil" data-hasil-cari-v2 hidden></div></form>' % _e(q))


def halaman_beranda(ident, data: Mapping) -> bytes:
    """`data`: nama, kini, sesi (list), minggu (dict), perlu (list), menu (list item), jumlah_anak, pesan."""
    import guru_v2_pages
    return guru_v2_pages.beranda(data, ident)

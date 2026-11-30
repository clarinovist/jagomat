"""Render Panel Guru: beranda mockup 28 Nov (Halo, Jadwal hari ini, Minggu ini, Perlu kamu kerjakan) + menu samping.

Murni render, tanpa I/O. Semua teks di-escape; tanpa kontak, kunci, malrule, atau kode diagnosis. Menu samping CSS
saja (tanpa JS): kolom kiri di layar lebar, baris geser di HP. Item menu hanya muncul bila gerbang fiturnya hidup.
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta
from typing import Mapping, Optional, Sequence

import design_tokens as T
from teacher_shell import _halaman_stitch

KELAS_BUNGKUS = "panel-guru-st"
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
NAMA_PAKET = {"kelompok": "Mini Class", "privat": "Private"}

GAYA = f"""<style>
.pg-tata {{ display: grid; grid-template-columns: 13rem minmax(0, 1fr); gap: {T.SP_5}; align-items: start; }}
.pg-menu {{ position: sticky; top: {T.SP_4}; display: grid; gap: {T.SP_1}; }}
.pg-menu a {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_2};
  min-height: {T.TARGET_SENTUH}; padding: {T.SP_2} {T.SP_3}; border-radius: {T.RADIUS_KECIL};
  color: {T.TEKS_UTAMA}; text-decoration: none; font-weight: 600; }}
.pg-menu a:hover {{ background: {T.LATAR_SEKUNDER_LEMBUT}; }}
.pg-menu a[aria-current="page"] {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.pg-menu a:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.pg-lencana {{ min-width: 1.5rem; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; text-align: center;
  background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.pg-isi {{ display: grid; gap: {T.SP_5}; min-width: 0; }}
.pg-isi h1 {{ margin: 0; font-size: 1.75rem; }}
.pg-isi h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; display: flex; align-items: center; gap: {T.SP_2}; }}
.pg-meta {{ margin: 0; color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; }}
.pg-bagian {{ display: grid; gap: {T.SP_3}; }}
.pg-kartu {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  border-radius: {T.RADIUS_KARTU}; padding: {T.SP_4}; display: grid; gap: {T.SP_2}; }}
.pg-sesi {{ grid-template-columns: 6rem minmax(0, 1fr); align-items: start; }}
.pg-tata > * {{ min-width: 0; }}
.pg-jam {{ font: 800 1.25rem/1.2 {T.FONT_HEADLINE}; color: {T.AKSEN_TEAL_TUA}; display: grid; gap: {T.SP_1}; }}
.pg-pil {{ display: inline-block; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; font-size: {T.UKURAN_TEKS_LABEL};
  background: {T.LATAR_SEKUNDER_NETRAL}; color: {T.TEKS_JUDUL}; font-weight: 700; width: fit-content;
  white-space: nowrap; }}
.pg-pil-segera {{ background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; }}
.pg-judul {{ margin: 0; font-weight: 700; }}
.pg-aksi {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; margin-top: {T.SP_1}; }}
.pg-tombol {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_4};
  border-radius: {T.RADIUS_SEDANG}; background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font-weight: 700;
  text-decoration: none; }}
.pg-tombol:hover {{ background: {T.AKSEN_TEAL_HOVER}; }}
.pg-tombol-garis {{ background: transparent; color: {T.AKSEN_TEAL_TUA}; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA}; }}
.pg-tombol-garis:hover {{ background: {T.LATAR_SEKUNDER_LEMBUT}; }}
.pg-angka {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: {T.SP_3}; }}
.pg-angka strong {{ display: block; font: 800 1.75rem/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.pg-perlu {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_2}; }}
.pg-perlu li {{ display: flex; align-items: center; justify-content: space-between; gap: {T.SP_3};
  padding: {T.SP_3}; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; border-radius: {T.RADIUS_SEDANG};
  background: {T.LATAR_KARTU}; }}
.pg-perlu li div {{ display: grid; gap: {T.SP_1}; min-width: 0; }}
@media (max-width: {T.ANAK_BATAS_HP}) {{
  .pg-tata {{ grid-template-columns: minmax(0, 1fr); }}
  .pg-menu {{ position: static; display: flex; overflow-x: auto; gap: {T.SP_2}; padding-bottom: {T.SP_1}; }}
  .pg-menu a {{ flex: none; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; }}
  .pg-angka {{ grid-template-columns: minmax(0, 1fr); }}
  .pg-perlu li {{ flex-direction: column; align-items: stretch; }}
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


def menu(aktif: str, item: Sequence[Mapping]) -> str:
    """Menu samping. `item`: {href, label, lencana (int|None)}; `aktif` = href halaman ini."""
    tautan = []
    for i in item:
        tanda = ' aria-current="page"' if i["href"] == aktif else ""
        lencana = '<span class="pg-lencana">%d</span>' % i["lencana"] if i.get("lencana") else ""
        tautan.append('<a href="%s"%s><span>%s</span>%s</a>' % (_e(i["href"]), tanda, _e(i["label"]), lencana))
    return '<nav class="pg-menu" aria-label="Menu Panel Guru">%s</nav>' % "".join(tautan)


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
        aksi.append('<a class="pg-tombol" href="%s" target="_blank" rel="noopener noreferrer">Masuk kelas</a>'
                    % _e(s["masuk"]))
    elif s.get("buka_pada"):
        aksi.append('<span class="pg-meta">Masuk kelas bisa ditekan mulai %s</span>' % _e(jam(s["buka_pada"])))
    if s.get("lihat_href"):
        aksi.append('<a class="pg-tombol pg-tombol-garis" href="%s">%s</a>' % (_e(s["lihat_href"]), _e(s["lihat_label"])))
    return '<div class="pg-aksi">%s</div>' % "".join(aksi) if aksi else ""


def _kartu_sesi(s: Mapping) -> str:
    ke = "Pertemuan %d" % s["ke"] + (" dari %d" % s["total"] if s.get("total") else "")
    meta = [ke] + ([s["anggota"]] if s.get("anggota") else [])
    pengganti = '<p class="pg-meta">Anda guru pengganti untuk sesi ini.</p>' if s.get("pengganti") else ""
    return ('<article class="pg-kartu pg-sesi"><div class="pg-jam">%s%s</div><div>'
            '<p class="pg-judul">%s</p><p class="pg-meta">%s</p>%s%s</div></article>'
            % (_e(jam(s["mulai"])), _pil_waktu(s), _e(s["judul"]), _e(" · ".join(meta)), pengganti, _aksi_sesi(s)))


def _bagian_jadwal(sesi: Sequence[Mapping]) -> str:
    isi = "".join(_kartu_sesi(s) for s in sesi) or \
        '<p class="pg-meta">Tidak ada kelas lagi hari ini. Jadwal lengkap ada di <a href="/guru/jadwal">Jadwal saya</a>.</p>'
    return ('<section class="pg-bagian" aria-labelledby="pg-jadwal"><h2 id="pg-jadwal">Jadwal hari ini</h2>%s'
            '</section>' % isi)


def _angka(nilai: Optional[int], akhiran: str = "") -> str:
    return "–" if nilai is None else "%d%s" % (nilai, akhiran)


def _bagian_minggu(m: Mapping) -> str:
    kotak = [(_angka(m["sesi"]), "sesi mengajar"), (_angka(m["hadir"], "%"), "kehadiran murid")]
    if m.get("tugas_tampil"):
        kotak.append((_angka(m["tugas"], "%"), "tugas tepat waktu"))
    isi = "".join('<div class="pg-kartu"><strong>%s</strong><span class="pg-meta">%s</span></div>'
                  % (_e(a), _e(b)) for a, b in kotak)
    return ('<section class="pg-bagian" aria-labelledby="pg-minggu"><h2 id="pg-minggu">Minggu ini</h2>'
            '<div class="pg-angka">%s</div></section>' % isi)


def _bagian_perlu(perlu: Sequence[Mapping]) -> str:
    if not perlu:
        isi = '<p class="pg-meta">Semua beres. Tidak ada catatan atau tugas yang menunggu.</p>'
    else:
        isi = '<ul class="pg-perlu">%s</ul>' % "".join(
            '<li><div><strong>%s</strong><span class="pg-meta">%s</span></div>'
            '<a class="pg-tombol pg-tombol-garis" href="%s">%s</a></li>'
            % (_e(p["judul"]), _e(p["meta"]), _e(p["href"]), _e(p["aksi"])) for p in perlu)
    lencana = '<span class="pg-lencana">%d</span>' % len(perlu) if perlu else ""
    return ('<section class="pg-bagian" aria-labelledby="pg-perlu"><h2 id="pg-perlu">Perlu kamu kerjakan %s</h2>%s'
            '</section>' % (lencana, isi))


def _bagian_latihan(jumlah_anak: int) -> str:
    if not jumlah_anak:
        return ""
    return ('<section class="pg-bagian" aria-labelledby="pg-latihan"><h2 id="pg-latihan">Latihan mandiri</h2>'
            '<div class="pg-kartu"><p class="pg-meta">%d anak di akun Anda punya ruang latihan sendiri.</p>'
            '<p><a class="pg-tombol pg-tombol-garis" href="/guru?tampilan=latihan">Buka daftar latihan anak</a></p>'
            '</div></section>' % jumlah_anak)


def halaman_beranda(ident, data: Mapping) -> bytes:
    """`data`: nama, kini, sesi (list), minggu (dict), perlu (list), menu (list item), jumlah_anak, pesan."""
    jumlah = len(data["sesi"])
    sub = tanggal_panjang(data["kini"]) + (" · %d kelas hari ini" % jumlah if jumlah else " · tidak ada kelas hari ini")
    kabar = ('<div class="st-banner-sukses" role="status"><span>%s</span></div>' % _e(data["pesan"])
             if data.get("pesan") else "")
    isi = ('<div class="pg-tata">%s<main class="pg-isi" aria-labelledby="judul-guru">'
           '<header><h1 id="judul-guru">Halo, %s</h1><p class="pg-meta">%s</p></header>%s%s%s%s%s</main></div>'
           % (menu("/guru", data["menu"]), _e(data["nama"]), _e(sub), kabar, _bagian_jadwal(data["sesi"]),
              _bagian_perlu(data["perlu"]), _bagian_minggu(data["minggu"]), _bagian_latihan(data["jumlah_anak"])))
    return _halaman_stitch("Panel Guru", GAYA + isi, ident=ident, kelas_bungkus=KELAS_BUNGKUS, privat=True)

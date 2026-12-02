"""Render halaman Jadwal Mengajar v2 (`/guru/jadwal-mengajar`): kalender minggu/bulan, agenda HP, dan panel detail sesi.

Murni render, tanpa I/O, tanpa JS wajib. Semua warna/spasi dari `design_tokens as T`. Semua nilai di-escape.
"""
from __future__ import annotations

import calendar
import html
from datetime import date, timedelta
from typing import Mapping, Optional, Sequence

import design_tokens as T
import guru_panel_pages as panel_pages
from teacher_shell import _halaman_stitch

RUTE = "/guru/jadwal-mengajar"
_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
_BULAN_PENUH = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)
_LABEL_FILTER = (
    ("semua", "Semua"),
    ("private", "Private"),
    ("mini", "Mini Class"),
    ("pengganti", "Pengganti"),
    ("ubah", "Jadwal ulang / batal"),
)
_LABEL_STATUS = {
    "berlangsung": "Berlangsung",
    "mendatang": "Mendatang",
    "selesai": "Selesai",
    "dibatalkan": "Dibatalkan",
    "jadwal_ulang": "Jadwal ulang",
}

GAYA = f"""<style>
.jm-tata {{ display: grid; gap: {T.SP_4}; align-content: start; min-width: 0; }}
.jm-baris {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: {T.SP_3}; }}
.jm-chip-baris {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.jm-chip {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_3};
  border-radius: {T.RADIUS_PIL}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; background: {T.LATAR_KARTU};
  color: {T.TEKS_JUDUL}; text-decoration: none; font-weight: 600; font-size: {T.UKURAN_TEKS_LABEL}; }}
.jm-chip[aria-current="true"] {{ background: {T.AKSEN_TEAL_TUA}; border-color: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.jm-nav {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; align-items: center; }}
.jm-nav a {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; text-decoration: none; padding: {T.SP_1} {T.SP_2}; }}
.jm-grid2 {{ display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); gap: {T.SP_4}; align-items: start; }}
.jm-minggu {{ display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: {T.SP_2}; }}
.jm-hari {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_SEDANG};
  padding: {T.SP_2}; display: grid; gap: {T.SP_2}; align-content: start; min-height: 8rem; min-width: 0; }}
.jm-hari h3 {{ margin: 0; font-size: {T.UKURAN_TEKS_LABEL}; color: {T.TEKS_SUBTLE}; }}
.jm-sesi {{ display: grid; gap: 2px; padding: {T.SP_2}; border-radius: {T.RADIUS_KECIL};
  background: {T.ANAK_AKSEN_LATAR}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  color: {T.TEKS_JUDUL}; text-decoration: none; font-size: {T.UKURAN_TEKS_META};
  min-width: 0; overflow-wrap: anywhere; word-break: break-word; }}
.jm-sesi:hover {{ border-color: {T.AKSEN_TEAL_TUA}; }}
.jm-sesi-ganti {{ background: {T.ANAK_PERHATIAN_LATAR}; border-color: {T.ANAK_PERHATIAN_BORDER}; }}
.jm-sesi-batal {{ background: {T.LATAR_GALAT}; opacity: .85; }}
.jm-sesi-aktif {{ outline: 2px solid {T.AKSEN_TEAL_TUA}; }}
.jm-bulan {{ display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: {T.SP_1}; }}
.jm-sel {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_KECIL};
  padding: {T.SP_2}; min-height: 5.5rem; display: grid; gap: {T.SP_1}; align-content: start; }}
.jm-sel-luar {{ opacity: .45; }}
.jm-detail {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_4}; display: grid; gap: {T.SP_3}; }}
.jm-detail h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.jm-dl {{ display: grid; grid-template-columns: auto minmax(0, 1fr); gap: {T.SP_2} {T.SP_3}; margin: 0; }}
.jm-dl dt {{ color: {T.TEKS_SUBTLE}; font-weight: 600; }}
.jm-dl dd {{ margin: 0; }}
@media (max-width: 62rem) {{
  .jm-grid2 {{ grid-template-columns: minmax(0, 1fr); }}
  .jm-minggu {{ grid-template-columns: minmax(0, 1fr); }}
  .jm-hari {{ min-height: auto; }}
}}
</style>"""


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _url(tampil: str, f: str, *, minggu: Optional[str] = None, bulan: Optional[str] = None,
         sesi: Optional[int] = None) -> str:
    bagian = ["tampil=%s" % tampil, "f=%s" % f]
    if minggu:
        bagian.append("minggu=%s" % minggu)
    if bulan:
        bagian.append("bulan=%s" % bulan)
    if sesi is not None:
        bagian.append("sesi=%d" % int(sesi))
    return "%s?%s" % (RUTE, "&".join(bagian))


def _kartu_sesi_kalender(s: Mapping, tampil: str, f: str, *, minggu: Optional[str], bulan: Optional[str],
                         aktif_id: Optional[int]) -> str:
    kelas = ["jm-sesi"]
    if s.get("pengganti"):
        kelas.append("jm-sesi-ganti")
    if s.get("dibatalkan") or s.get("jadwal_ulang"):
        kelas.append("jm-sesi-batal")
    if aktif_id == s["id"]:
        kelas.append("jm-sesi-aktif")
    jam_str = s["wib"].strftime("%H.%M")
    tanda = " · Pengganti" if s.get("pengganti") else (
        " · Batal" if s.get("dibatalkan") else (" · Jadwal ulang" if s.get("jadwal_ulang") else "")
    )
    href = _url(tampil, f, minggu=minggu, bulan=bulan, sesi=s["id"])
    return ('<a class="%s" href="%s"><strong>%s %s</strong><span>%s%s</span></a>'
            % (" ".join(kelas), _e(href), _e(jam_str), _e(s["judul"]), _e(_LABEL_STATUS.get(s["status"], "")), _e(tanda)))


def _grid_minggu(senin: date, sesi_list: Sequence[Mapping], f: str, minggu_str: str, aktif_id: Optional[int]) -> str:
    per_hari = {senin + timedelta(days=i): [] for i in range(7)}
    for s in sesi_list:
        tgl = s["wib"].date()
        if tgl in per_hari:
            per_hari[tgl].append(s)
    kolom = []
    for i in range(7):
        tgl = senin + timedelta(days=i)
        isi = "".join(_kartu_sesi_kalender(s, "minggu", f, minggu=minggu_str, bulan=None, aktif_id=aktif_id)
                      for s in per_hari[tgl]) or '<span class="pg-meta">–</span>'
        kolom.append('<section class="jm-hari" aria-label="%s %d"><h3>%s %d/%d</h3>%s</section>'
                     % (_HARI_PENDEK[i], tgl.day, _HARI_PENDEK[i], tgl.day, tgl.month, isi))
    return '<div class="jm-minggu">%s</div>' % "".join(kolom)


def _grid_bulan(tahun: int, bulan: int, sesi_list: Sequence[Mapping], f: str, bulan_str: str,
                aktif_id: Optional[int]) -> str:
    per_hari = {}
    for s in sesi_list:
        per_hari.setdefault(s["wib"].date(), []).append(s)
    cal = calendar.Calendar(firstweekday=0)
    sel = []
    for tgl in cal.itermonthdates(tahun, bulan):
        luar = " jm-sel-luar" if tgl.month != bulan else ""
        isi = "".join(_kartu_sesi_kalender(s, "bulan", f, minggu=None, bulan=bulan_str, aktif_id=aktif_id)
                      for s in per_hari.get(tgl, ()))
        sel.append('<div class="jm-sel%s"><strong>%d</strong>%s</div>' % (luar, tgl.day, isi))
    kepala = "".join('<div class="pg-meta"><strong>%s</strong></div>' % h for h in _HARI_PENDEK)
    return '<div class="jm-bulan">%s%s</div>' % (kepala, "".join(sel))


def _panel_detail(detail: Optional[Mapping]) -> str:
    if detail is None:
        return ('<aside class="jm-detail" aria-label="Detail sesi">'
                '<h2>Detail sesi</h2><p class="pg-meta">Pilih salah satu sesi di kalender untuk melihat detail dan aksi.</p></aside>')
    aksi = []
    if detail.get("masuk"):
        aksi.append('<a class="pg-tombol pg-tombol-amber" href="%s" target="_blank" rel="noopener noreferrer">Masuk kelas</a>'
                    % _e(detail["masuk"]))
    if detail.get("laporan_href"):
        aksi.append('<a class="pg-tombol" href="%s">Isi laporan sesi</a>' % _e(detail["laporan_href"]))
    if detail.get("profil_href"):
        aksi.append('<a class="pg-tombol pg-tombol-garis" href="%s">Buka profil</a>' % _e(detail["profil_href"]))
    peta = ""
    if detail.get("peta_ringkas"):
        p = detail["peta_ringkas"]
        peta = '<p class="pg-meta">Ringkasan Peta: %d/100 (%s)</p>' % (int(p["skor"]), _e(p["kategori"]))

    blok_pengganti = ""
    info_pg = detail.get("info_pengganti")
    if info_pg is not None:
        if info_pg.get("terkirim"):
            blok_pengganti = '<p class="pg-meta">Akses persiapan berakhir setelah laporan sesi dikirim.</p>'
        else:
            anak_li = "".join(
                '<li><strong>%s</strong>: %s</li>' % (
                    _e(a["nama"]),
                    _e(", ".join(a["lemah"]) if a.get("lemah") else "Belum ada catatan materi lemah"),
                )
                for a in info_pg.get("anak") or ()
            )
            cat_p = ('<p><strong>Catatan guru utama:</strong> %s</p>' % _e(info_pg["catatan_persiapan"])
                     if info_pg.get("catatan_persiapan") else "")
            blok_pengganti = (
                '<div class="pg-kartu"><strong>Info terbatas pengganti</strong>'
                '<p class="pg-meta">Target: %s</p>%s<ul>%s</ul></div>'
                % (_e(info_pg.get("target") or ""), cat_p, anak_li)
            )
    elif detail.get("token_persiapan"):
        blok_pengganti = (
            '<form method="post" action="/guru/pertemuan/%d/persiapan" class="pg-isi">'
            '<input type="hidden" name="token" value="%s">'
            '<label>Catatan persiapan untuk pengganti'
            '<textarea name="catatan" rows="2" maxlength="500" required>%s</textarea></label>'
            '<button class="pg-tombol pg-tombol-garis" type="submit">Simpan persiapan</button></form>'
            % (int(detail["id"]), _e(detail["token_persiapan"]), _e(detail.get("persiapan_tersimpan") or ""))
        )

    waktu = "%s, %s (%d mnt)" % (panel_pages.tanggal_panjang(detail["mulai"]), detail["wib"].strftime("%H.%M"),
                                 int(detail["menit"]))
    return (
        '<aside class="jm-detail" aria-label="Detail sesi">'
        '<h2>%s</h2>'
        '<dl class="jm-dl">'
        '<dt>Waktu</dt><dd>%s</dd>'
        '<dt>Jenis</dt><dd>%s (Pertemuan %d)</dd>'
        '<dt>Guru utama</dt><dd>%s%s</dd>'
        '<dt>Status</dt><dd>%s</dd>'
        '<dt>Target / topik</dt><dd>%s</dd>'
        '</dl>%s%s'
        '<div class="pg-aksi">%s</div></aside>'
        % (
            _e(detail["judul"]), _e(waktu),
            "Mini Class" if detail["jenis"] == "mini" else "Private", int(detail["ke"]),
            _e(detail["guru_utama"]), " (Anda pengganti)" if detail.get("pengganti") else "",
            _e(_LABEL_STATUS.get(detail["status"], detail["status"])),
            _e(detail.get("topik") or "Belum dicatat"),
            peta, blok_pengganti, "".join(aksi),
        )
    )


def halaman_kalender(ident, data: Mapping, menu_html: str) -> bytes:
    """Render `/guru/jadwal-mengajar`."""
    tampil = data["tampil"]
    f = data["f"]
    minggu_str = data.get("minggu_str")
    bulan_str = data.get("bulan_str")
    chips = "".join(
        '<a class="jm-chip" href="%s"%s>%s</a>' % (
            _e(_url(tampil, kode, minggu=minggu_str, bulan=bulan_str)),
            ' aria-current="true"' if kode == f else "",
            _e(label),
        )
        for kode, label in _LABEL_FILTER
    )
    mode_tautan = (
        '<a class="jm-chip" href="%s"%s>Minggu</a>'
        '<a class="jm-chip" href="%s"%s>Bulan</a>'
        % (
            _e(_url("minggu", f, minggu=data["minggu_kini"])),
            ' aria-current="true"' if tampil == "minggu" else "",
            _e(_url("bulan", f, bulan=data["bulan_kini"])),
            ' aria-current="true"' if tampil == "bulan" else "",
        )
    )
    nav = (
        '<div class="jm-nav"><a href="%s">&lsaquo; Sebelumnya</a>'
        '<a href="%s">Hari ini</a>'
        '<a href="%s">Berikutnya &rsaquo;</a></div>'
        % (_e(data["nav_sebelum"]), _e(data["nav_ini"]), _e(data["nav_sesudah"]))
    )
    aktif_id = data["detail"]["id"] if data.get("detail") else None
    kalender_html = (
        _grid_minggu(data["senin"], data["sesi"], f, minggu_str, aktif_id)
        if tampil == "minggu"
        else _grid_bulan(data["tahun"], data["bulan"], data["sesi"], f, bulan_str, aktif_id)
    )
    utama = (
        '<div class="pg-tata">%s<main class="pg-isi jm-tata" aria-labelledby="judul-jm">'
        '<header class="jm-baris"><div><h1 id="judul-jm">Jadwal Mengajar</h1><p class="pg-meta">%s</p></div>'
        '<div class="jm-chip-baris">%s</div></header>'
        '<div class="jm-baris"><div class="jm-chip-baris">%s</div>%s</div>'
        '<div class="jm-grid2"><div>%s</div>%s</div>'
        '</main></div>'
        % (menu_html, _e(data["judul_periode"]), mode_tautan, chips, nav, kalender_html,
           _panel_detail(data.get("detail")))
    )
    return _halaman_stitch("Jadwal Mengajar", panel_pages.GAYA + GAYA + utama, ident=ident,
                           kelas_bungkus=panel_pages.KELAS_BUNGKUS, privat=True)

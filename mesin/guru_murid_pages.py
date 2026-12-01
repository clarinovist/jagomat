"""Render Panel Guru "Murid saya" dan profil satu murid (Fase 5 sisa mockup). Murni render, tanpa I/O.

Tanpa kontak orang tua, kunci, malrule, kode diagnosis, atau id anak di HTML (id order hanya di URL profil). Semua nilai
di-escape. Tanpa JS.
"""
from __future__ import annotations

import html
from typing import Mapping, Sequence

import design_tokens as T
from datetime import datetime, timedelta
from guru_panel_ikon import ikon
from teacher_shell import _halaman_stitch

RUTE = "/guru/murid"
KELAS_BUNGKUS = "murid-guru-st"
NAMA_PAKET = {"private": "Private", "mini": "Mini Class"}
LABEL_HADIR = {"hadir": "Hadir", "izin": "Izin", "absen": "Tidak hadir", "tidak_hadir": "Tidak hadir"}
GAYA = f"""<style>
.mg-st {{ display: grid; gap: {T.SP_4}; }}
.mg-kartu {{ background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS};
  border-radius: {T.RADIUS_SEDANG}; padding: {T.SP_4}; display: grid; gap: {T.SP_3}; }}
.mg-kartu h2 {{ margin: 0; font-size: {T.UKURAN_BAGIAN_DEWASA}; }}
.mg-meta {{ color: {T.TEKS_SUBTLE}; font-size: {T.UKURAN_TEKS_LABEL}; margin: 0; }}
.mg-skor {{ font-size: 2.25rem; font-weight: 800; margin: 0; }}
.mg-titik {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(2.75rem, 1fr)); gap: {T.SP_2};
  list-style: none; margin: 0; padding: 0; }}
.mg-titik li {{ border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; border-radius: {T.RADIUS_KECIL}; padding: {T.SP_2}; }}
.mg-daftar {{ margin: 0; padding-left: 1.25rem; display: grid; gap: {T.SP_1}; }}
.mg-tautan {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
.mg-st h1 {{ margin: 0; font-size: 1.5rem; }}
.mg-kepala {{ grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; }}
.mg-inisial {{ display: grid; place-items: center; width: 3rem; height: 3rem; border-radius: {T.RADIUS_BULAT};
  background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font-weight: 800; font-size: 1.25rem; }}
.mg-kepala-kartu {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: {T.SP_2}; }}
.mg-dua {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: {T.SP_4}; align-items: start; }}
.mg-kolom {{ display: grid; gap: {T.SP_4}; min-width: 0; align-content: start; }}
</style>"""

GAYA_PANEL = f"""<style>
/* Panel Guru (menu samping): kartu bersudut besar, kehadiran bulat, ubin angka Latihan Harian, tombol Masuk kelas amber. */
.pg-tata .mg-kartu {{ border-color: {T.ANAK_BORDER}; border-radius: {T.RADIUS_KARTU_BESAR}; }}
.mg-daftar-kartu {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_3};
  grid-template-columns: repeat(auto-fill, minmax(17rem, 1fr)); }}
.mg-murid-st {{ display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: {T.SP_3}; align-items: center;
  padding: {T.SP_3} {T.SP_4}; background: {T.LATAR_KARTU}; border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; color: {T.TEKS_JUDUL}; text-decoration: none; }}
.mg-murid-st:hover {{ border-color: {T.AKSEN_TEAL_TUA}; background: {T.ANAK_AKSEN_LATAR}; }}
.mg-murid-st:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.mg-murid-teks {{ display: grid; gap: {T.SP_1}; min-width: 0; overflow-wrap: anywhere; }}
.pg-tata .mg-dua-kolom {{ grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr); }}
.pg-tata .mg-inisial {{ background: {T.ANAK_HEADER_AVATAR_LATAR}; color: {T.ANAK_HEADER_AVATAR_TEKS}; width: 3.5rem; height: 3.5rem; }}
.pg-tata .mg-kepala {{ padding: 0; border: 0; background: transparent; }}
.pg-tata .mg-tombol {{ background: {T.AKSEN_MURID_AMBER}; color: {T.TEKS_JUDUL}; border-radius: {T.RADIUS_SEDANG};
  box-shadow: 0 3px 0 {T.ANAK_PERHATIAN_TEKS}; gap: {T.SP_2}; }}
.pg-tata .mg-tombol-garis {{ background: {T.LATAR_KARTU}; color: {T.AKSEN_TEAL_TUA}; box-shadow: none;
  border-radius: {T.RADIUS_PIL}; }}
.pg-tata .mg-meter li {{ grid-template-columns: 7rem minmax(0, 1fr) 2.5rem; }}
.pg-tata .mg-meter meter {{ accent-color: {T.AKSEN_MURID_UTAMA}; }}
.pg-tata .mg-titik {{ grid-template-columns: repeat(auto-fill, minmax(2rem, 1fr)); }}
.pg-tata .mg-titik li {{ border-radius: 50%; width: 2rem; height: 2rem; padding: 0; min-height: 0; display: grid;
  place-items: center; background: {T.ANAK_NETRAL_LATAR}; border: 0; font-size: {T.UKURAN_TEKS_LABEL}; }}
.pg-tata .mg-titik .mg-hadir {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.pg-tata .mg-titik .mg-absen {{ background: {T.LATAR_UBIN_KORAL}; color: {T.AKSEN_KORAL_TUA}; border: 2px solid {T.AKSEN_MURID_KORAL}; }}
.pg-tata .mg-angka div {{ border: {T.TEBAL_GARIS} solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_SEDANG}; padding: {T.SP_2} {T.SP_3};
  background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.pg-tata .mg-pil-perlu {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.pg-tata .mg-pil-aktif {{ background: {T.ANAK_INFO_LATAR}; color: {T.ANAK_INFO_TEKS}; }}
.pg-tata .mg-urutan {{ counter-reset: urut; }}
.pg-tata .mg-urutan li {{ counter-increment: urut; border-bottom: 0; padding-bottom: 0; }}
.pg-tata .mg-urutan li > span:first-child::before {{ content: counter(urut); display: inline-grid; place-items: center;
  width: 1.5rem; height: 1.5rem; margin-right: {T.SP_2}; border-radius: 50%; background: {T.ANAK_NETRAL_LATAR};
  font-weight: 800; font-size: {T.UKURAN_TEKS_LABEL}; }}
.pg-tata .mg-urutan li:first-child > span:first-child::before {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
@media (max-width: {T.ANAK_BATAS_HP}) {{
  .pg-tata .mg-dua-kolom {{ grid-template-columns: minmax(0, 1fr); }}
  .pg-tata .mg-meter li {{ grid-template-columns: minmax(0, 1fr) 2.5rem; }}
}}
.mg-meter, .mg-urutan, .mg-tugas {{ list-style: none; margin: 0; padding: 0; display: grid; gap: {T.SP_2}; }}
.mg-meter li {{ display: grid; grid-template-columns: 8rem minmax(0, 1fr) 2.5rem; align-items: center; gap: {T.SP_2}; }}
.mg-meter meter {{ width: 100%; height: {T.SP_3}; }}
.mg-urutan li, .mg-tugas li {{ display: flex; justify-content: space-between; align-items: center; gap: {T.SP_2};
  padding-bottom: {T.SP_2}; border-bottom: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; }}
.mg-pil {{ display: inline-block; padding: 0 {T.SP_2}; border-radius: {T.RADIUS_PIL}; background: {T.LATAR_SEKUNDER_NETRAL};
  color: {T.TEKS_JUDUL}; font-size: {T.UKURAN_TEKS_LABEL}; font-weight: 700; white-space: nowrap; text-decoration: none; }}
.mg-pil-aktif {{ background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; }}
.mg-pil-perlu {{ background: {T.AKSEN_KORAL_TUA}; color: {T.TEKS_PUTIH}; }}
.mg-pola {{ margin: 0; padding: {T.SP_3}; border-radius: {T.RADIUS_KECIL}; background: {T.LATAR_CATATAN}; }}
.mg-kotak {{ display: grid; place-items: center; min-height: 2.5rem; text-align: center; font-weight: 700; }}
.mg-hadir {{ background: {T.LATAR_TERSIMPAN}; color: {T.TEKS_TERSIMPAN}; }}
.mg-absen {{ background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; }}
.mg-sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
.mg-angka {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: {T.SP_2}; }}
.mg-angka strong {{ display: block; font-size: 1.25rem; }}
.mg-aksi {{ display: flex; flex-wrap: wrap; gap: {T.SP_2}; }}
.mg-tombol {{ display: inline-flex; align-items: center; min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_4};
  border-radius: {T.RADIUS_SEDANG}; background: {T.AKSEN_TEAL_TUA}; color: {T.TEKS_PUTIH}; font-weight: 700;
  text-decoration: none; }}
.mg-tombol-garis {{ background: transparent; color: {T.AKSEN_TEAL_TUA}; border: {T.TEBAL_GARIS} solid {T.AKSEN_TEAL_TUA}; }}
@media (max-width: {T.ANAK_BATAS_HP}) {{
  .mg-dua, .mg-kepala {{ grid-template-columns: minmax(0, 1fr); }}
  .mg-meter li {{ grid-template-columns: minmax(0, 1fr) 2.5rem; }}
  .mg-meter meter {{ grid-column: 1 / -1; grid-row: 2; }}
}}
</style>"""



_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def _pendek(baku: str) -> str:
    """'2026-11-23T09:00:00' (UTC) -> '23 Nov 16.00'."""
    w = datetime.strptime(baku, "%Y-%m-%dT%H:%M:%S") + timedelta(hours=7)
    return "%d %s %s" % (w.day, _BULAN[w.month - 1], w.strftime("%H.%M"))


def _tanggal_cek(teks) -> str:
    """'2026-11-14' (atau dengan jam) -> '14 Nov'; teks lain apa adanya."""
    try:
        tanggal = datetime.strptime(str(teks)[:10], "%Y-%m-%d")
    except ValueError:
        return str(teks)
    return "%d %s" % (tanggal.day, _BULAN[tanggal.month - 1])


def _jam(baku: str) -> str:
    return (datetime.strptime(baku, "%Y-%m-%dT%H:%M:%S") + timedelta(hours=7)).strftime("%H.%M")


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _bungkus(judul: str, isi: str, ident) -> bytes:
    badan = '<main class="mg-st"><header><h1>%s</h1></header>%s<p><a class="mg-tautan" href="/guru">Kembali ke ruang ' \
            'guru</a></p></main>' % (_e(judul), isi)
    return _halaman_stitch(judul, GAYA + badan, ident=ident, kelas_bungkus=KELAS_BUNGKUS, privat=True)


def _bungkus_tanpa_judul(judul: str, isi: str, ident, menu_html: str) -> bytes:
    badan = '<main class="mg-st">%s</main>' % isi
    if menu_html:
        badan = '<div class="pg-tata">%s%s</div>' % (menu_html, badan)
    return _halaman_stitch(judul, GAYA + (GAYA_PANEL if menu_html else "") + badan, ident=ident,
                           kelas_bungkus=KELAS_BUNGKUS, privat=True)


def _kartu_murid(m: Mapping, identitas: Mapping) -> str:
    info = identitas.get(m["siswa_id"], {})
    nama = info.get("nama", "Anak")
    paket = NAMA_PAKET.get(m["paket"], m["paket"]) + (" (%s)" % m["nama_kelompok"] if m.get("nama_kelompok") else "")
    return ('<li><a class="mg-murid-st" href="%s/%s"><span class="mg-inisial" aria-hidden="true">%s</span>'
            '<span class="mg-murid-teks"><strong>%s</strong><span class="mg-meta">%s &middot; %s</span></span>'
            '<span class="mg-pil">%s</span></a></li>'
            % (RUTE, _e(m["order_id"]), _e(nama[:1].upper()), _e(nama), _e(info.get("kode") or "tanpa kode"), _e(paket),
               _e(NAMA_PAKET.get(m["paket"], m["paket"]))))


def _daftar_panel(murid: Sequence[Mapping], identitas: Mapping) -> str:
    """Panel Guru: kartu per murid (avatar, nama, kode, paket) seperti kepala profil di mockup."""
    if not murid:
        isi = '<section class="mg-kartu"><p class="mg-meta">Belum ada murid aktif yang ditempatkan ke Anda.</p></section>'
        sub = "Belum ada murid aktif"
    else:
        isi = '<ul class="mg-daftar-kartu">%s</ul>' % "".join(_kartu_murid(m, identitas) for m in murid)
        sub = "%d murid aktif" % len(murid)
    return ('<header><h1>Murid saya</h1><p class="mg-meta">%s</p></header>%s' % (sub, isi))


def halaman_daftar(ident, murid: Sequence[Mapping], identitas: Mapping, menu_html: str = "") -> bytes:
    if not murid:
        isi = '<section class="mg-kartu"><p class="mg-meta">Belum ada murid aktif yang ditempatkan ke Anda.</p></section>'
    else:
        baris = "".join('<li><a class="mg-tautan" href="%s/%s">%s</a> &middot; %s &middot; %s</li>' % (
            RUTE, _e(m["order_id"]), _e(identitas.get(m["siswa_id"], {}).get("nama", "Anak")),
            _e(identitas.get(m["siswa_id"], {}).get("kode") or "tanpa kode"),
            _e(NAMA_PAKET.get(m["paket"], m["paket"]) + (" (%s)" % m["nama_kelompok"] if m.get("nama_kelompok") else "")))
            for m in murid)
        isi = '<section class="mg-kartu"><h2>Murid aktif</h2><ul class="mg-daftar">%s</ul></section>' % baris
    if menu_html:
        return _bungkus_tanpa_judul("Murid saya", _daftar_panel(murid, identitas), ident, menu_html)
    return _bungkus("Murid saya", isi, ident)


def _bagian_peta(peta, order_id: str, laporan_aktif: bool = False) -> str:
    if peta is None:
        return ('<section class="mg-kartu"><h2>Peta Kemampuan</h2>'
                '<p class="mg-meta">Laporan Peta belum terbit untuk murid ini.</p></section>')
    materi = "".join(
        '<li><span>%s</span><meter min="0" max="%d" value="%d" aria-label="%s: %d dari %d benar"></meter>'
        '<span class="mg-meta">%d/%d</span></li>' % (_e(m["materi"]), m["total"], m["benar"], _e(m["materi"]), m["benar"],
                                                    m["total"], m["benar"], m["total"]) for m in peta["materi"])
    pola = ('<p class="mg-pola"><strong>Pola salah utama:</strong> %s.</p>' % _e(", ".join(peta["pola"]))
            if peta.get("pola") else "")
    return ('<section class="mg-kartu"><div class="mg-kepala-kartu"><h2>Peta Kemampuan</h2>'
            '<span class="mg-meta">Cek %s &middot; %d/100 &middot; %s</span></div><ul class="mg-meter">%s</ul>%s'
            '%s</section>'
            % (_e(_tanggal_cek(peta["tanggal"])), peta["skor"], _e(peta["kategori"]), materi, pola,
               '<p><a class="mg-tombol mg-tombol-garis" href="%s/%s/laporan">Buka laporan lengkap</a></p>'
               % (RUTE, _e(order_id)) if laporan_aktif else ""))


def _bagian_urutan(peta) -> str:
    if peta is None:
        return ""
    if not peta["urutan"]:
        isi = '<p class="mg-meta">Semua materi Peta sudah tepat.</p>'
    else:
        isi = '<ol class="mg-urutan">%s</ol>' % "".join(
            '<li><span>%s</span><span class="mg-pil%s">%s</span></li>' % (
                _e(u), " mg-pil-aktif" if i == 0 else "", "Sedang dilatih" if i == 0 else "Berikutnya")
            for i, u in enumerate(peta["urutan"]))
    return '<section class="mg-kartu"><h2>Urutan belajar</h2>%s</section>' % isi


def _bagian_titik(titik) -> str:
    if not titik:
        return '<section class="mg-kartu"><h2>Kehadiran</h2><p class="mg-meta">Belum ada pertemuan.</p></section>'
    hadir = sum(1 for t in titik if t["sudah_mulai"] and t["hadir"] == "hadir")
    sudah = sum(1 for t in titik if t["sudah_mulai"])
    kotak = []
    for t in titik:
        if not t["sudah_mulai"]:
            tanda, kelas, label = str(t["ke"]), "", "Belum mulai"
        elif t["hadir"] == "hadir":
            tanda, kelas, label = "&#10003; %d" % t["ke"], " mg-hadir", "Hadir"
        else:
            tanda, kelas, label = str(t["ke"]), " mg-absen", LABEL_HADIR.get(t["hadir"], "Belum dicatat")
        judul = "Pertemuan %d, %s: %s%s" % (t["ke"], _pendek(t["mulai"]), label,
                                           (" (%s)" % t["topik"]) if t.get("topik") else "")
        kotak.append('<li class="mg-kotak%s" title="%s"><span aria-hidden="true">%s</span><span class="mg-sr">%s</span></li>'
                     % (kelas, _e(judul), tanda, _e(judul)))
    return ('<section class="mg-kartu"><div class="mg-kepala-kartu"><h2>Kehadiran</h2><span class="mg-meta">%d dari %d'
            '</span></div><ul class="mg-titik">%s</ul></section>' % (hadir, sudah, "".join(kotak)))


def _status_tugas(t, diperiksa) -> str:
    if not t["selesai"]:
        return '<span class="mg-pil">Dikerjakan %d/%d soal</span>' % (t["dijawab"], t["jumlah"])
    skor = "%s/%s" % (t["benar"] if t["benar"] is not None else "-", t["jumlah"])
    if t["sesi_id"] in diperiksa:
        return '<span class="mg-pil">Diperiksa &middot; %s</span>' % _e(skor)
    if t.get("pertemuan_ke"):
        return ('<a class="mg-pil mg-pil-perlu" href="/guru/periksa/%d">Perlu diperiksa &middot; %s</a>'
                % (int(t["sesi_id"]), _e(skor)))
    return '<span class="mg-pil">Terkirim &middot; %s</span>' % _e(skor)


def _bagian_tugas(tugas, diperiksa=frozenset()) -> str:
    if not tugas:
        return '<section class="mg-kartu"><h2>Tugas</h2><p class="mg-meta">Belum ada tugas dari Anda.</p></section>'
    baris = []
    for t in tugas:
        ke = "Pertemuan %d &middot; " % t["pertemuan_ke"] if t.get("pertemuan_ke") else ""
        baris.append('<li><span>%s%s</span>%s</li>' % (ke, _e(t["label"]), _status_tugas(t, diperiksa)))
    return '<section class="mg-kartu"><h2>Tugas</h2><ul class="mg-tugas">%s</ul></section>' % "".join(baris)


def _bagian_harian(harian) -> str:
    if harian is None:
        return ""
    persen = round(100 * harian.soal_benar / harian.soal_dikerjakan) if harian.soal_dikerjakan else 0
    angka = (("%d hari" % harian.jumlah_hari, "dari 7 hari terakhir"), ("%d soal" % harian.soal_dikerjakan, "dikerjakan"),
             ("%d%%" % persen, "benar"))
    isi = "".join('<div><strong>%s</strong><span class="mg-meta">%s</span></div>' % (a, b) for a, b in angka)
    return ('<section class="mg-kartu"><div class="mg-kepala-kartu"><h2>Latihan Harian</h2>'
            '<span class="mg-pil">Termasuk les</span></div><div class="mg-angka">%s</div></section>' % isi)


def _tombol_masuk(masuk) -> str:
    if not masuk:
        return ""
    if masuk.get("tautan"):
        return ('<a class="mg-tombol" href="%s" target="_blank" rel="noopener noreferrer">%sMasuk kelas %s</a>'
                % (_e(masuk["tautan"]), ikon("video", 18, "pg-ik-tombol"), _e(_jam(masuk["mulai"]))))
    return '<span class="mg-meta">Les berikut %s &middot; Masuk kelas bisa ditekan mulai %s</span>' % (
        _e(_pendek(masuk["mulai"])), _e(_jam(masuk["buka_pada"])))


def _kepala(p) -> str:
    paket = NAMA_PAKET.get(p["paket"], p["paket"]) + (" (%s)" % p["kelompok"] if p.get("kelompok") else "")
    meta = " &middot; ".join(_e(x) for x in (p.get("kelas"), paket, p.get("jadwal"), p["kode"] or "Kode murid belum dibuat")
                             if x)
    return ('<section class="mg-kartu mg-kepala"><span class="mg-inisial" aria-hidden="true">%s</span>'
            '<div><h1>%s</h1><p class="mg-meta">%s</p></div><div class="mg-aksi">%s</div></section>'
            % (_e(p["nama"][:1].upper()), _e(p["nama"]), meta, _tombol_masuk(p.get("masuk"))))


def _bagian_tautan_ortu(tautan: str) -> str:
    """Blok "Kirim ulang tautan orang tua" (tautan yang sama, tanpa putar); kosong bila tidak berhak."""
    if not tautan:
        return ""
    return ('<section class="mg-kartu"><h2>Kirim ulang tautan orang tua</h2>'
            '<p class="mg-meta">Tautan pribadi anak ini; tautan yang sama, tidak diputar. Kirim hanya ke orang tua '
            'anak ini.</p><p><a class="mg-tautan" href="%s">%s</a></p></section>' % (_e(tautan), _e(tautan)))


def halaman_profil(ident, p: Mapping, menu_html: str = "", *, laporan_aktif: bool = False,
                   tautan_ortu: str = "") -> bytes:
    kiri = (_bagian_peta(p["peta"], p["order_id"], laporan_aktif)
            + _bagian_tugas(p["tugas"], p.get("diperiksa", frozenset())))
    kanan = _bagian_urutan(p["peta"]) + _bagian_titik(p["titik"]) + _bagian_harian(p["harian"])
    # Panel Guru: dua kolom bebas (kiri Peta + Tugas, kanan Urutan + Kehadiran + Latihan Harian) seperti mockup.
    kolom = ('<div class="mg-dua mg-dua-kolom"><div class="mg-kolom">%s</div><div class="mg-kolom">%s</div></div>' % (kiri, kanan)
             if menu_html else '<div class="mg-dua">' + kiri + kanan + '</div>')
    isi = (_kepala(p) + kolom + _bagian_tautan_ortu(tautan_ortu)
        + '<p><a class="mg-tautan" href="%s">Semua murid saya</a></p>' % RUTE)
    return _bungkus_tanpa_judul(p["nama"], isi, ident, menu_html)


def halaman_laporan(ident, nama: str, order_id: str, blok: str, gaya: str, menu_html: str = "") -> bytes:
    """Laporan Peta lengkap yang sama dengan halaman orang tua (renderer murni `peta_laporan_ortu_pages`)."""
    isi = ('<p><a class="mg-tautan" href="%s/%s">Kembali ke profil %s</a></p>%s'
           % (RUTE, _e(order_id), _e(nama), blok or '<section class="mg-kartu"><p class="mg-meta">Laporan Peta belum '
              'terbit untuk murid ini.</p></section>'))
    return _bungkus_tanpa_judul("Peta Kemampuan " + nama, "<style>%s</style>" % gaya + isi, ident, menu_html)

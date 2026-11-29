"""Render Panel Guru "Murid saya" dan profil satu murid (Fase 5 sisa mockup). Murni render, tanpa I/O.

Tanpa kontak orang tua, kunci, malrule, kode diagnosis, atau id anak di HTML (id order hanya di URL profil). Semua nilai
di-escape. Tanpa JS.
"""
from __future__ import annotations

import html
from typing import Mapping, Sequence

import design_tokens as T
from datetime import datetime, timedelta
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
.mg-titik {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(6.5rem, 1fr)); gap: {T.SP_2};
  list-style: none; margin: 0; padding: 0; }}
.mg-titik li {{ border: {T.TEBAL_GARIS} solid {T.BORDER_HALUS}; border-radius: {T.RADIUS_KECIL}; padding: {T.SP_2}; }}
.mg-daftar {{ margin: 0; padding-left: 1.25rem; display: grid; gap: {T.SP_1}; }}
.mg-tautan {{ color: {T.AKSEN_TEAL_TUA}; font-weight: 700; }}
</style>"""


_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def _pendek(baku: str) -> str:
    """'2026-11-23T09:00:00' (UTC) -> '23 Nov 16.00'."""
    w = datetime.strptime(baku, "%Y-%m-%dT%H:%M:%S") + timedelta(hours=7)
    return "%d %s %s" % (w.day, _BULAN[w.month - 1], w.strftime("%H.%M"))


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _bungkus(judul: str, isi: str, ident) -> bytes:
    badan = '<main class="mg-st"><header><h1>%s</h1></header>%s<p><a class="mg-tautan" href="/guru">Kembali ke ruang ' \
            'guru</a></p></main>' % (_e(judul), isi)
    return _halaman_stitch(judul, GAYA + badan, ident=ident, kelas_bungkus=KELAS_BUNGKUS, privat=True)


def halaman_daftar(ident, murid: Sequence[Mapping], identitas: Mapping) -> bytes:
    if not murid:
        isi = '<section class="mg-kartu"><p class="mg-meta">Belum ada murid aktif yang ditempatkan ke Anda.</p></section>'
    else:
        baris = "".join('<li><a class="mg-tautan" href="%s/%s">%s</a> &middot; %s &middot; %s</li>' % (
            RUTE, _e(m["order_id"]), _e(identitas.get(m["siswa_id"], {}).get("nama", "Anak")),
            _e(identitas.get(m["siswa_id"], {}).get("kode") or "tanpa kode"),
            _e(NAMA_PAKET.get(m["paket"], m["paket"]) + (" (%s)" % m["nama_kelompok"] if m.get("nama_kelompok") else "")))
            for m in murid)
        isi = '<section class="mg-kartu"><h2>Murid aktif</h2><ul class="mg-daftar">%s</ul></section>' % baris
    return _bungkus("Murid saya", isi, ident)


def _bagian_peta(peta) -> str:
    if peta is None:
        return ('<section class="mg-kartu"><h2>Ringkasan Peta Kemampuan</h2>'
                '<p class="mg-meta">Laporan Peta belum terbit untuk murid ini.</p></section>')
    materi = "".join("<li>%s: %d/%d benar</li>" % (_e(m["materi"]), m["benar"], m["total"]) for m in peta["materi"])
    urutan = "".join("<li>%s</li>" % _e(u) for u in peta["urutan"]) or "<li>Semua materi sudah tepat.</li>"
    return ('<section class="mg-kartu"><h2>Ringkasan Peta Kemampuan</h2><p class="mg-skor">%d</p>'
            '<p class="mg-meta">%s &middot; cek %s</p><h3>Materi (terlemah dulu)</h3><ul class="mg-daftar">%s</ul>'
            '<h3>Urutan belajar</h3><ol class="mg-daftar">%s</ol></section>'
            % (peta["skor"], _e(peta["kategori"]), _e(peta["tanggal"]), materi, urutan))


def _bagian_titik(titik) -> str:
    if not titik:
        return '<section class="mg-kartu"><h2>Kehadiran</h2><p class="mg-meta">Belum ada pertemuan.</p></section>'
    isi = "".join("<li><strong>Ke-%d</strong><br><span class=\"mg-meta\">%s</span><br>%s%s</li>" % (
        t["ke"], _e(_pendek(t["mulai"])),
        _e(LABEL_HADIR.get(t["hadir"], "Belum dicatat") if t["sudah_mulai"] else "Belum mulai"),
        ("<br><span class=\"mg-meta\">%s</span>" % _e(t["topik"])) if t.get("topik") else "") for t in titik)
    return '<section class="mg-kartu"><h2>Kehadiran pertemuan</h2><ul class="mg-titik">%s</ul></section>' % isi


def _bagian_tugas(tugas) -> str:
    if not tugas:
        return '<section class="mg-kartu"><h2>Tugas</h2><p class="mg-meta">Belum ada tugas dari Anda.</p></section>'
    baris = []
    for t in tugas:
        ke = "Pertemuan %d &middot; " % t["pertemuan_ke"] if t.get("pertemuan_ke") else ""
        if t["selesai"]:
            status = "Terkirim: %s/%s benar" % (t["benar"] if t["benar"] is not None else "-", t["jumlah"])
        else:
            status = "Dikerjakan %d/%d soal" % (t["dijawab"], t["jumlah"])
        baris.append("<li>%s%s &middot; %s</li>" % (ke, _e(t["label"]), _e(status)))
    return '<section class="mg-kartu"><h2>Tugas</h2><ul class="mg-daftar">%s</ul></section>' % "".join(baris)


def _bagian_harian(harian) -> str:
    if harian is None:
        return ""
    persen = round(100 * harian.soal_benar / harian.soal_dikerjakan) if harian.soal_dikerjakan else 0
    hari = " ".join("&#9679;" if ada else "&#9675;" for _t, ada in harian.hari)
    return ('<section class="mg-kartu"><h2>Latihan Harian 7 hari</h2><p>%s</p><p class="mg-meta">%d hari latihan '
            '&middot; %d soal &middot; %d%% benar</p></section>'
            % (hari, harian.jumlah_hari, harian.soal_dikerjakan, persen))


def halaman_profil(ident, p: Mapping) -> bytes:
    paket = NAMA_PAKET.get(p["paket"], p["paket"]) + (" &middot; %s" % _e(p["kelompok"]) if p.get("kelompok") else "")
    kepala = ('<section class="mg-kartu"><p class="mg-meta">%s</p><p class="mg-meta">%s</p>'
              '<p><a class="mg-tautan" href="%s">Semua murid saya</a></p></section>'
              % (_e(p["kode"] or "Kode murid belum dibuat"), paket, RUTE))
    isi = kepala + _bagian_peta(p["peta"]) + _bagian_titik(p["titik"]) + _bagian_tugas(p["tugas"]) + \
        _bagian_harian(p["harian"])
    return _bungkus(p["nama"], isi, ident)

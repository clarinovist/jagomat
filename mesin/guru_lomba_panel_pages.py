"""Panel samping Lomba guru (T4b-C, C3): satu anak untuk satu event, dengan persen per topik, sesi, dan Atur.

Form Atur hanya untuk event aktif. Isinya POST ke rute pengaturan yang sama dengan halaman Latihan anak, dengan `event`
dan `kembali` (diverifikasi server). Event arsip tampil baca-saja. Semua teks dari DB di-escape.
"""
from __future__ import annotations

import html

import contest_guru_pages as H
import contest_paket as PK
import contest_results as R
import contest_results_pages as RP
import guru_lomba_panel_baca as panel
import guru_v2_shell as S
from contest_format import persen, tanggal_wib

P = S.P
BATAS_SESI_PANEL = 20
TEKS_BAWAAN = "Bawaan dari event. Ubah di sini hanya untuk %s."
TEKS_ARSIP = "Event sudah diarsipkan. Pengaturan hanya bisa diubah saat event aktif."
TEKS_ASAL_KUMPUL = "Asal kumpul: %d menit, %d terisi. Tidak dihitung."
TEKS_LIHAT_SOAL = "Kamu bisa membuka soal per nomor beserta pembahasannya dari tiap sesi."
TEKS_BELUM_SESI = "Belum ada sesi latihan yang selesai."
TEKS_BELUM_TOPIK = "Belum ada sesi sah untuk dihitung."


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _topik(progres: R.Progres) -> str:
    if not progres.per_topik_total:
        return '<p class="%ssub">%s</p>' % (P, TEKS_BELUM_TOPIK)
    return "".join(
        '<div class="%sbar-m"><span>%s</span><div class="%sbar"><i style="width:%d%%"></i></div>'
        '<span class="%sn">%d%%<small> (%d/%d)</small></span></div>'
        % (P, _e(RP.label_topik(n.topik)), P, persen(n.benar, n.total), P,
           persen(n.benar, n.total), n.benar, n.total)
        for n in progres.per_topik_total)


def _sesi_item(siswa_id: int, sesi: R.RingkasSesi) -> str:
    menit = sesi.waktu_terpakai_detik // PK.DETIK_PER_MENIT
    asal = ('<p class="%ssub">%s</p>' % (P, _e(TEKS_ASAL_KUMPUL % (menit, sesi.terisi)))) if sesi.asal_kumpul else ""
    return (
        '<li class="%sbaris"><strong>%s · %s</strong> <span class="%ssub">%d soal · %d menit</span> '
        '<span class="%sn">%d/%d</span> <a href="%s">Lihat soal</a>%s</li>'
        % (P, _e(H.label_jenis_riwayat(sesi)), _e(tanggal_wib(sesi.mulai_epoch)), P, sesi.jumlah_soal, menit,
           P, sesi.nilai, sesi.jumlah_soal, _e(H.alamat_detail(siswa_id, sesi.sesi_id)), asal))


def _sesi(siswa_id: int, progres: R.Progres) -> str:
    if not progres.sesi:
        return '<p class="%ssub">%s</p>' % (P, TEKS_BELUM_SESI)
    terbaru = tuple(reversed(progres.sesi))[:BATAS_SESI_PANEL]
    baris = "".join(_sesi_item(siswa_id, s) for s in terbaru)
    return ('<ul class="%sdaftar">%s</ul><p class="%ssub">%s</p>' % (P, baris, P, TEKS_LIHAT_SOAL))


def _radio_hitung_mundur(tampil: bool) -> str:
    return ('<fieldset class="%sfs"><legend>Hitung mundur</legend>'
            '<label><input type="radio" name="hitung_mundur" value="1"%s> Tampil</label> '
            '<label><input type="radio" name="hitung_mundur" value="0"%s> Sembunyikan</label></fieldset>'
            % (P, " checked" if tampil else "", "" if tampil else " checked"))


def _atur(p: panel.PanelAnak, token: str) -> str:
    sid = int(p.anak.siswa_id)
    return (
        '<form class="%sform-atur" method="post" action="%s">' % (P, H.alamat_pengaturan(sid))
        + '<h3>Atur untuk %s</h3>' % _e(p.anak.nama)
        + '<input type="hidden" name="token" value="%s">' % _e(token)
        + '<input type="hidden" name="aktif" value="1">'
        + '<input type="hidden" name="event" value="%s">' % _e(p.event_id)
        + '<input type="hidden" name="kembali" value="%s">' % _e(H.alamat_panel(p.event_id, sid))
        + '<label class="hl-isian">Target latihan harian <select name="target">%s</select></label>'
        % H._pilihan_target(p.penugasan, p.paket)
        + H._isian_durasi(p.penugasan, PK.MODE_LATIHAN, p.paket)
        + H._isian_durasi(p.penugasan, PK.MODE_SIMULASI, p.paket)
        + _radio_hitung_mundur(H._hitung_mundur_tampil(p.penugasan, p.paket))
        + '<p class="%ssub">%s</p>' % (P, _e(TEKS_BAWAAN % p.anak.nama))
        + '<button class="%st %st-teal" type="submit">Simpan</button></form>' % (P, P))


def panel_html(p: panel.PanelAnak, token: str = "") -> str:
    """Panel samping satu anak: judul, persen per topik, daftar sesi, dan Atur (event aktif) atau catatan arsip."""
    atur = _atur(p, token) if p.aktif else '<p class="%ssub">%s</p>' % (P, _e(TEKS_ARSIP))
    isi = (
        '<h2>%s · Latihan dan simulasi</h2>' % _e(p.anak.nama)
        + '<h3>Nilai per topik</h3>' + _topik(p.progres)
        + '<h3>Sesi</h3>' + _sesi(int(p.anak.siswa_id), p.progres)
        + atur)
    return S.kartu(isi, "%spanel-anak" % P)

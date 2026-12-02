"""Form "Buat tugas" Panel Guru v2 mengikuti mockup (P6f): Untuk, Kelas, Topik, Kompetensi, Tingkat kesulitan,
Jumlah soal, Tenggat.

Server menerima `token, untuk, topik, jumlah, tenggat` dan `kesulitan` (`guru_tugas_penilaian_http.KUNCI_FORM_V2`).
Tingkat kesulitan (keputusan Pemilik 3 Des 2026): Mudah, Sedang, Sulit dengan label relatif kelas anak; label itu
hanya untuk panel guru. Campur belum dibangun dan tampil nonaktif dengan "segera" tanpa `name`. Kompetensi belum ada
di katalog, jadi juga nonaktif dengan "segera". Kelas hanya tampilan: diisi dari `data-kelas`
opsi Untuk yang dipilih (`guru_panel_v2_browser.SKRIP_KELAS_UNTUK`); nilai awal dari opsi terpilih, jadi tanpa JS
pun benar untuk pilihan awal.
"""
from __future__ import annotations

from typing import Mapping, Sequence

import guru_tugas_kesulitan as gtk
import guru_v2_shell as S

P = S.P
_e = S._e
JUMLAH_PILIHAN = (5, 8, 10)
JUMLAH_BAWAAN = 8
KELAS_KELOMPOK = "Sesuai anggota kelompok"
ID_KELAS = "bt-kelas"


def _opsi_untuk(opsi: Sequence[Mapping], terpilih: str) -> str:
    return "".join(
        '<option value="%s" data-kelas="%s"%s>%s</option>'
        % (_e(o["kode"]), _e(o["kelas"]), " selected" if o["kode"] == terpilih else "", _e(o["label"]))
        for o in opsi
    )


def _kelas_awal(opsi: Sequence[Mapping], terpilih: str) -> str:
    cocok = next((o for o in opsi if o["kode"] == terpilih), opsi[0])
    return cocok["kelas"]


def _jumlah() -> str:
    return "".join(
        '<label class="%spil %spil-r"><input type="radio" name="jumlah" value="%d"%s required>%d</label>'
        % (P, P, n, " checked" if n == JUMLAH_BAWAAN else "", n)
        for n in JUMLAH_PILIHAN
    )


def _kesulitan() -> str:
    pil = "".join(
        '<label class="%spil %spil-r"><input type="radio" name="kesulitan" value="%s"%s>%s <small>%s</small></label>'
        % (P, P, kode, " checked" if kode == gtk.BAWAAN else "", gtk.LABEL_FORM[kode],
           gtk.LABEL_PER_SELISIH[gtk.GESERAN_LEVEL[kode]])
        for kode in gtk.KODE_SAH
    )
    campur = '<button class="%spil" type="button" disabled>Campur <small>segera</small></button>' % P
    return ('<div class="%sf">Tingkat kesulitan<div class="%spil-grup" role="radiogroup" aria-label="Tingkat kesulitan">'
            '%s%s</div></div>' % (P, P, pil, campur))


def form(*, aksi: str, token: str, opsi: Sequence[Mapping], topik: Sequence[tuple], terpilih: str,
         tanggal_min: str) -> str:
    """HTML kartu Buat tugas v2; `opsi` = [{kode, label, kelas}] milik guru, `topik` = [(id, label)]."""
    if not opsi:
        return '<h3>Buat tugas</h3><p class="%ssub">Belum ada murid atau kelompok aktif.</p>' % P
    opt_t = "".join('<option value="%s">%s</option>' % (_e(k), _e(lbl)) for k, lbl in topik)
    return (
        '<h3>Buat tugas</h3>'
        '<form method="post" action="%s"><input type="hidden" name="token" value="%s">'
        '<div class="%sform-t">'
        '<label>Untuk<select name="untuk" required data-kelas-ke="%s">%s</select></label>'
        '<label>Kelas<input id="%s" value="%s" readonly aria-readonly="true"></label>'
        '<label>Topik<select name="topik" required>%s</select></label>'
        '<label>Kompetensi <small>segera</small><select disabled><option>Segera tersedia</option></select></label>'
        '%s'
        '<div class="%sf">Jumlah soal<div class="%spil-grup" role="radiogroup" aria-label="Jumlah soal">%s</div></div>'
        '<label class="%spenuh">Tenggat (opsional)<input type="date" name="tenggat" min="%s">'
        '<small>Pengingat tenggat ke anak dan orang tua masuk antrean WhatsApp admin.</small></label>'
        '</div><div class="%sbaris-aksi" style="margin-top:12px">'
        '<button class="%st %st-koral" type="submit">Kirim tugas</button></div></form>'
        % (_e(aksi), _e(token), P, ID_KELAS, _opsi_untuk(opsi, terpilih), ID_KELAS,
           _e(_kelas_awal(opsi, terpilih)), opt_t, _kesulitan(), P, P, _jumlah(), P, _e(tanggal_min), P, P, P)
    )

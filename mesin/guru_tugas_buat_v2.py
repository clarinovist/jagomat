"""Form "Buat tugas" Panel Guru v2 mengikuti mockup (P6f): Untuk, Kelas, Topik, Kompetensi, Tingkat kesulitan,
Jumlah soal, Tenggat.

Server menerima `token, untuk, topik, jumlah, tenggat`, `kesulitan` (`guru_tugas_penilaian_http.KUNCI_FORM_V2`),
`kompetensi` (kosong = Semua kompetensi, jalur lama) dan `aksi`: "pratinjau" (tampilkan soal) atau "kirim" (buat
tugas). Tombol bawaan "Pratinjau soal" dan "Kirim tugas" memakai aksi itu; setelah pratinjau, baris tombol diganti
kartu pratinjau yang punya tombolnya sendiri.
Simpan draf (localStorage per perangkat, skrip Draf): tombol type=button tanpa name; form memuat data-draf-akun.
Tingkat kesulitan (keputusan Pemilik 3 Des 2026): Mudah, Sedang, Sulit dengan label relatif kelas anak; label itu
hanya untuk panel guru. Campur tidak dibangun dan tidak ditampilkan (keputusan Pemilik 7 Des 2026).
Kompetensi memakai `guru_tugas_kompetensi`: opsi tiap topik membawa `data-topik`, dan skrip
`guru_panel_v2_browser.SKRIP_KOMPETENSI_TOPIK` menyembunyikan opsi topik lain. Server tetap memvalidasi.
Topik disaring `SKRIP_TOPIK_LEVEL` menurut level anak dan Tingkat kesulitan; kelompok tetap melihat semua topik.
Kelas hanya tampilan: diisi dari `data-kelas`
opsi Untuk yang dipilih (`guru_panel_v2_browser.SKRIP_KELAS_UNTUK`); nilai awal dari opsi terpilih, jadi tanpa JS
pun benar untuk pilihan awal.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence

import guru_tugas_kesulitan as gtk
import guru_v2_shell as S
import templates
import topics

P = S.P
_e = S._e
JUMLAH_PILIHAN = (5, 8, 10, 15, 20, 30)
JUMLAH_BAWAAN = 8
KELAS_KELOMPOK = "Sesuai anggota kelompok"
ID_KELAS = "bt-kelas"
ID_TOPIK = "bt-topik"
ID_TOMBOL_DRAF = "bt-draf"
ID_STATUS_DRAF = "bt-draf-status"


def _opsi_untuk(opsi: Sequence[Mapping], terpilih: str) -> str:
    return "".join(
        '<option data-tingkat="%s" value="%s" data-kelas="%s"%s>%s</option>'
        % (_e(o.get("tingkat") or ""), _e(o["kode"]), _e(o["kelas"]), " selected" if o["kode"] == terpilih else "", _e(o["label"]))
        for o in opsi
    )


def _kelas_awal(opsi: Sequence[Mapping], terpilih: str) -> str:
    cocok = next((o for o in opsi if o["kode"] == terpilih), opsi[0])
    return cocok["kelas"]


def _jumlah(terpilih: str = str(JUMLAH_BAWAAN)) -> str:
    return "".join(
        '<label class="%spil %spil-r"><input type="radio" name="jumlah" value="%d"%s required>%d</label>'
        % (P, P, n, " checked" if str(n) == terpilih else "", n)
        for n in JUMLAH_PILIHAN
    )


def _opsi_topik(topik: Sequence[tuple], terpilih: str) -> str:
    return "".join(
        '<option data-level="%s" value="%s"%s>%s</option>'
        % (" ".join(topics.ambil(k).komposisi), _e(k), " selected" if k == terpilih else "", _e(lbl))
        for k, lbl in topik
    )


def _opsi_kompetensi(pilihan: Sequence[tuple], terpilih: str) -> str:
    """"Semua kompetensi" (nilai kosong, jalur lama) lalu (topik, template, nama) dengan `data-topik`."""
    semua = '<option value=""%s>Semua kompetensi</option>' % (" selected" if terpilih == "" else "")
    return semua + "".join(
        '<option value="%s" data-topik="%s"%s>%s</option>'
        % (_e(template), _e(topik), " selected" if template == terpilih else "", _e(nama))
        for topik, template, nama in pilihan
    )


def _kesulitan(terpilih: str = gtk.BAWAAN) -> str:
    pil = "".join(
        '<label class="%spil %spil-r"><input type="radio" data-geser="%d" name="kesulitan" value="%s"%s>%s <small>%s</small></label>'
        % (P, P, gtk.GESERAN_LEVEL[kode], kode, " checked" if kode == terpilih else "", gtk.LABEL_FORM[kode],
           gtk.LABEL_PER_SELISIH[gtk.GESERAN_LEVEL[kode]])
        for kode in gtk.KODE_SAH
    )
    return ('<div class="%sf">Tingkat kesulitan<div class="%spil-grup" role="radiogroup" aria-label="Tingkat kesulitan">'
            '%s</div></div>' % (P, P, pil))


def _nilai_tenggat(tenggat: str) -> str:
    return ' value="%s"' % _e(tenggat) if tenggat else ""


def tombol_draf() -> str:
    """Tombol Simpan draf: type=button tanpa name (tidak ikut dikirim); skrip Draf di klien yang melayaninya."""
    return '<button class="%st %st-garis" type="button" id="%s">Simpan draf</button>' % (P, P, ID_TOMBOL_DRAF)


def _status_draf() -> str:
    """Teks status aria-live untuk Simpan draf; diisi skrip Draf di klien."""
    return '<p class="%ssub" id="%s" aria-live="polite"></p>' % (P, ID_STATUS_DRAF)


def _baris_aksi(pratinjau_html: str) -> str:
    if pratinjau_html:
        return pratinjau_html
    return ('<div class="%sbaris-aksi" style="margin-top:12px">'
            '<button class="%st" type="submit" name="aksi" value="pratinjau">Pratinjau soal</button>'
            '%s'
            '<button class="%st %st-koral" type="submit" name="aksi" value="kirim">Kirim tugas</button></div>'
            % (P, P, tombol_draf(), P, P))


def form(*, aksi: str, token: str, akun_draf: str, opsi: Sequence[Mapping], topik: Sequence[tuple], terpilih: str,
         tanggal_min: str, isian: Optional[Mapping[str, str]] = None, pratinjau_html: str = "",
         kompetensi: Sequence[tuple] = ()) -> str:
    """HTML kartu Buat tugas v2; `opsi` = [{kode, label, kelas}] milik guru, `topik` = [(id, label)].

    `kompetensi` = [(topik_id, template_id, nama)] dari `guru_tugas_kompetensi.pilihan`. `isian` (topik, kesulitan,
    kompetensi, jumlah, tenggat, semua string) mengisi nilai awal setelah pratinjau. `pratinjau_html` menggantikan
    baris tombol bawaan dengan kartu pratinjau.
    """
    if not opsi:
        return '<h3>Buat tugas</h3><p class="%ssub">Belum ada murid atau kelompok aktif.</p>' % P
    nilai = isian or {}
    return (
        '<h3>Buat tugas</h3>'
        '<form method="post" action="%s" data-draf-akun="%s"><input type="hidden" name="token" value="%s">'
        '<div class="%sform-t">'
        '<label>Untuk<select name="untuk" required data-kelas-ke="%s">%s</select></label>'
        '<label>Kelas<input id="%s" value="%s" readonly aria-readonly="true"></label>'
        '<label>Topik<select data-urutan-level="%s" id="%s" name="topik" required>%s</select></label>'
        '<label>Kompetensi<select name="kompetensi" data-topik-ke="%s">%s</select></label>'
        '%s'
        '<div class="%sf">Jumlah soal<div class="%spil-grup" role="radiogroup" aria-label="Jumlah soal">%s</div></div>'
        '<label class="%spenuh">Tenggat (opsional)<input type="date" name="tenggat" min="%s"%s>'
        '<small>Pengingat tenggat ke anak dan orang tua masuk antrean WhatsApp admin.</small></label>'
        '</div>%s%s</form>'
        % (_e(aksi), _e(akun_draf), _e(token), P, ID_KELAS, _opsi_untuk(opsi, terpilih), ID_KELAS,
           _e(_kelas_awal(opsi, terpilih)), " ".join(templates.LEVEL), ID_TOPIK, _opsi_topik(topik, nilai.get("topik", "")),
           ID_TOPIK, _opsi_kompetensi(kompetensi, nilai.get("kompetensi", "")),
           _kesulitan(nilai.get("kesulitan", gtk.BAWAAN)),
           P, P, _jumlah(nilai.get("jumlah", str(JUMLAH_BAWAAN))), P,
           _e(tanggal_min), _nilai_tenggat(nilai.get("tenggat", "")),
           _status_draf(), _baris_aksi(pratinjau_html))
    )

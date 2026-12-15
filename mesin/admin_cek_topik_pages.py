"""Renderer HTML murni halaman admin "Topik Cek Kemampuan" (baca-saja, tanpa JavaScript, tanpa DB).

Isinya diturunkan dari susunan cek yang benar-benar dipakai (`cek_materi.BLUEPRINT`): satu tabel dengan satu baris per
kelas (mockup `L.topik`), lalu satu lipatan per kelas yang menyebut jenis soal tiap materi menurut tingkat berpikir. Tidak
ada materi, nama jenis soal, atau jumlah yang ditulis tangan di sini. Label topik hasil cek lama (15 soal) tidak tampil di
sini; tombol ubahnya ada di Detail CP (`admin_kurikulum_pages`).
"""
from __future__ import annotations

from typing import Iterable, Sequence, Tuple

import cek_materi
from admin_komponen import e
from cek_gratis_skor import JUMLAH_SOAL_BLUEPRINT
from peta_aspek import NAMA_TINGKAT
from template_labels import nama_tipe_soal

RUTE = "/admin/cek-topik"
RUTE_KURIKULUM = "/admin/kurikulum"
TINGKAT = tuple(sorted(NAMA_TINGKAT))
KOLOM_ANGKA = "Soal"
KEPALA_TABEL = ("Kelas", "Materi", KOLOM_ANGKA)
KEPALA_JENIS = ("Materi",) + tuple(NAMA_TINGKAT[t] for t in TINGKAT)
COPY_KEPALA = (
    "Topik soal cek gratis per kelas (%d soal). Tiap materi %d soal, dari mudah ke sulit. Diubah lewat rilis."
    % (JUMLAH_SOAL_BLUEPRINT, len(TINGKAT))
)
COPY_TAUTAN_KURIKULUM = "Kurikulum per kelas dan detail CP ada di halaman Kurikulum."

Baris = Tuple[str, ...]


def _tabel(label: str, kepala: Sequence[str], baris: Iterable[Baris], kelas: str = "") -> str:
    """Tabel kartu admin; `baris` = sel HTML jadi. `data-l` per sel membuatnya jadi kartu di HP."""
    def angka(kolom: str) -> str:
        return ' data-angka=""' if kolom == KOLOM_ANGKA else ""
    kepala_html = "".join('<th scope="col"%s>%s</th>' % (angka(k), e(k)) for k in kepala)
    badan = "".join(
        "<tr>%s</tr>" % "".join('<td data-l="%s"%s>%s</td>' % (e(k), angka(k), isi) for k, isi in zip(kepala, sel))
        for sel in baris)
    return ('<section class="admin-kartu admin-kartu-tabel%s"><div class="admin-tabel-wrap" tabindex="0" role="region" '
            'aria-label="%s"><table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            '</div></section>' % (kelas, e(label), kepala_html, badan))


def _baris_kelas(kelas: int) -> Baris:
    """Satu baris per kelas: Kelas | Materi (dipisah " · ") | jumlah soal."""
    materi = " · ".join(cek_materi.NAMA_MATERI[m] for m in cek_materi.urutan_materi(kelas))
    return e("Kelas %d" % kelas), e(materi), e(str(len(cek_materi.BLUEPRINT[kelas])))


def _jenis_soal(kelas: int) -> str:
    """Lipatan satu kelas: baris = materi, kolom = tingkat berpikir, isi = nama jenis soalnya."""
    susunan = {(materi, tingkat): template for tingkat, materi, template in cek_materi.BLUEPRINT[kelas]}
    baris = [
        ("<b>%s</b>" % e(cek_materi.NAMA_MATERI[m]),) + tuple(e(nama_tipe_soal(susunan[m, t])) for t in TINGKAT)
        for m in cek_materi.urutan_materi(kelas)
    ]
    return ('<details class="admin-lipat-kecil"><summary>Jenis soal · Kelas %d</summary>%s</details>'
            % (kelas, _tabel("Jenis soal kelas %d" % kelas, KEPALA_JENIS, baris)))


def _catatan() -> str:
    return ('<p class="admin-meta">%s <a class="admin-tautan admin-tautan-kecil" href="%s">Buka Kurikulum</a></p>'
            % (e(COPY_TAUTAN_KURIKULUM), RUTE_KURIKULUM))


def halaman() -> str:
    """Isi halaman: tabel per kelas, lipatan jenis soal tiap kelas, dan tautan ke Kurikulum."""
    daftar_kelas = cek_materi.kelas_blueprint()
    return (_tabel("Topik per kelas", KEPALA_TABEL, map(_baris_kelas, daftar_kelas), " admin-topik-tabel")
            + "".join(_jenis_soal(k) for k in daftar_kelas) + _catatan())

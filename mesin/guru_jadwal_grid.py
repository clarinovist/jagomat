"""Editor jadwal tetap guru v2: grid ketuk per jam (K1, 4 Des 2026).

Grid hanya alat bantu isi: skrip `guru_jadwal_grid_browser.SKRIP_GRID_JADWAL` menulis
nilai ke 28 select formulir yang sudah ada (`aturan.KUNCI_FORM`), tanpa input baru.
Form dropdown tetap tersedia lewat "Atur menit (30 menit)"; tanpa JS grid tetap
tersembunyi dan dropdown dipakai seperti biasa. Server tidak berubah.
"""

from __future__ import annotations

import html
from typing import Mapping, Sequence

import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_pages as kt

JAM_AWAL = 6
JAM_AKHIR = 21  # eksklusif: sel terakhir 20.00–21.00
HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
COPY_GRID_PETUNJUK = ("Ketuk jam saat Anda bisa mengajar; ketuk lagi untuk menghapus. Di komputer, klik lalu seret. "
                      "Tiap hari maksimal 2 rentang.")
COPY_ATUR_MENIT = "Atur menit (30 menit)"
COPY_ATUR_MENIT_PETUNJUK = "Pakai bagian ini bila jam mulai atau selesai tidak tepat di jam bulat, misalnya 15.30."


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def rentang_jam(pilihan: Sequence[tuple]) -> range:
    """Jam yang tampil: 06.00–21.00, diperluas bila jadwal yang ada keluar dari rentang itu."""
    awal, akhir = JAM_AWAL, JAM_AKHIR
    for _hari, mulai, selesai in pilihan:
        awal = min(awal, mulai // aturan.MENIT_PER_JAM)
        akhir = max(akhir, -(-selesai // aturan.MENIT_PER_JAM))
    return range(awal, akhir)


def _sel(hari: int, jam: int) -> str:
    label = "%s %s–%s" % (aturan.NAMA_HARI[hari - 1], aturan.label_menit(jam * 60), aturan.label_menit((jam + 1) * 60))
    return ('<td><button type="button" class="jt-sel" data-hari="%d" data-jam="%d" aria-pressed="false" '
            'aria-label="%s"></button></td>' % (hari, jam, _e(label)))


def grid(pilihan: Sequence[tuple]) -> str:
    hari_list = range(aturan.HARI_MIN, aturan.HARI_MAKS + 1)
    kepala = "".join('<th scope="col"><abbr title="%s">%s</abbr></th>' % (_e(aturan.NAMA_HARI[h - 1]), HARI_PENDEK[h - 1])
                     for h in hari_list)
    baris = "".join('<tr><th scope="row">%s</th>%s</tr>' % (aturan.label_menit(jam * 60), "".join(_sel(h, jam) for h in hari_list))
                    for jam in rentang_jam(pilihan))
    return ('<div class="jt-grid" data-grid hidden><p class="jt-meta-st">%s</p>'
            '<table class="jt-grid-tabel"><caption class="jt-sr">Grid jam tersedia per hari</caption>'
            '<thead><tr><td></td>%s</tr></thead><tbody>%s</tbody></table>'
            '<p class="jt-grid-ringkas" data-grid-ringkas aria-live="polite"></p>'
            '<p class="jt-grid-galat" data-grid-galat role="alert" hidden></p></div>'
            % (_e(COPY_GRID_PETUNJUK), kepala, baris))


def form_ubah(tampilan: Mapping) -> str:
    """Formulir perubahan v2: field, action, dan token sama dengan `kt._form_ubah`; ditambah grid ketuk."""
    if tampilan["token"] is None:
        return ""
    hari_html = "".join(kt._hari_form(hari, tampilan["pilihan"]) for hari in range(aturan.HARI_MIN, aturan.HARI_MAKS + 1))
    terbuka = " open" if tampilan.get("buka_form") else ""
    return (f'<details class="jt-ubah-st"{terbuka}><summary>{_e(kt.COPY_TOMBOL_UBAH)}</summary>'
            f'<form class="jt-form-st" method="post" action="{kt.RUTE}" data-grid-jadwal>'
            f'<input type="hidden" name="token" value="{_e(tampilan["token"])}">'
            f'{kt._select_mulai(tampilan["opsi_mulai"], tampilan.get("mulai_terpilih"))}'
            f'{grid(tampilan["pilihan"])}'
            f'<details class="jt-atur-menit" data-atur-menit><summary>{_e(COPY_ATUR_MENIT)}</summary>'
            f"{kt._p(COPY_ATUR_MENIT_PETUNJUK, 'jt-meta-st')}{kt._p(kt.COPY_FORM_PETUNJUK, 'jt-meta-st')}{hari_html}</details>"
            f'<button class="jt-tombol-st" type="submit">{_e(kt.COPY_TOMBOL)}</button></form></details>')

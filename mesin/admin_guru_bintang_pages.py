"""Renderer Bintang guru di daftar Guru admin (KP-32): kartu Guru terbaik, sel kolom Bintang, dan cara menghitung.

Murni (tanpa I/O), hanya dipakai halaman admin. Kolom penghargaan hanya untuk Guru terbaik peringkat 1: chip bila
sudah diberikan bulan ini, selain itu form dari lapisan HTTP (kosong untuk baca-saja). Semua nilai dinamis di-escape.
Bintang tidak pernah dirender di sisi murid, orang tua, atau Panel Guru.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, FrozenSet, Optional, Tuple

import admin_guru_bintang as GB
import admin_pola
import bintang_guru as B
from admin_komponen import e

BINTANG = "★"
STRIP = "—"
JUDUL_KARTU = "Guru terbaik"
COPY_KARTU = "Seperti bintang pengemudi ojek online: dihitung otomatis dari data mengajar, bukan dari penilaian admin."
COPY_KOSONG = ("Belum ada guru dengan data cukup bulan ini. Bintang baru tampil bila minimal %d dari 6 hal sudah punya "
               "data." % B.MIN_KOMPONEN)
COPY_BELUM_CUKUP = B.COPY_BELUM_CUKUP
COPY_BELUM_ADA = "belum ada"  # sel tanpa data (mockup); "Belum cukup data" tetap dipakai di kartu
LABEL_SUMBER = {"izin": "izin dan ganti jadwal", "pengganti": "tawaran pengganti", "lanjut": "paket anak"}
PESAN_PENGHARGAAN = "penghargaan"
COPY_SUDAH = "Penghargaan sudah diberikan"


@dataclass(frozen=True)
class KondisiPenghargaan:
    """Bahan kolom penghargaan: bulan berjalan, guru yang sudah diberi, dan token (csrf, tinjauan) untuk Guru terbaik."""

    bulan: str
    judul: str
    sudah: FrozenSet[str]
    token: Optional[Tuple[str, str]] = None


def angka(nilai: float) -> str:
    """4.6 -> '4,6' (desimal Indonesia)."""
    return ("%.1f" % nilai).replace(".", ",")


def _dari(hasil: B.Hasil) -> str:
    return "dihitung dari %d dari %d hal" % (len(hasil.tersedia), len(B.KOMPONEN))


def sel_tabel(ringkas: GB.RingkasBintang, id_akun: str) -> str:
    """Sel kolom Bintang seperti mockup: "★ 4.6" tanpa sub, "belum ada" bila data belum cukup, tanda hubung bila guru nonaktif."""
    hasil = ringkas.hasil.get(id_akun)
    if hasil is None:
        return '<span class="admin-redup">%s</span>' % STRIP
    if not hasil.tampil:
        return '<span class="admin-sel-sub">%s</span>' % e(COPY_BELUM_ADA)
    return '<b class="admin-bintang-angka">%s %s</b>' % (BINTANG, e("%.1f" % hasil.nilai))


def _kolom_penghargaan(urutan: int, id_akun: str, penghargaan: Optional[KondisiPenghargaan], form: str) -> str:
    """Kolom penghargaan hanya untuk Peringkat 1: chip bila sudah diberikan bulan ini, selain itu form (kosong = baca-saja)."""
    if penghargaan is None or urutan != 1:
        return ""
    if id_akun in penghargaan.sudah:
        return '<div class="admin-chip-baris">%s</div>' % admin_pola.chip(COPY_SUDAH, "baik")
    return form


COPY_BELUM_DATA = "belum ada data"


def _persen(nilai) -> str:
    return COPY_BELUM_DATA if nilai is None else "%d%%" % nilai


def _kali(nilai) -> str:
    return COPY_BELUM_DATA if nilai is None else "%d×" % nilai


def _pasangan(nilai) -> str:
    return COPY_BELUM_DATA if nilai is None else "%d dari %d" % nilai


def _rasio_persen(nilai) -> str:
    if nilai is None or nilai[1] <= 0:
        return COPY_BELUM_DATA
    return "%d%%" % round(100 * nilai[0] / nilai[1])


def _rincian_html(metrik) -> str:
    """Enam hal bintang seperti mockup; hal tanpa data tampil "belum ada data", bukan 0 (sesuai bintang_guru)."""
    m = metrik if metrik is not None else B.Metrik()
    butir = (
        "Hadir sesuai jadwal %s" % _persen(m.hadir),
        "Izin %s · ganti jadwal %s" % (_kali(m.izin), _kali(m.ubah)),
        "Keluhan tercatat %s" % _kali(m.keluhan),
        "Terima tawaran pengganti %s" % _pasangan(m.pengganti),
        "Laporan sesi tepat waktu %s" % _persen(m.lapor),
        "Murid lanjut paket %s" % _rasio_persen(m.lanjut),
    )
    return '<ul class="admin-meta admin-guru-rincian">%s</ul>' % "".join("<li>%s</li>" % e(t) for t in butir)


def _item(urutan: int, id_akun: str, ringkas: GB.RingkasBintang, alamat: Callable[[str], str],
          penghargaan: Optional[KondisiPenghargaan], form: str) -> str:
    hasil = ringkas.hasil[id_akun]
    chip = "".join(admin_pola.chip(teks, "baik") for teks in hasil.lencana)
    return (
        '<li class="admin-antrean-item"><div class="admin-antrean-isi"><span class="admin-meta">Peringkat %d</span>'
        '<b><a href="%s">%s</a></b><span>%s %s</span><span class="admin-meta">%s</span>'
        '%s<div class="admin-chip-baris">%s</div>%s</div></li>'
        % (urutan, e(alamat(id_akun)), e(ringkas.nama[id_akun]), BINTANG, e(angka(hasil.nilai)), e(_dari(hasil)),
           _rincian_html(ringkas.metrik.get(id_akun)), chip,
           _kolom_penghargaan(urutan, id_akun, penghargaan, form))
    )


def _catatan_gagal(ringkas: GB.RingkasBintang) -> str:
    if not ringkas.gagal:
        return ""
    return '<p class="admin-meta">Belum terbaca sekarang: %s.</p>' % e(
        ", ".join(LABEL_SUMBER.get(k, k) for k in ringkas.gagal))


def kartu(ringkas: GB.RingkasBintang, alamat: Callable[[str], str],
          penghargaan: Optional[KondisiPenghargaan] = None, form: str = "") -> str:
    """Kartu Guru terbaik (maksimal tiga, hanya yang bintangnya tampil) + penjelasan cara menghitung yang jujur.

    `penghargaan` (bila ada) menambah kolom penghargaan untuk Peringkat 1; `form` formulir yang sudah dibentuk HTTP.
    """
    if ringkas.terbaik:
        isi = '<ol class="admin-antrean admin-guru-terbaik">%s</ol>' % "".join(
            _item(n, i, ringkas, alamat, penghargaan, form) for n, i in enumerate(ringkas.terbaik, start=1))
    else:
        isi = '<p class="admin-meta">%s</p>' % e(COPY_KOSONG)
    cara = ('<details><summary class="admin-meta">Cara menghitung bintang</summary><p class="admin-meta">%s</p></details>'
            % e(B.teks_cara_hitung(ringkas.bobot, ringkas.belum)))
    return (
        '<section class="admin-kartu" id="guru-terbaik"><div class="admin-kartu-kepala"><h2>%s · %s (berjalan)</h2>'
        '<span class="admin-meta">%s</span></div>%s%s%s</section>'
        % (e(JUDUL_KARTU), e(ringkas.bulan), e(COPY_KARTU), isi, _catatan_gagal(ringkas), cara)
    )

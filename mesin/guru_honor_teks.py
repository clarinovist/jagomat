"""Teks "Cara honor dihitung" dan pilihan bulan di Riwayat & Honor Panel Guru (mockup panel-guru.html).

Keputusan Pemilik 7 Des 2026: aturan honor mockup disetujui (Private 50%, Mini Class 25% per anak hadir, dibagi
8 sesi; tidak hadir tanpa kabar tidak dibayar; izin Private dijadwal ulang lalu dibayar saat terlaksana; anak Mini
yang izin tidak dihitung; dibayar tanggal 5) dan harus bisa diubah admin. Persentase dan tanggal bayar dibaca dari
aturan honor aktif (`guru_honor_dasar.aturan_aktif`, diubah admin di `/admin/honor`), bukan teks tetap. Murni: tanpa DB.
"""
from __future__ import annotations

import html
from typing import Mapping, Optional, Tuple

import guru_honor_dasar as hd

NAMA_BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September",
              "Oktober", "November", "Desember")
SESI_PER_PAKET = 8
SUBJUDUL = "Setiap sesi yang selesai dan laporannya terkirim langsung masuk ke honor bulan ini."
BUTIR_TANDA_X = ("Tidak hadir tanpa kabar",)
CATATAN_ADMIN = "Persentase dan tanggal bayar diatur admin di Aturan honor guru; halaman ini memakai aturan yang berlaku."


KALIMAT_IZIN_TIDAK_DIHITUNG = (
    "sesi Private dijadwal ulang dan dibayar saat sesinya terlaksana; anak Mini Class yang izin tidak dihitung."
)
KALIMAT_IZIN_DIHITUNG = (
    "sesi Private dijadwal ulang dan dibayar saat sesinya terlaksana; anak Mini Class yang izin tetap dihitung."
)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def aturan_atau_bawaan(aturan: Optional[Mapping]) -> dict:
    """Aturan yang dipakai teks; nilai hilang/rusak jatuh ke bawaan yang sama dengan perhitungan honor."""
    bawaan = {"persen_private": hd.PERSEN_PRIVATE_BAWAAN, "persen_mini": hd.PERSEN_MINI_BAWAAN,
              "tanggal_bayar": hd.TANGGAL_BAYAR_BAWAAN}
    hasil = dict(bawaan)
    for kunci in bawaan:
        try:
            hasil[kunci] = int((aturan or {})[kunci])
        except (KeyError, TypeError, ValueError):
            pass
    return hasil


def butir_aturan(aturan: Optional[Mapping], mini_izin_dihitung: bool = False) -> Tuple[Tuple[str, str], ...]:
    """(judul tebal, kalimat) per butir; urutan mengikuti mockup."""
    a = aturan_atau_bawaan(aturan)
    return (
        ("Private", "%d%% dari yang ditransfer orang tua, dibagi %d sesi." % (a["persen_private"], SESI_PER_PAKET)),
        ("Mini Class", "%d%% dari yang ditransfer per anak, dibagi %d sesi, untuk tiap anak yang hadir."
         % (a["persen_mini"], SESI_PER_PAKET)),
        ("Potongan Peta Kemampuan", "tidak mengurangi honor: dasar hitungnya harga paket sebelum potongan itu."),
        ("Tidak hadir tanpa kabar", "tidak dibayar. Di Mini Class, hanya anak itu yang tidak dihitung."),
        ("Izin dengan kabar", KALIMAT_IZIN_DIHITUNG if mini_izin_dihitung else KALIMAT_IZIN_TIDAK_DIHITUNG),
        ("Sesi pengganti", "dibayar ke guru yang mengajar, bukan ke guru utama."),
        ("Laporan sesi harus terkirim", "supaya sesi dihitung."),
        ("Pembayaran", "tanggal %d bulan berikutnya." % a["tanggal_bayar"]),
    )


def daftar_aturan_html(aturan: Optional[Mapping], prefiks: str, mini_izin_dihitung: bool = False) -> str:
    butir = "".join('<li%s><span><b>%s</b> %s</span></li>' % (' class="x"' if j in BUTIR_TANDA_X else "", _e(j), _e(k))
                    for j, k in butir_aturan(aturan, mini_izin_dihitung))
    return '<ul class="%saturan-h">%s</ul><p class="%ssub">%s</p>' % (prefiks, butir, prefiks, _e(CATATAN_ADMIN))


def bulan_sebelumnya(periode: str) -> str:
    tahun, bulan = (int(x) for x in periode.split("-"))
    return "%04d-%02d" % ((tahun - 1, 12) if bulan == 1 else (tahun, bulan - 1))


def nama_bulan(periode: str) -> str:
    return NAMA_BULAN[int(periode.split("-")[1]) - 1]


def chip_bulan(periode: str, periode_kini: str, rute: str, prefiks: str) -> str:
    """Dua chip "<bulan ini>" dan "<bulan lalu>" (mockup: Desember / November); yang terbuka aria-pressed=true."""
    lalu = bulan_sebelumnya(periode_kini)
    chip = []
    for p, href in ((periode_kini, rute), (lalu, "%s?periode=%s" % (rute, lalu))):
        chip.append('<a class="%sfchip" href="%s" aria-pressed="%s">%s</a>'
                    % (prefiks, _e(href), "true" if p == periode else "false", _e(nama_bulan(p))))
    return '<div class="%salat">%s</div>' % (prefiks, "".join(chip))

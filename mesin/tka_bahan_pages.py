"""Halaman "Bahan TKA kelas 6": tiga tryout, empat ringkasan, dan panduan orang tua. Murni render.

Dari sesi orang tua, tryout selalu dibuka lewat serah terima ke mode anak (form `/orang-tua/anak/<id>/mulai`), supaya
anak tidak memegang HP dengan halaman Ayah/Bunda yang masih terbuka.
"""
from __future__ import annotations

import html
from types import MappingProxyType
from typing import Sequence

import akun_ortu_pages
import auth
import tka_bahan
import tka_soal

RUTE = "/tka/bahan"
JUDUL = "Bahan TKA kelas 6"
BELUM_ADA = "Belum ada berkas (pratinjau)"
COPY_SERAH = "HP ini akan pindah ke halaman anak. Untuk kembali ke halaman Ayah/Bunda, pakai PIN."
COPY_PANGGIL = "Selesai, panggil Ayah/Bunda"
COPY_TANPA_ANAK = "Belum ada anak di akun ini, jadi tryout belum bisa dibuka."
_KODE_TRYOUT = "tka-%d"
_ALAMAT_TRYOUT = "/tka/tryout/%d"
# Kode `ke` pada form mulai -> halaman tryout. Daftar tetap: alamat tidak pernah diambil dari permintaan.
TUJUAN_TRYOUT = MappingProxyType({_KODE_TRYOUT % n: _ALAMAT_TRYOUT % n for n in tka_soal.NOMOR_TRYOUT})


def _e(teks: str) -> str:
    return html.escape(teks, quote=True)


def _tautan(tujuan: str, teks: str) -> str:
    return '<a class="ortu-tombol-st ortu-tombol-garis-st" href="%s">%s</a>' % (_e(tujuan), _e(teks))


def _kartu(judul: str, isi: str) -> str:
    return '<section class="ortu-kartu-st"><h2>%s</h2>%s</section>' % (_e(judul), isi) if isi else ""


def _berkas(kode: str, judul: str, tersedia: frozenset, pratinjau: bool) -> str:
    """Tautan PDF; yang berkasnya belum ada hanya terlihat saat pratinjau."""
    if kode in tersedia:
        return _tautan("/tka/berkas/%s.pdf" % kode, judul)
    return "<p>%s: %s</p>" % (_e(judul), BELUM_ADA) if pratinjau else ""


def _form_tryout(siswa_id: int, nomor: int) -> str:
    return (
        '<form method="post" action="%s"><input type="hidden" name="ke" value="%s">'
        '<button type="submit" class="ortu-tombol-st ortu-tombol-garis-st">Tryout %d</button></form>'
        % (_e(akun_ortu_pages.RUTE_MULAI % siswa_id), _KODE_TRYOUT % nomor, nomor))


def _kartu_tryout(peran: str, anak: Sequence) -> str:
    """Orang tua: satu kartu per anak lewat serah terima. Peran lain: tautan biasa."""
    pengantar = "<p>Setiap tryout %d soal, waktunya %d menit.</p>" % (tka_soal.JUMLAH_SOAL, tka_soal.MENIT)
    if peran != auth.PERAN_ORANG_TUA:
        return _kartu("Tryout", pengantar + "".join(
            _tautan(_ALAMAT_TRYOUT % n, "Tryout %d" % n) for n in tka_soal.NOMOR_TRYOUT))
    if not anak:
        return _kartu("Tryout", pengantar + "<p>%s</p>" % COPY_TANPA_ANAK)
    return "".join(
        _kartu("Tryout untuk " + a.nama, pengantar + "<p>%s</p>" % COPY_SERAH
               + "".join(_form_tryout(a.siswa_id, n) for n in tka_soal.NOMOR_TRYOUT))
        for a in anak)


def halaman(peran: str, tersedia: frozenset, pratinjau: bool, *, anak: Sequence = (), mode_anak: bool = False) -> bytes:
    """`tersedia` = kode `tka_bahan.BERKAS` yang berkasnya ada; `anak` (`siswa_id`, `nama`) hanya untuk orang tua.

    `mode_anak` = HP sedang dipegang anak: tanpa panduan orang tua, dengan tombol memanggil Ayah/Bunda.
    """
    ringkasan = "".join(_berkas(kode, judul, tersedia, pratinjau) for kode, judul in tka_bahan.RINGKASAN)
    kembali = akun_ortu_pages.RUTE_BERANDA if peran == auth.PERAN_ORANG_TUA else "/"
    isi = (
        "<h1>%s</h1>" % _e(JUDUL)
        + _kartu_tryout(peran, anak)
        + _kartu("Ringkasan materi", ringkasan)
        + ("" if mode_anak else _kartu(
            "Untuk Ayah/Bunda", _berkas(*tka_bahan.PANDUAN, tersedia=tersedia, pratinjau=pratinjau)))
        + (_tautan(akun_ortu_pages.RUTE_KUNCI, COPY_PANGGIL) if mode_anak else "")
        + '<a class="aot-polos" href="%s">Kembali</a>' % kembali
    )
    return akun_ortu_pages._dokumen(JUDUL, isi)

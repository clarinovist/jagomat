"""Halaman "Bahan TKA kelas 6": tiga tryout, empat ringkasan, dan panduan orang tua. Murni render, tanpa data keluarga."""
from __future__ import annotations

import html

import akun_ortu_pages
import auth
import tka_bahan
import tka_soal

RUTE = "/tka/bahan"
JUDUL = "Bahan TKA kelas 6"
BELUM_ADA = "Belum ada berkas (pratinjau)"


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


def halaman(peran: str, tersedia: frozenset, pratinjau: bool) -> bytes:
    """`tersedia` = kode `tka_bahan.BERKAS` yang berkasnya ada."""
    tryout = "".join(_tautan("/tka/tryout/%d" % n, "Tryout %d" % n) for n in tka_soal.NOMOR_TRYOUT)
    ringkasan = "".join(_berkas(kode, judul, tersedia, pratinjau) for kode, judul in tka_bahan.RINGKASAN)
    kembali = akun_ortu_pages.RUTE_BERANDA if peran == auth.PERAN_ORANG_TUA else "/"
    isi = (
        "<h1>%s</h1>" % _e(JUDUL)
        + _kartu("Tryout", "<p>Setiap tryout %d soal, waktunya %d menit.</p>"
                 % (tka_soal.JUMLAH_SOAL, tka_soal.MENIT) + tryout)
        + _kartu("Ringkasan materi", ringkasan)
        + _kartu("Untuk Ayah/Bunda", _berkas(*tka_bahan.PANDUAN, tersedia=tersedia, pratinjau=pratinjau))
        + '<a class="aot-polos" href="%s">Kembali</a>' % kembali
    )
    return akun_ortu_pages._dokumen(JUDUL, isi)

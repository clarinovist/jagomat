"""Isi halaman daftar akun orang tua (`/daftar` saat sakelar akun orang tua hidup).

Renderer terpisah: `landing.halaman_daftar` memilihnya hanya saat `mode_ortu` benar, sehingga form lain tidak berubah
byte-per-byte. Komponen dan kelas CSS dipakai ulang dari `daftar_anak_pages` dan `daftar_cek_pages`. Urutan: akun
Ayah/Bunda (nomor WhatsApp, sandi), data anak (nama lengkap, kelas), persetujuan.

Semua nilai isian di-escape; sandi tidak pernah dikembalikan ke halaman. Nomor WhatsApp hanya muncul di atribut
`value` input.
"""
from __future__ import annotations

import daftar_anak_pages as bentuk
import daftar_cek_pages as cek
import kontak_akun

COPY_APPBAR = "Daftar"
COPY_ALIS = "Halo, Ayah/Bunda!"
COPY_JUDUL = "Buat akun, lalu anak cek gratis"
COPY_SEKSI_AKUN = "Akun Ayah/Bunda"
COPY_SEKSI_ANAK = "Data anak"
COPY_WA = "Nomor WhatsApp"
COPY_PETUNJUK_WA = "Untuk masuk dan menerima kabar hasil. Tidak tampil ke anak."
COPY_SANDI = "Buat sandi"
COPY_PETUNJUK_SANDI = "Minimal 8 karakter."
COPY_SETUJU = (
    "Saya orang tua/wali anak ini, menyetujui "
    '<a href="/syarat-penggunaan">Syarat Penggunaan</a>, dan memahami '
    '<a href="/kebijakan-privasi">Kebijakan Privasi</a>.'
)
COPY_TOMBOL = "Daftar dan lanjut"
COPY_KAKI = "Kakak dan adik ditambahkan nanti dari beranda."
COPY_TERDAFTAR_JUDUL = "Belum bisa didaftarkan"
COPY_TERDAFTAR_ISI = "Kalau sudah punya akun, masuk dengan nomor ini. Kalau lupa sandi, hubungi tim."

_KOTAK_TERDAFTAR = (
    '<div class="masuk-galat-st" id="pesan-daftar" role="alert" aria-atomic="true">'
    f"<b>{COPY_TERDAFTAR_JUDUL}</b><p>{COPY_TERDAFTAR_ISI}</p>"
    '<p><a href="/masuk">Masuk</a> · <a href="/lupa-sandi">Lupa sandi?</a></p></div>'
)
_PERSETUJUAN = (
    '<div class="daftar-persetujuan-st"><label class="koreksi-centang-st" for="setuju">'
    '<input type="checkbox" id="setuju" name="setuju" value="1" required>'
    f"<span>{COPY_SETUJU}</span></label></div>"
)


def _bagian_akun(wa: str) -> str:
    return (
        bentuk._field("wa-daftar", COPY_WA, "wa", tipe="tel", nilai=wa, petunjuk=COPY_PETUNJUK_WA,
                      ekstra=' autocomplete="tel" inputmode="tel" maxlength="%d"' % kontak_akun.PANJANG_MASUKAN_MAKS)
        + bentuk._field("sandi", COPY_SANDI, "sandi", tipe="password", petunjuk=COPY_PETUNJUK_SANDI,
                        ekstra=' autocomplete="new-password" minlength="8"')
    )


def _bagian_anak(nama_lengkap: str, kelas_sekolah) -> str:
    pil = "".join(cek._pil_kelas(k, kelas_sekolah) for k in cek.KELAS_PILIHAN)
    return (
        bentuk._field("nama-lengkap-anak", bentuk.COPY_NAMA_LENGKAP, "nama_lengkap", nilai=nama_lengkap,
                      ekstra=' maxlength="80" autocomplete="off"')
        + '<fieldset class="funnel-kelas-st">'
        f"<legend>{bentuk.COPY_KELAS}</legend>"
        f'<div class="funnel-kelas-grid-st">{pil}</div></fieldset>'
    )


def _seksi(nomor: int, judul: str, id_judul: str, isi: str) -> str:
    return (
        f'<section class="funnel-seksi-st" aria-labelledby="{id_judul}">'
        f"{cek._judul_seksi(nomor, judul, id_judul)}{isi}</section>"
    )


def isi_daftar_ortu(
    *, kotak: str = "", deskripsi: str = "", token: str = "", nama_lengkap: str = "", kelas_sekolah=None,
    wa: str = "", jalur_cek: bool = False, nomor_terdaftar: bool = False,
) -> str:
    """Isi `<main>` form daftar akun orang tua; pemanggil membungkus dengan kerangka publik.

    `nomor_terdaftar` mengganti kotak pesan dengan penolakan beserta tautan masuk dan lupa sandi.
    """
    penanda = '<input type="hidden" name="jalur" value="cek">' if jalur_cek else ""
    if nomor_terdaftar:
        kotak, deskripsi = _KOTAK_TERDAFTAR, ' aria-describedby="pesan-daftar"'
    return (
        '<main class="funnel-alur-st funnel-daftar-st" aria-labelledby="judul-daftar">'
        f"{cek._appbar(COPY_APPBAR, tautan_masuk=True)}"
        f'<p class="masuk-alis-st">{COPY_ALIS}</p>'
        f'<h1 class="funnel-alur-judul-st" id="judul-daftar">{COPY_JUDUL}</h1>'
        f"{kotak}"
        f'<form class="masuk-form-st funnel-form-st" method="post" action="/daftar"{deskripsi}>'
        f"{token}{penanda}"
        f'{_seksi(1, COPY_SEKSI_AKUN, "judul-seksi-akun", _bagian_akun(wa))}'
        f'{_seksi(2, COPY_SEKSI_ANAK, "judul-seksi-anak", _bagian_anak(nama_lengkap, kelas_sekolah))}'
        f"{_PERSETUJUAN}"
        '<button class="masuk-tombol-st funnel-cta-st" type="submit">'
        f'{COPY_TOMBOL} <span aria-hidden="true">&rarr;</span></button></form>'
        f'<p class="funnel-kaki-st">{COPY_KAKI}</p></main>'
    )

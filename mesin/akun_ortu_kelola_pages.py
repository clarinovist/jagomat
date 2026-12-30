"""Halaman kelola akun orang tua: tambah anak, login anak sendiri, dan ganti sandi. Murni render, tanpa DB.

Kerangka dan komponen dari `akun_ortu_pages`. Semua isian di-escape; sandi tidak pernah dikembalikan ke halaman.
"""
from __future__ import annotations

from typing import Optional

import daftar_anak_pages as daftar_anak
import daftar_cek_pages as cek
import daftar_ortu_pages as daftar_ortu
from akun_ortu_pages import (
    RUTE_BERANDA, RUTE_LOGIN, RUTE_SANDI, RUTE_TAMBAH, _ATRIBUT_SANDI, _dokumen, _e, _galat, _medan, _sapa, _tombol,
)
from funnel_style_alur import GAYA_ALUR
from orang_tua_pintu import href_wa_admin

JUDUL_TAMBAH = "Tambah anak"
JUDUL_LOGIN = "Login anak di HP sendiri"
JUDUL_SANDI = "Ganti sandi akun"
PETUNJUK_NAMA_LOGIN = "3–40 karakter, diawali huruf, tanpa spasi. Boleh angka, titik, garis bawah, tanda hubung."
_ATRIBUT_SANDI_BARU = 'autocomplete="new-password" minlength="8"'
_KEMBALI = f'<a class="aot-polos" href="{RUTE_BERANDA}">Kembali ke beranda</a>'


def _form(rute: str, isi: str) -> str:
    return f'<form method="post" action="{rute}" class="ortu-kartu-st">{isi}</form>'


def _teks(nama: str, label: str, nilai: str, atribut: str, petunjuk: str = "") -> str:
    bantu = f'<p class="aot-petunjuk">{_e(petunjuk)}</p>' if petunjuk else ""
    return (f'<div class="masuk-field-st"><label for="aot-{nama}">{_e(label)}</label>'
            f'<input type="text" id="aot-{nama}" name="{nama}" value="{_e(nilai)}" {atribut} required>{bantu}</div>')


def _pil_kelas(terpilih: Optional[int]) -> str:
    pil = "".join(cek._pil_kelas(k, terpilih) for k in cek.KELAS_PILIHAN)
    return (f'<fieldset class="funnel-kelas-st"><legend>{_e(daftar_anak.COPY_KELAS)}</legend>'
            f'<div class="funnel-kelas-grid-st">{pil}</div></fieldset>')


def _persetujuan(dicentang: bool) -> str:
    centang = " checked" if dicentang else ""
    return ('<label class="ortu-konfirmasi-st">'
            f'<input type="checkbox" name="setuju" value="1" required{centang}>'
            f"<span>{daftar_ortu.COPY_SETUJU}</span></label>")


def halaman_tambah_anak(token: str, *, nama: str = "", kelas: Optional[int] = None, setuju: bool = False,
                        galat: str = "") -> bytes:
    isian = (
        f'<input type="hidden" name="token_form" value="{_e(token)}">'
        + _teks("nama_lengkap", daftar_anak.COPY_NAMA_LENGKAP, nama, 'maxlength="80" autocomplete="off"')
        + _pil_kelas(kelas) + _persetujuan(setuju) + _tombol(JUDUL_TAMBAH)
    )
    isi = (_sapa("membaca", JUDUL_TAMBAH, "Ayah/Bunda, isi data anak yang mau ditambahkan.")
           + _galat(galat) + _form(RUTE_TAMBAH, isian) + _KEMBALI)
    return _dokumen(JUDUL_TAMBAH, isi, gaya=GAYA_ALUR)


def halaman_bantuan(judul: str, teks: str, url_dukungan: str = "") -> bytes:
    """Penolakan jujur tanpa form, dengan jalan menghubungi tim bila alamatnya ada."""
    tautan = (f'<a class="aot-polos" href="{_e(href_wa_admin(url_dukungan, judul))}" rel="noopener noreferrer">Hubungi lewat WhatsApp</a>'
              if url_dukungan else "")
    kartu = f'<section class="ortu-kartu-st"><p>{_e(teks)}</p>{tautan}</section>'
    return _dokumen(judul, _sapa("gembok", judul) + kartu + _KEMBALI)


def halaman_login_anak(siswa_id: int, nama_anak: str, sekarang: Optional[str], *, isian_nama: Optional[str] = None,
                       galat: str = "") -> bytes:
    """`sekarang` = nama login yang sudah dibuat orang tua, atau None. `isian_nama` = ketikan yang ditolak."""
    nilai = (sekarang or "") if isian_nama is None else isian_nama
    kini = f'<p class="aot-petunjuk">Nama login sekarang: <b>{_e(sekarang)}</b></p>' if sekarang else ""
    isian = (
        kini
        + _teks("nama_login", "Nama login anak", nilai,
                'maxlength="40" autocomplete="off" autocapitalize="none" spellcheck="false"', PETUNJUK_NAMA_LOGIN)
        + _medan("sandi_anak", "Sandi anak (minimal 8 karakter)", _ATRIBUT_SANDI_BARU)
        + _medan("sandi", "Sandi akun Ayah/Bunda", _ATRIBUT_SANDI)
        + _tombol("Simpan login anak")
    )
    sub = f"Buat nama login dan sandi supaya {nama_anak} bisa masuk di HP sendiri."
    isi = _sapa("gembok", JUDUL_LOGIN, sub) + _galat(galat) + _form(RUTE_LOGIN % siswa_id, isian) + _KEMBALI
    return _dokumen(JUDUL_LOGIN, isi)


def halaman_login_tersimpan(nama_anak: str, nama_login: str) -> bytes:
    isi = (
        _sapa("merayakan", "Login anak tersimpan", f"{nama_anak} sekarang bisa masuk di HP sendiri.")
        + '<section class="ortu-kartu-st">'
        f'<p>Nama login: <b>{_e(nama_login)}</b></p>'
        '<p class="aot-petunjuk">Di halaman Masuk, pakai nama login ini dan sandi anak yang baru Ayah/Bunda buat. '
        "Kalau tadi sedang masuk, anak perlu masuk lagi.</p></section>" + _KEMBALI
    )
    return _dokumen("Login anak tersimpan", isi)


def halaman_ganti_sandi(galat: str = "") -> bytes:
    isian = (
        _medan("sandi_lama", "Sandi lama", _ATRIBUT_SANDI)
        + _medan("sandi_baru", "Sandi baru (minimal 8 karakter)", _ATRIBUT_SANDI_BARU)
        + _medan("sandi_ulang", "Ulangi sandi baru", _ATRIBUT_SANDI_BARU)
        + _tombol("Simpan sandi baru")
    )
    sub = "Sesudah diganti, akun Ayah/Bunda di perangkat lain akan keluar."
    isi = _sapa("gembok", JUDUL_SANDI, sub) + _galat(galat) + _form(RUTE_SANDI, isian) + _KEMBALI
    return _dokumen(JUDUL_SANDI, isi)

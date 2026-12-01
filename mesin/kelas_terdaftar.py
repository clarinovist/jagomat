"""Layar "Terdaftar" (`/murid/paket/terdaftar?kode=`): konfirmasi setelah order lunas DAN berpenempatan.

Render murni dari bacaan yang sudah diverifikasi pemanggil (paket, nama anak, guru login bila ada, sesi pertama bila ada).
Layar ini tidak mengklaim apa pun yang tidak dibawa parameter: tanpa guru tertulis "Guru dipilihkan sesuai jadwal",
tanpa sesi tidak ada baris sesi. Materi dan lokasi sengaja tidak ditampilkan (belum ada sumber yang sah di layar ini).
"""
from __future__ import annotations

import html
from typing import Optional

import kelas_langkah as langkah
import kelas_pages as halaman
import paket_belajar_katalog as k
from pesanan_transfer_pages import waktu_wib

RUTE_ORANG_TUA = "/murid/orang-tua"  # sama dengan `orang_tua_pages.RUTE`; literal agar render tidak menarik modul orang tua
COPY_SUDAH = "%s sudah terdaftar"
COPY_SUDAH_CADANGAN = "Anak Anda sudah terdaftar"
COPY_LUNAS = "Pembayaran lunas dan jadwal %s sudah dikunci."
COPY_GURU = "Guru: %s"
COPY_GURU_CADANGAN = "Guru dipilihkan sesuai jadwal."
COPY_SESI = "Sesi pertama %s"
COPY_TOMBOL_ORTU = "Buka halaman orang tua"
COPY_KALENDER = "Simpan ke kalender"


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _kartu(isi: str) -> str:
    return f'<section class="lg-kartu">{isi}</section>'


def _baris_guru(guru: Optional[str]) -> str:
    return _p(COPY_GURU % guru) if guru else _p(COPY_GURU_CADANGAN)


def _baris_sesi(sesi_pertama: Optional[dict]) -> str:
    return _p(COPY_SESI % waktu_wib(sesi_pertama["mulai"]), "lg-ket") if sesi_pertama else ""


def halaman_terdaftar(nama_anak: str, paket: k.PaketBelajar, *, guru: Optional[str],
                      sesi_pertama: Optional[dict]) -> bytes:
    """Halaman terdaftar: penanda langkah 4, judul anak, kalimat lunas dan jadwal, guru, sesi pertama, dan dua tautan."""
    judul = COPY_SUDAH % nama_anak if nama_anak else COPY_SUDAH_CADANGAN
    kartu = _kartu(f"<h2>{_e(judul)}</h2>{_p(COPY_LUNAS % paket.nama)}{_baris_guru(guru)}"
                   f"{_baris_sesi(sesi_pertama)}")
    tautan = (f'<p><a class="ceria-tombol by-tombol" href="{RUTE_ORANG_TUA}">{_e(COPY_TOMBOL_ORTU)}</a></p>'
              f'<p><a href="{halaman.RUTE_KALENDER}">{_e(COPY_KALENDER)}</a></p>')
    return halaman.bungkus_alur(langkah.penanda_langkah(langkah.TERDAFTAR) + kartu + tautan)

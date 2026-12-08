"""Layar "Terdaftar" (`/murid/paket/terdaftar?kode=`): konfirmasi setelah order lunas DAN berpenempatan.

Render murni dari bacaan yang sudah diverifikasi pemanggil: paket, nama anak, guru login bila ada, sesi pertama dan semua
sesi (hari dan jam untuk kalimat "sudah dikunci"), serta materi awal dari Peta Kemampuan hanya untuk paket Private.
Layar ini tidak mengklaim apa pun yang tidak dibawa parameter: tanpa guru tertulis "Guru dipilihkan sesuai jadwal",
tanpa sesi tidak ada blok sesi pertama. Tidak ada klaim soal Peta yang sudah dibaca guru.
"""
from __future__ import annotations

import html
from typing import Optional, Sequence

import jadwal_dasar as jd
import jadwal_pilih
import kelas_bilah
import kelas_langkah as langkah
import kelas_pages as halaman
import paket_belajar_katalog as k
from format_tanggal import BULAN_PENDEK
from jadwal_private_pola_aturan import NAMA_HARI

RUTE_ORANG_TUA = "/murid/orang-tua"  # sama dengan `orang_tua_pages.RUTE`; literal agar render tidak menarik modul orang tua
BILAH_JUDUL = "Selesai"
COPY_SUDAH = "%s sudah terdaftar"
COPY_SUDAH_CADANGAN = "Anak Anda sudah terdaftar"
COPY_LUNAS = "Pembayaran lunas dan jadwal %s sudah dikunci."
COPY_GURU_CADANGAN = "Guru dipilihkan sesuai jadwal."
COPY_GURU_KAMU = {k.KODE_PRIVATE: "Guru private kamu.", k.KODE_MINI: "Guru Mini Class kamu."}
COPY_GURU_KAMU_CADANGAN = "Guru kelas kamu."
COPY_SESI = "Sesi pertama"
COPY_MATERI = "Materi: %s"
COPY_TOMBOL_ORTU = "Buka halaman orang tua"
COPY_KALENDER = "Simpan ke kalender"
IKON_CENTANG = '<svg viewBox="0 0 24 24" focusable="false"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'  # warna dari CSS


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _kartu(isi: str) -> str:
    return f'<section class="lg-kartu">{isi}</section>'


def _tanggal_jam(baku: str) -> str:
    """'Selasa, 1 Des · 16.00' (WIB) dari waktu sesi UTC baku."""
    tanggal = jd.tanggal_wib(baku)
    jam = jd.tanggal_jam_wib(baku)[1].replace(":", ".")
    return f"{NAMA_HARI[tanggal.weekday()]}, {tanggal.day} {BULAN_PENDEK[tanggal.month - 1]} · {jam}"


def _sukses(nama_anak: str, kalimat_lunas: str) -> str:
    """Lingkaran centang, judul 'sudah terdaftar', dan kalimat lunas; rata tengah."""
    judul = COPY_SUDAH % nama_anak if nama_anak else COPY_SUDAH_CADANGAN
    ikon = f'<span class="lg-sukses-ikon" aria-hidden="true">{IKON_CENTANG}</span>'
    return f'<div class="lg-sukses">{ikon}<h2>{_e(judul)}</h2>{_p(kalimat_lunas, "lg-kecil")}</div>'


def _kartu_guru(guru: Optional[str], paket: k.PaketBelajar) -> str:
    """Avatar berinisial dan nama guru login; tanpa guru = kalimat cadangan tanpa avatar."""
    nama = (guru or "").strip()
    if not nama:
        return _p(COPY_GURU_CADANGAN)
    inisial = _e(nama[:1].upper())
    kalimat = COPY_GURU_KAMU.get(paket.kode, COPY_GURU_KAMU_CADANGAN)
    return (f'<div class="lg-guru"><span class="lg-avatar" aria-hidden="true">{inisial}</span>'
            f"<div><b>{_e(nama)}</b><small>{_e(kalimat)}</small></div></div>")


def _sesi(sesi_pertama: Optional[dict], paket: k.PaketBelajar, materi_awal: Optional[str]) -> str:
    """Blok gelap 'Sesi pertama' (hari, tanggal, jam WIB) dan materi awal hanya untuk Private; tanpa sesi = kosong."""
    if not sesi_pertama:
        return ""
    materi = _p(COPY_MATERI % materi_awal) if materi_awal and paket.kode == k.KODE_PRIVATE else ""
    return (f'<div class="lg-sesi">{_p(COPY_SESI, "lg-sesi-label")}'
            f"<p><b>{_e(_tanggal_jam(sesi_pertama['mulai']))}</b></p>{materi}</div>")


def _aksi() -> str:
    """Tombol utama ke halaman orang tua dan tautan kalender (.ics) sebagai tombol garis."""
    return (f'<div class="lg-aksi"><a class="ceria-tombol by-tombol" href="{RUTE_ORANG_TUA}">{_e(COPY_TOMBOL_ORTU)}</a>'
            f'<a class="lg-tombol-garis" href="{halaman.RUTE_KALENDER}">{_e(COPY_KALENDER)}</a></div>')


def halaman_terdaftar(nama_anak: str, paket: k.PaketBelajar, *, guru: Optional[str],
                      sesi_pertama: Optional[dict], sesi_semua: Sequence[dict] = (),
                      materi_awal: Optional[str] = None) -> bytes:
    """Halaman terdaftar: penanda langkah 4 dan satu kartu (sukses, guru, sesi pertama, aksi); bilah 'Selesai' + produk.

    Kalimat lunas memakai hari dan jam dua sesi pertama yang tidak dibatalkan (`sesi_semua`); tanpa itu, nama paket.
    """
    mulai = [sesi["mulai"] for sesi in sesi_semua if not sesi["dibatalkan"]]
    hari_jam = jadwal_pilih.teks_hari_jam(mulai)
    kartu = _kartu(_sukses(nama_anak, COPY_LUNAS % (hari_jam or paket.nama)) + _kartu_guru(guru, paket)
                   + _sesi(sesi_pertama, paket, materi_awal) + _aksi())
    bilah = (BILAH_JUDUL, kelas_bilah.label_produk(paket.kode, nama_anak))
    return halaman.bungkus_alur(langkah.penanda_langkah(langkah.TERDAFTAR) + kartu, topbar=bilah)

"""Subjek dan isi email orang tua (teks polos). Murni: tanpa DB.

Isi tidak memuat nama anak, skor, diagnosis, nominal, atau tautan bertoken masuk; yang bertoken hanya konfirmasi dan
berhenti. Dari data momen hanya `tanggal` dan `ke` yang pernah dipakai.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Mapping

import brand
import surel_ortu_dasar as d
from guru_honor_teks import NAMA_BULAN

URL_ORANG_TUA = brand.URL_SITUS + "/orang-tua"
RUTE_KONFIRMASI = "/surel/konfirmasi/"
RUTE_BERHENTI = "/surel/berhenti/"
PEMBUKA = "Halo Ayah/Bunda,"
NAMA_PRODUK = {d.PRODUK_KELAS: "paket les", d.PRODUK_HARIAN: "Latihan Harian", d.PRODUK_LOMBA: "paket lomba",
               d.PRODUK_PETA: "Peta Kemampuan"}
SUBJEK_KONFIRMASI = "Konfirmasi email Jagomat"
ISI_KONFIRMASI = ("Alamat ini didaftarkan untuk menerima kabar dari Jagomat: tagihan, masa paket, dan jadwal les. "
                  "Tekan tautan ini untuk mengonfirmasi, berlaku 3 hari: {url}")
CATATAN_KONFIRMASI = ("Bukan Anda yang mendaftar? Abaikan saja. Tanpa konfirmasi, kami tidak mengirim kabar ke "
                      "alamat ini.")
KAKI = ("Email ini dikirim otomatis dan balasannya tidak terbaca. Berhenti menerima kabar lewat email: {url}")

# jenis -> (subjek, kalimat sebelum tautan halaman orang tua)
KABAR = {
    d.JENIS_TAGIHAN: ("Tagihan Jagomat belum dibayar",
                      "Tagihan {produk} belum dibayar. Rincian dan cara bayarnya ada di halaman orang tua:"),
    d.JENIS_BUKTI_SETUJU: ("Pembayaran Jagomat diterima",
                           "Bukti transfer {produk} sudah kami terima. Rinciannya ada di halaman orang tua:"),
    d.JENIS_BUKTI_TOLAK: ("Bukti transfer perlu diunggah ulang",
                          "Bukti transfer {produk} belum bisa kami terima. Alasannya ada di halaman orang tua, "
                          "dan bukti baru bisa diunggah dari sana:"),
    d.JENIS_SEGERA_HABIS: ("{Produk} berakhir {tanggal}",
                           "Masa {produk} berakhir pada {tanggal}. Kalau ingin lanjut, perpanjang dari halaman "
                           "orang tua:"),
    d.JENIS_HABIS: ("Masa {produk} sudah berakhir",
                    "Masa {produk} berakhir pada {tanggal}. Kalau ingin lanjut, perpanjang dari halaman orang tua:"),
    d.JENIS_PENGGANTI: ("Guru pengganti untuk les",
                        "Guru les pertemuan ke-{ke} berhalangan hadir. Les tetap berjalan di jam yang sama bersama "
                        "guru pengganti dari Jagomat. Jadwalnya ada di halaman orang tua:"),
    d.JENIS_GURU_BARU: ("Guru baru untuk les",
                        "Mulai pertemuan berikutnya, les akan dibimbing guru baru dari Jagomat. Jadwalnya ada di "
                        "halaman orang tua:"),
    d.JENIS_KELOMPOK: ("Kelompok Mini Class baru",
                       "Anak sekarang belajar di kelompok Mini Class yang baru. Jadwalnya ada di halaman orang tua:"),
    d.JENIS_CATATAN: ("Catatan les baru",
                      "Catatan les pertemuan ke-{ke} dari guru sudah ada. Bacanya di halaman orang tua:"),
}


@dataclass(frozen=True)
class Surel:
    subjek: str
    teks: str = field(repr=False)  # memuat token


def tanggal_panjang(iso: str) -> str:
    """'2027-01-03' -> '3 Januari 2027'."""
    nilai = date.fromisoformat(iso)
    return "%d %s %d" % (nilai.day, NAMA_BULAN[nilai.month - 1], nilai.year)


def _isian(produk: str, data: Mapping) -> dict:
    """Penanda yang tersedia. Produk di luar daftar -> ValueError."""
    if produk not in NAMA_PRODUK:
        raise ValueError("produk tidak dikenal")
    nama = NAMA_PRODUK[produk]
    isian = {"produk": nama, "Produk": nama[:1].upper() + nama[1:]}
    if "tanggal" in data:
        isian["tanggal"] = tanggal_panjang(data["tanggal"])
    if "ke" in data:
        isian["ke"] = int(data["ke"])
    return isian


def konfirmasi(token: str) -> Surel:
    isi = ISI_KONFIRMASI.format(url=brand.URL_SITUS + RUTE_KONFIRMASI + token)
    return Surel(SUBJEK_KONFIRMASI, "\n\n".join((PEMBUKA, isi, CATATAN_KONFIRMASI)))


def kabar(jenis: str, produk: str, data: Mapping, token_berhenti: str) -> Surel:
    """Email satu momen; jenis, produk, atau data yang kurang -> ValueError."""
    if jenis not in KABAR:
        raise ValueError("jenis kabar tidak dikenal")
    subjek, kalimat = KABAR[jenis]
    isian = _isian(produk, data)
    try:
        subjek, kalimat = subjek.format(**isian), kalimat.format(**isian)
    except KeyError:
        raise ValueError("data kabar tidak lengkap") from None
    kaki = KAKI.format(url=brand.URL_SITUS + RUTE_BERHENTI + token_berhenti)
    return Surel(subjek, "\n\n".join((PEMBUKA, kalimat + "\n" + URL_ORANG_TUA, kaki)))

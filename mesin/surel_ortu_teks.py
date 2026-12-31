"""Subjek dan isi email orang tua (teks polos). Murni: tanpa DB.

Isi tidak memuat nama anak, skor, diagnosis, nominal, atau tautan bertoken masuk; yang bertoken hanya konfirmasi,
berhenti, dan ganti sandi (yang terakhir hanya atas permintaan). Dari data momen hanya `tanggal` dan `ke` yang pernah
dipakai.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Mapping

import brand
import surel_ortu_dasar as d
from guru_honor_teks import NAMA_BULAN
from surel_ortu_alamat import token_sah

URL_ORANG_TUA = brand.URL_SITUS + "/orang-tua"
URL_MASUK = brand.URL_SITUS + "/masuk"
URL_BAHAN_TKA = brand.URL_SITUS + "/tka/bahan"
RUTE_KONFIRMASI = "/surel/konfirmasi/"
RUTE_BERHENTI = "/surel/berhenti/"
RUTE_SANDI = "/surel/sandi/"
PEMBUKA = "Halo Ayah/Bunda,"
NAMA_PRODUK = {d.PRODUK_KELAS: "paket les", d.PRODUK_HARIAN: "Latihan Harian", d.PRODUK_LOMBA: "paket lomba",
               d.PRODUK_PETA: "Peta Kemampuan"}
SUBJEK_KONFIRMASI = "Konfirmasi email Jagomat"
ISI_KONFIRMASI = ("Alamat ini didaftarkan untuk menerima kabar dari Jagomat: tagihan, masa paket, dan jadwal les. "
                  "Tekan tautan ini untuk mengonfirmasi, berlaku 3 hari: {url}")
CATATAN_KONFIRMASI = ("Bukan Anda yang mendaftar? Abaikan saja. Tanpa konfirmasi, kami tidak mengirim kabar ke "
                      "alamat ini.")
# Konfirmasi dari pendaftaran: satu email yang sekaligus mengabarkan akunnya sudah jadi.
SUBJEK_SAMBUTAN = "Akun Jagomat sudah jadi, konfirmasi email ini"
ISI_SAMBUTAN_AKUN = ("Akun orang tua di Jagomat sudah jadi. Masuk dengan nomor WhatsApp dan sandi yang tadi "
                     "didaftarkan:\n{url}")
ISI_SAMBUTAN_KONFIRMASI = ("Tekan tautan ini untuk mengonfirmasi email, berlaku 3 hari. Setelah itu kabar tagihan, "
                           "masa paket, dan jadwal les dikirim ke sini, dan sandi yang lupa bisa diganti lewat email "
                           "ini:\n{url}")
ISI_SAMBUTAN_TKA = "Tryout dan ringkasan materi TKA kelas 6 ada di sini:\n{url}"
SUBJEK_SANDI = "Ganti sandi akun Jagomat"
ISI_SANDI = ("Ada permintaan membuat sandi baru untuk akun orang tua Jagomat. Tekan tautan ini, berlaku 1 jam:\n"
             "{url}")
CATATAN_SANDI = "Bukan Anda yang meminta? Abaikan saja. Sandi lama tetap berlaku."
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


def _surel(subjek: str, *paragraf: str) -> Surel:
    return Surel(subjek, "\n\n".join((PEMBUKA, *paragraf)))


def konfirmasi(token: str, baru: bool = False, tka: bool = False) -> Surel:
    """`baru` = dari pendaftaran (sekalian mengabarkan akunnya jadi); `tka` hanya berarti bersama `baru`."""
    url = brand.URL_SITUS + RUTE_KONFIRMASI + token
    if not baru:
        return _surel(SUBJEK_KONFIRMASI, ISI_KONFIRMASI.format(url=url), CATATAN_KONFIRMASI)
    bahan = (ISI_SAMBUTAN_TKA.format(url=URL_BAHAN_TKA),) if tka else ()
    return _surel(SUBJEK_SAMBUTAN, ISI_SAMBUTAN_AKUN.format(url=URL_MASUK),
                  ISI_SAMBUTAN_KONFIRMASI.format(url=url), *bahan, CATATAN_KONFIRMASI)


def sandi(token) -> Surel:
    """Tautan ganti sandi; tanpa token berbentuk sah -> ValueError."""
    if not token_sah(token):
        raise ValueError("token tidak sah")
    return _surel(SUBJEK_SANDI, ISI_SANDI.format(url=brand.URL_SITUS + RUTE_SANDI + token), CATATAN_SANDI)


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

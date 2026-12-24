"""Penjelasan sembilan sakelar Pengaturan les di halaman Sakelar fitur: yang terbuka saat hidup dan tertutup saat mati.

Murni data. Nama sakelarnya di `pengaturan_les.DEFINISI`; teks sembilan sakelar fitur di `sakelar_registry`. Aturannya
sama: ditulis untuk Pemilik, singkat, tanpa istilah teknis, tanpa tanda kutip dan ampersand, dan `akibat_mati` menyebut
akibat terbesar yang benar-benar terjadi (dicocokkan dengan gerbang di kode 15 Des 2026; ubah keduanya bersamaan).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import pengaturan_les


@dataclass(frozen=True)
class TeksSakelarLes:
    """`dampak` dan `akibat_mati` dipakai sama seperti di `sakelar_registry.InfoSakelar`.

    `ada_angka` = angka aturannya bisa diubah di halaman Aturan les, jadi penjelasannya diberi tautan ke sana."""

    dampak: str
    akibat_mati: str
    ada_angka: bool = False


_TEKS: Dict[str, TeksSakelarLes] = {
    "private_otomatis_aktif": TeksSakelarLes(
        dampak="Orang tua memilih dari jam guru yang kosong, guru dipilihkan otomatis, dan jadwal langsung terkunci.",
        akibat_mati="Orang tua hanya mengajukan dua hari dan satu jam, lalu menunggu persetujuan admin. "
                    "Jadwal yang sudah terkunci tidak berubah."),
    "pengganti_tawar_aktif": TeksSakelarLes(
        dampak="Saat guru izin, admin menawarkan kelasnya ke guru lain, yang bisa menerima atau menolak di Panel Guru.",
        akibat_mati="Admin menetapkan guru pengganti langsung, tanpa ditawarkan dulu. Tawaran yang belum selesai tertahan: "
                    "guru tidak bisa menjawab dan admin tidak bisa memastikannya.",
        ada_angka=True),
    "honor_guru_aktif": TeksSakelarLes(
        dampak="Honor dihitung dari kelas yang anaknya hadir dan laporannya sudah dikirim; guru melihatnya di Panel Guru.",
        akibat_mati="Halaman honor di admin dan Panel Guru tidak bisa dibuka. Aturan, rekening guru, dan catatan bayarnya "
                    "tetap tersimpan.",
        ada_angka=True),
    "notifikasi_guru_aktif": TeksSakelarLes(
        dampak="Guru mendapat pemberitahuan dan ringkasan murid yang pindah kepadanya, dan admin mendapat daftar pesan "
               "WhatsApp untuk guru.",
        akibat_mati="Lonceng di Panel Guru, ringkasan murid yang pindah guru, dan daftar pesan WhatsApp untuk guru tidak "
                    "tampil."),
    "xp_level_aktif": TeksSakelarLes(
        dampak="Anak mendapat XP dari jawaban benar di Latihan Harian dan naik level tiap 500 XP.",
        akibat_mati="XP, Level, dan target harian tidak tampil. Kalau dinyalakan lagi, XP dari jawaban benar tetap terhitung, "
                    "tetapi bonus target selama mati hilang."),
    "lomba_fokus_aktif": TeksSakelarLes(
        dampak="Di Latihan Lomba, anak bisa mengulang jenis soal yang sering salah.",
        akibat_mati="Pilihan Latihan Fokus hilang dari Latihan Lomba. Hasil Latihan Fokus yang sudah ada tetap tampil."),
    "ortu_bantu_ai_aktif": TeksSakelarLes(
        dampak="Di halaman orang tua dan hasil Latihan Lomba anak, soal yang salah bisa disalin "
               "jadi pertanyaan untuk aplikasi AI. Jagomat tidak mengirim apa pun ke AI.",
        akibat_mati="Tombolnya hilang di kedua tempat. Contoh soal, hasil, dan pembahasannya tetap tampil."),
    "akun_orang_tua_aktif": TeksSakelarLes(
        dampak="Pendaftaran baru membuat akun Ayah/Bunda dengan nomor WhatsApp. Anak belajar lewat tombol Mulai belajar, "
               "dan kembali ke halaman Ayah/Bunda memakai PIN.",
        akibat_mati="Pendaftaran baru kembali membuat akun anak seperti sebelumnya. Ayah/Bunda yang sudah punya akun tetap "
                    "bisa masuk."),
    "lomba_belajar_aktif": TeksSakelarLes(
        dampak="Anak memilih satu jenis soal, melihat contoh dan langkahnya, lalu mengerjakan lima soal tanpa waktu. Jawaban benar langsung tampil.",
        akibat_mati="Tombol Belajar jenis soal hilang dari Latihan Lomba dan alamatnya tidak bisa dibuka. Tanda Sudah yang "
                    "sudah tersimpan tetap ada."),
}

if set(_TEKS) != set(pengaturan_les.KUNCI_SAKELAR_LES):
    raise RuntimeError("Penjelasan sakelar les harus memuat tepat semua KUNCI_SAKELAR_LES.")


def teks(kunci: str) -> TeksSakelarLes:
    """Penjelasan satu sakelar les; kunci di luar daftar = KeyError (kesalahan programmer)."""
    return _TEKS[kunci]

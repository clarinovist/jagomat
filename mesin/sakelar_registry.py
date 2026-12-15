"""Registri sakelar fitur untuk halaman admin: label, dampak, akibat mati, kelompok, dan pembaca env lama.

Murni data dan fungsi kecil. Env hanya dipakai sebagai nilai awal (seed) saat admin pertama kali mengubah
sakelar; env yang tidak sah dibaca sebagai mati (fail-closed) dan tidak merambat ke halaman admin.
Teks ditulis untuk Pemilik (bukan developer): singkat, tanpa istilah teknis, tanpa tanda kutip dan ampersand.
`akibat_mati` menyebut akibat terbesar yang benar-benar terjadi (dicocokkan dengan gerbang di kode 15 Des 2026), terutama
yang kena ke orang tua yang sudah membayar; rincian lengkapnya di `docs/katalog-sakelar.md`. Teks tujuh sakelar Pengaturan
les ada di `sakelar_les_teks`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict

import akses_harian
import contest_gate
import daftar_anak_gate
import feature_switch
import funnel_flag
import guru_daftar_gate
import paket_belajar_gate
import pesanan_transfer_gerbang
import sasmo_gate
import story_frames

KELOMPOK_PENJUALAN = "penjualan"
KELOMPOK_BELAJAR = "belajar"
KELOMPOK = (KELOMPOK_PENJUALAN, KELOMPOK_BELAJAR)


@dataclass(frozen=True)
class InfoSakelar:
    """Teks tampilan satu sakelar, kelompok di halaman, dan cara membaca nilai env lamanya.

    `dampak` tampil sesudah "Saat hidup:". `akibat_mati` tampil sesudah "Saat mati:" di panel penjelasan dan sesudah
    "Akibat:" di dialog Tinjau sebelum fitur yang sedang hidup dimatikan."""

    label: str
    dampak: str
    akibat_mati: str
    kelompok: str
    dari_env: Callable[[], bool]


_INFO = {
    "FUNNEL_AKTIF": InfoSakelar(
        label="Cek Kemampuan dan Peta Kemampuan",
        dampak="Anak bisa mengerjakan Cek Kemampuan, dan orang tua bisa membeli Peta Kemampuan.",
        akibat_mati="Cek Kemampuan tidak bisa dimulai dan Peta Kemampuan tidak bisa dibeli. "
                    "Cek ulang gratis dan Laporan Perkembangan untuk anak les ikut tertutup.",
        kelompok=KELOMPOK_PENJUALAN,
        dari_env=funnel_flag.dari_env),
    "PESANAN_TRANSFER_AKTIF": InfoSakelar(
        label="Bayar Peta Kemampuan lewat transfer",
        dampak="Orang tua bisa membayar Peta Kemampuan lewat transfer bank.",
        akibat_mati="Peta Kemampuan tidak bisa dibayar lewat transfer. "
                    "Bayar paket les, Latihan Harian, dan Paket Lomba tetap bisa.",
        kelompok=KELOMPOK_PENJUALAN,
        dari_env=pesanan_transfer_gerbang.dari_env),
    "OSN_BANK_KALIMAT": InfoSakelar(
        label="Variasi kalimat soal cerita",
        dampak="Sebagian soal cerita baru memakai kalimat dan nama yang berganti-ganti, supaya tidak terasa sama.",
        akibat_mati="Soal cerita baru kembali memakai kalimat standar. Soal yang sudah ada tidak berubah.",
        kelompok=KELOMPOK_BELAJAR,
        dari_env=story_frames.dari_env),
    "OSN_LOMBA": InfoSakelar(
        label="Latihan Lomba",
        dampak="Anak yang punya Paket Lomba atau akses gratis bisa berlatih untuk lomba, dan orang tua bisa membeli "
               "Paket Lomba.",
        akibat_mati="Latihan Lomba tertutup untuk anak dan guru, termasuk anak yang Paket Lombanya sudah lunas; "
                    "aksesnya tetap berakhir di hari lomba. Paket Lomba juga tidak bisa dibeli.",
        kelompok=KELOMPOK_BELAJAR,
        dari_env=contest_gate.dari_env),
    "DAFTAR_AKUN_ANAK": InfoSakelar(
        label="Akun anak dan halaman orang tua",
        dampak="Orang tua bisa mendaftarkan anaknya (selama Pendaftaran mandiri dibuka) dan melihat hasilnya di halaman "
               "orang tua.",
        akibat_mati="Halaman orang tua tidak bisa dibuka, termasuk tautan yang sudah dikirim lewat WhatsApp, dan "
                    "pendaftar baru mendapat akun guru. Anak tetap bisa masuk, tetapi tidak bisa mulai Cek Kemampuan "
                    "atau membeli Peta Kemampuan.",
        kelompok=KELOMPOK_PENJUALAN,
        dari_env=daftar_anak_gate.dari_env),
    "LATIHAN_HARIAN": InfoSakelar(
        label="Latihan Harian",
        dampak="Anak bisa berlatih satu sesi gratis per hari, atau tanpa batas untuk pelanggan dan anak les.",
        akibat_mati="Latihan Harian tertutup untuk semua anak, termasuk pelanggan, padahal masa langganannya tetap "
                    "berjalan. Orang tua juga tidak bisa membeli langganan.",
        kelompok=KELOMPOK_BELAJAR,
        dari_env=akses_harian.dari_env),
    "PAKET_BELAJAR": InfoSakelar(
        label="Paket Belajar 1 Bulan",
        dampak="Orang tua bisa memilih paket les Private atau Mini Class, membayar, dan mengatur jadwalnya.",
        akibat_mati="Anak yang sedang les tidak bisa melihat jadwal dan masuk kelas dari akunnya, padahal masa paketnya "
                    "tetap berjalan. Orang tua tidak bisa membeli paket atau melihat tagihan dan catatan les.",
        kelompok=KELOMPOK_PENJUALAN,
        dari_env=paket_belajar_gate.dari_env),
    "DAFTAR_GURU": InfoSakelar(
        label="Guru bisa daftar sendiri",
        dampak="Guru les bisa membuat akun sendiri selama Pendaftaran mandiri dibuka; admin lalu memasukkannya ke lembaga.",
        akibat_mati="Akun guru baru hanya bisa dibuat admin. Guru yang sudah punya akun tetap bisa masuk.",
        kelompok=KELOMPOK_PENJUALAN,
        dari_env=guru_daftar_gate.dari_env),
    "OSN_LOMBA_SASMO": InfoSakelar(
        label="Simulasi SASMO (kelas 2-6)",
        dampak="Admin bisa memilih soal SASMO kelas 2 sampai 6 saat membuat event lomba.",
        akibat_mati="Soal SASMO tidak bisa dipilih untuk event baru. Event SASMO yang sudah ada tetap berjalan.",
        kelompok=KELOMPOK_BELAJAR,
        dari_env=sasmo_gate.dari_env),
}

if tuple(_INFO) != feature_switch.NAMA_SAKELAR:
    raise RuntimeError("Registri sakelar harus memuat tepat nama dan urutan NAMA_SAKELAR.")

# Label lama sakelar pensiun, hanya untuk riwayat (audit lama). Tidak tampil di halaman Sakelar.
LABEL_PENSIUN = {
    "OSN_CETAK_RINGKAS": "Cetak pilihan ganda ringkas",
    "OSN_CEK_BLUEPRINT": "Cek 20 soal per kelas",
    "OSN_DASAR_LENGKAP": "Bilangan dasar lengkap (kelas 1-2)",
    "OSN_BILANGAN_SEKOLAH": "Bilangan Sekolah",
    "OSN_MATEMATIKA_AWAL": "Matematika Awal",
    "OSN_MATERI_DASAR": "Materi dasar",
}

if tuple(LABEL_PENSIUN) != feature_switch.NAMA_PENSIUN:
    raise RuntimeError("Label pensiun harus memuat tepat nama NAMA_PENSIUN.")


def info(nama: str) -> InfoSakelar:
    """Info satu sakelar; nama di luar daftar = KeyError (kesalahan programmer)."""
    return _INFO[nama]


def label_riwayat(nama: str) -> str:
    """Label untuk riwayat: sakelar aktif memakai label registri, pensiun memakai label lama, lainnya nama mentah."""
    if nama in _INFO:
        return _INFO[nama].label
    return LABEL_PENSIUN.get(nama, nama)


def nama_kelompok(kelompok: str) -> tuple:
    """Nama sakelar dalam satu kelompok, urutan registri."""
    return tuple(nama for nama, data in _INFO.items() if data.kelompok == kelompok)


def _baca_env(nama: str) -> bool:
    try:
        return bool(_INFO[nama].dari_env())
    except ValueError:
        return False


def seed_env() -> Dict[str, bool]:
    """Nilai awal semua sakelar dari env lama untuk feature_switch.daftar/ubah."""
    return {nama: _baca_env(nama) for nama in feature_switch.NAMA_SAKELAR}

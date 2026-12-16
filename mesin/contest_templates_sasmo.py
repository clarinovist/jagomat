"""Katalog template Simulasi SASMO (bank per kelas `sasmo_p2`..`sasmo_p6`), dikumpulkan dari modul per topik.

Didaftarkan ke `contest_core.REGISTRY` sekali saat modul ini diimpor (lewat `contest_templates`), seperti modul template
lain. Bank `sasmo_p*` baru bisa dipilih admin bila sakelar `OSN_LOMBA_SASMO` hidup (`contest_bank`).
"""
from __future__ import annotations

from typing import Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_templates_sasmo_aritmetika as _aritmetika
import contest_templates_sasmo_aritmetika_b as _aritmetika_b
import contest_templates_sasmo_cerita as _cerita
import contest_templates_sasmo_baru as _baru
import contest_templates_sasmo_geometri as _geometri
import contest_templates_sasmo_langka as _langka
import contest_templates_sasmo_naik_a as _naik_a
import contest_templates_sasmo_naik_b as _naik_b
import contest_templates_sasmo_naik_c as _naik_c
import contest_templates_sasmo_nonrutin as _nonrutin
import contest_templates_sasmo_p2 as _p2
import contest_templates_sasmo_p2_b as _p2_b
import contest_templates_sasmo_p2_c as _p2_c
import contest_templates_sasmo_statistika as _statistika

# Label jenis untuk Guru (halaman "Paling sering salah"), sama untuk semua kelas. Disalin ke `contest_label_jenis`
# per id terdaftar saat template SASMO didaftarkan (tes di sana mewajibkan label hanya untuk id terdaftar).
LABEL_JENIS = {
    "persamaan_lambang": "Persamaan lambang buah",
    "pola_berulang": "Bentuk ke-n pola berulang",
    "jarak_tiang": "Jarak pohon/tiang berjajar",
    "urutan_baris": "Urutan anak berbaris",
    "konversi_satuan": "Konversi satuan dan uang",
    "sarang_merpati": "Ambil tanpa melihat agar pasti",
    "digit_hilang": "Angka hilang agar habis dibagi",
    "kelipatan_hitung": "Banyak kelipatan dalam rentang",
    "digit_terakhir": "Angka satuan hasil kali/pangkat",
    "teleskopik": "Jumlah pecahan teleskopik",
    "barisan": "Suku hilang atau suku ke-n barisan",
    "hitung_trik": "Hitung cepat dengan pengelompokan",
    "digit_halaman": "Banyak angka untuk nomor halaman",
    "umur_rantai": "Rantai selisih umur",
    "jumlah_selisih": "Jumlah dan selisih (model batang)",
    "ayam_kelinci": "Ayam-kelinci / dua harga / skor benar-salah",
    "kerja_mundur": "Kerja mundur dari hasil akhir",
    "pecahan_sisa": "Pecahan dari sisa",
    "rasio_pindah": "Perbandingan sebelum dan sesudah berubah",
    "kecepatan_kerja": "Kecepatan berpapasan/menyusul atau dua keran",
    "kalender_hari": "Hari pada tanggal lain",
    "jam": "Selang waktu atau sudut jarum jam",
    "hitung_segitiga": "Menghitung segitiga pada gambar",
    "hitung_persegi_panjang": "Menghitung persegi panjang/persegi di kisi",
    "luas_arsir": "Luas atau keliling daerah arsiran",
    "diagram_batang": "Membaca diagram batang",
    "dadu": "Banyak hasil atau peluang dadu",
    "kriptaritma": "Kriptaritma (huruf menjadi angka)",
    "lintasan_grid": "Banyak jalan terpendek di kisi",
    "cara_bayar": "Banyak cara membayar tepat",
    "logika_jujur": "Logika jujur-bohong",
    "putar_cermin": "Pola diputar atau dicerminkan",
    "kubus_cat": "Kubus kecil dengan sisi tercat",
    "korek": "Batang korek susunan bangun",
    "susun_bilangan": "Menyusun bilangan dari kartu angka",
    "angka_hilang": "Angka yang hilang pada kalimat matematika",
    "tumpukan_kubus": "Menghitung tumpukan kubus satuan",
    "jaring_kubus": "Jaring kubus dan sisi berhadapan",
    "teka_kisi": "Teka-teki kisi berjumlah sama",
    "piktogram": "Membaca piktogram dan tabel turus",
    "antrean": "Banyak anak dalam antrean",
    "tanda_hilang": "Tanda operasi yang hilang",
    "persen_cerita": "Persen dalam soal cerita",
    "campuran": "Campuran dua larutan atau harga",
    "tampak_kubus": "Tampak atas, depan, dan samping kubus",
    "angka_terbalik": "Kartu bilangan diputar setengah putaran",
    "pewarnaan_peta": "Mewarnai peta, daerah bersebelahan beda",
    "jadwal_optimal": "Jadwal dengan waktu paling singkat",
}

MODUL = (_aritmetika, _aritmetika_b, _cerita, _geometri, _nonrutin, _statistika, _p2, _p2_b, _p2_c, _naik_a, _naik_b, _naik_c, _baru,
         _langka)


def keluarga() -> Tuple[D.Keluarga, ...]:
    return tuple(k for modul in MODUL for k in modul.KELUARGA)


def katalog(kelas: int = 0) -> Tuple[C.Template, ...]:
    """Semua template SASMO (atau satu kelas bila `kelas` diisi), terurut menurut id."""
    semua = [t for k in keluarga() for t in D.template_keluarga(k)]
    if kelas:
        semua = [t for t in semua if D.kelas_template(t.id) == kelas]
    return tuple(sorted(semua, key=lambda t: t.id))


def label_per_id() -> dict:
    """Label Guru per id template SASMO (awalan "SASMO P<kelas>: ", unik per kelas), untuk `contest_label_jenis`."""
    return {t.id: f"SASMO P{D.kelas_template(t.id)}: {LABEL_JENIS[D.nama_jenis(t.id)]}" for t in katalog()}


TERDAFTAR = tuple(C.daftarkan(t) for t in katalog())

"""Deskripsi mata ujian Tryout TKA: halaman, skrip, dan rute memakai satu kode untuk semuanya. Murni.

Yang berbeda antar mapel (nama, jalur, awalan simpanan di HP, pembagian bagian, rata-rata nasional, dan beberapa
kalimat) ada di sini; bank soalnya modul `tka_soal` atau `tka_bindo_soal` yang antarmukanya mirip.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import ModuleType

import tka_bindo_soal
import tka_perkiraan
import tka_soal

CATATAN_DUA_MAPEL = "Matematika + Bahasa Indonesia"
_KOLOM_PUBLIK = ("no", "materi", "kelompok", "bentuk", "tanya", "opsi", "gambar")


@dataclass(frozen=True)
class Mapel:
    kode: str
    nama: str
    bank: ModuleType
    jalur: str  # awalan rute; tryout dan kunci ada di bawahnya
    awalan: str  # awalan nama `localStorage`, beda per mapel supaya simpanan tidak tercampur
    kode_tujuan: str  # isian `ke` pada form serah terima orang tua -> mode anak
    bagian: tuple  # jumlah soal tiap bagian cicilan
    rerata: float  # rata-rata nasional 2026, porsi 0-1
    kolom_publik: tuple
    siapkan: str
    hati: str
    semua_tepat: str
    judul_bahas: str
    ajakan: str
    ada_contoh: bool  # bank bisa memakai soal contoh
    ada_bacaan: bool  # soal mengikuti teks bacaan
    dipantau: bool  # tryout publiknya dihitung di pantauan kunjungan

    def alamat_tryout(self, nomor: int) -> str:
        return "%s/tryout/%d" % (self.jalur, nomor)

    def alamat_kunci(self, nomor: int) -> str:
        return "%s/kunci/%d" % (self.jalur, nomor)

    def nama_simpanan(self, nomor: int, sidik: str) -> str:
        return "%s_%d_%s" % (self.awalan, nomor, sidik)

    def terbuka(self) -> bool:
        return self.bank.terbuka()

    def contoh(self, nomor: int) -> bool:
        return self.ada_contoh and self.bank.contoh(nomor)

    def bacaan(self, nomor: int) -> list:
        return self.bank.bacaan(nomor) if self.ada_bacaan else []


MATEMATIKA = Mapel(
    kode="mtk", nama="Matematika", bank=tka_soal, jalur="/tka", awalan="jagomat_tka", kode_tujuan="tka-%d",
    bagian=(10, 10, 10), rerata=tka_perkiraan.RERATA_NASIONAL, kolom_publik=_KOLOM_PUBLIK,
    siapkan="Siapkan kertas untuk menghitung",
    hati="Tiap materi baru dilihat dari satu atau dua soal, jadi anggap ini petunjuk awal.",
    semua_tepat="Semua benar. Coba ceritakan caramu menghitung ke Ayah atau Bunda.",
    judul_bahas="Caranya", ajakan="Tryout 2 dan 3, 4 ringkasan materi, dan panduan untuk Bunda. Gratis.",
    ada_contoh=True, ada_bacaan=False, dipantau=True,
)

BAHASA_INDONESIA = Mapel(
    kode="bindo", nama="Bahasa Indonesia", bank=tka_bindo_soal, jalur="/tka/bahasa", awalan="jagomat_tka_bindo",
    kode_tujuan="tka-bindo-%d", bagian=(12, 9, 9), rerata=0.6014,  # rata-rata TKA Bahasa Indonesia SD 2026: 60,14
    kolom_publik=("no", "teks") + _KOLOM_PUBLIK[1:],
    siapkan="Cari tempat yang tenang untuk membaca",
    hati="Tiap materi baru dilihat dari beberapa soal, jadi anggap ini petunjuk awal.",
    semua_tepat="Semua benar. Coba ceritakan isi bacaannya ke Ayah atau Bunda.",
    judul_bahas="Penjelasan", ajakan="Tryout 2 dan 3 Bahasa Indonesia terbuka sesudah daftar. Gratis.",
    ada_contoh=False, ada_bacaan=True, dipantau=False,
)


def nama_tayang(sambung: str) -> str:
    """Nama mapel yang tayang, misalnya "Matematika atau Bahasa Indonesia"."""
    return sambung.join(m.nama for m in (MATEMATIKA, BAHASA_INDONESIA) if m is MATEMATIKA or m.terbuka())


def catatan() -> str:
    """Catatan kecil mapel di halaman depan dan bahan; "menyusul" selama Bahasa Indonesia belum tayang."""
    return CATATAN_DUA_MAPEL if BAHASA_INDONESIA.terbuka() else tka_soal.CATATAN_MAPEL

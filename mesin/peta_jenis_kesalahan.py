"""Jenis kesalahan per jawaban salah untuk "Jenis kesalahan" laporan Peta (enum awam, tanpa kode diagnosis).

Isi disetujui Pemilik (29 Nov 2026).

Pemetaan kode malrule ke jenis: K dan T -> konsep; H -> langkah; B, E, dan N -> teliti. Kode tak dikenal atau tanpa
kecocokan (None) -> konsep. Prioritas: jawaban salah yang diisi kurang dari AMBANG_CEPAT_DETIK detik menjadi "cepat"
lebih dulu, sebelum kode dibaca. Fungsi ini hanya dipanggil untuk jawaban salah; benar, dilewati, dan belum dinilai
tidak punya jenis.

Modul ini daun: tidak mengimpor snapshot atau pembaca proses. Snapshot mengimpor ulang `AMBANG_CEPAT_DETIK` dari sini.
"""
from __future__ import annotations

JENIS_KESALAHAN = ("konsep", "cepat", "langkah", "teliti")
LABEL_JENIS_KESALAHAN = {
    "konsep": "Belum paham konsep",
    "cepat": "Dijawab terlalu cepat",
    "langkah": "Langkah keliru",
    "teliti": "Kurang teliti",
}
KODE_KE_JENIS = {"K": "konsep", "T": "konsep", "H": "langkah", "B": "teliti", "E": "teliti", "N": "teliti"}
JENIS_DEFAULT = "konsep"
# Jawaban salah yang diisi kurang dari ambang ini dihitung sebagai "terlalu cepat" (tanpa menilai anak).
AMBANG_CEPAT_DETIK = 10


def _periksa_masukan(kode, detik) -> None:
    if kode is not None and type(kode) is not str:
        raise ValueError("kode diagnosis harus teks atau None")
    if detik is not None and (type(detik) is not int or detik < 0):
        raise ValueError("detik harus bilangan bulat tak negatif atau None")


def jenis_kesalahan(kode, detik) -> str:
    """Jenis awam (salah satu `JENIS_KESALAHAN`) untuk satu jawaban salah.

    `kode` adalah kode malrule (atau None bila tidak ada kecocokan); `detik` adalah waktu jawaban (atau None).
    Tipe tak sah (termasuk bool) -> ValueError.
    """
    _periksa_masukan(kode, detik)
    if detik is not None and detik < AMBANG_CEPAT_DETIK:
        return "cepat"
    return KODE_KE_JENIS.get(kode, JENIS_DEFAULT)

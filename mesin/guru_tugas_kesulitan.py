"""Tingkat kesulitan tugas guru (keputusan Pemilik 3 Des 2026).

Form "Buat tugas" memilih Mudah, Sedang, atau Sulit. Server memetakannya ke level generator relatif terhadap
kelas anak (`siswa.tingkat`): Mudah = satu level di bawah, Sedang = sama, Sulit = satu level di atas, dengan
urutan `templates.LEVEL`. Di ujung urutan (P1 untuk "di bawah", P6 untuk "di atas") pemetaan tidak ada dan
tugas ditolak, bukan digeser diam-diam.

Label relatif ("Di bawah kelasnya", "Sesuai kelas", "Di atas kelasnya") hanya untuk panel guru. Modul ini murni:
tanpa baca DB dan tanpa HTML. Campur tidak dibangun (keputusan Pemilik 7 Des 2026): satu sesi berisi satu level di
generator, dan level itu dipakai diagnosis serta siklus belajar.
"""
from __future__ import annotations

from typing import Optional

import templates

KODE_MUDAH = "mudah"
KODE_SEDANG = "sedang"
KODE_SULIT = "sulit"
KODE_SAH = (KODE_MUDAH, KODE_SEDANG, KODE_SULIT)
BAWAAN = KODE_SEDANG

LABEL_FORM = {KODE_MUDAH: "Mudah", KODE_SEDANG: "Sedang", KODE_SULIT: "Sulit"}
GESERAN_LEVEL = {KODE_MUDAH: -1, KODE_SEDANG: 0, KODE_SULIT: 1}
LABEL_PER_SELISIH = {-1: "Di bawah kelasnya", 0: "Sesuai kelas", 1: "Di atas kelasnya"}


def level_target(tingkat: Optional[str], kode: str) -> Optional[str]:
    """Level generator untuk kode kesulitan pada kelas anak `tingkat`.

    None bila kode tidak dikenal, tingkat di luar `templates.LEVEL`, atau geseran keluar dari ujung urutan.
    """
    if kode not in GESERAN_LEVEL or tingkat not in templates.LEVEL:
        return None
    indeks = templates.LEVEL.index(tingkat) + GESERAN_LEVEL[kode]
    if not 0 <= indeks < len(templates.LEVEL):
        return None
    return templates.LEVEL[indeks]


def label_relatif(level_sesi: Optional[str], tingkat: Optional[str]) -> Optional[str]:
    """Label relatif level sesi terhadap kelas anak sekarang.

    None bila salah satu level tidak dikenal atau selisihnya bukan -1, 0, atau +1. Tidak dikarang.
    """
    if level_sesi not in templates.LEVEL or tingkat not in templates.LEVEL:
        return None
    selisih = templates.LEVEL.index(level_sesi) - templates.LEVEL.index(tingkat)
    return LABEL_PER_SELISIH.get(selisih)

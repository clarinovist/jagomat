"""Perkiraan nilai TKA (bawaan: Matematika) sebagai rentang, dari banyaknya jawaban benar di tryout. Murni.

Kemampuan anak dianggap sebaran beta: titik awal rata-rata nasional (seberat `KEKUATAN_AWAL` soal), lalu hasil tryout
seberat `bobot()` soal efektif (lebih ringan dari jumlah soalnya karena performa naik turun dari hari ke hari). Nilai
ujian = beta-binomial atas `SOAL_UJIAN` soal; yang ditampilkan bagian tengah selebar `ISI_RENTANG`. Ini perkiraan yang
belum diuji dengan nilai asli (lihat `scripts/tka_uji_perkiraan.py`).
"""
from __future__ import annotations

import math

RERATA_NASIONAL = 0.4341  # rata-rata TKA Matematika SD 2026: 43,41
KEKUATAN_AWAL = 5.0
GOYANG_HARI = 0.06  # simpangan porsi benar anak yang sama di hari yang berbeda
ISI_RENTANG = 0.8
SOAL_UJIAN = 30
SOAL_PER_TRYOUT = 30
_SELISIH_BULAT = 1e-12


def bobot(jumlah_tryout: int) -> float:
    """Jumlah soal efektif dari `jumlah_tryout` tryout."""
    soal = SOAL_PER_TRYOUT * jumlah_tryout
    return 1 / (1 / soal + 4 * GOYANG_HARI ** 2 * (1 + 1 / jumlah_tryout))


def _log_beta(a: float, b: float) -> float:
    return math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)


def _peluang(skor: int, a: float, b: float) -> float:
    """Peluang beta-binomial menjawab benar `skor` dari `SOAL_UJIAN` soal."""
    pilihan = math.lgamma(SOAL_UJIAN + 1) - math.lgamma(skor + 1) - math.lgamma(SOAL_UJIAN - skor + 1)
    return math.exp(pilihan + _log_beta(skor + a, SOAL_UJIAN - skor + b) - _log_beta(a, b))


def _kuantil(sebaran: tuple, batas: float) -> int:
    kumulatif = 0.0
    for skor, peluang in enumerate(sebaran):
        kumulatif += peluang
        if kumulatif >= batas - _SELISIH_BULAT:
            return skor
    return SOAL_UJIAN


def _rentang(benar: int, jumlah_tryout: int, rerata: float) -> tuple:
    porsi, n_efektif = benar / (SOAL_PER_TRYOUT * jumlah_tryout), bobot(jumlah_tryout)
    a = KEKUATAN_AWAL * rerata + porsi * n_efektif
    b = KEKUATAN_AWAL * (1 - rerata) + (1 - porsi) * n_efektif
    sebaran = tuple(_peluang(skor, a, b) for skor in range(SOAL_UJIAN + 1))
    ekor = (1 - ISI_RENTANG) / 2
    bawah, atas = (round(_kuantil(sebaran, batas) / SOAL_UJIAN * 100) for batas in (ekor, 1 - ekor))
    return bawah, round(a / (a + b) * 100), atas


def tabel(jumlah_tryout: int, rerata: float = RERATA_NASIONAL) -> tuple:
    """(bawah, tengah, atas) dalam skala 0-100 untuk total benar 0 sampai 30 x `jumlah_tryout`.

    `rerata` = rata-rata nasional mapel itu (porsi 0-1); bawaannya Matematika."""
    if type(jumlah_tryout) is not int or jumlah_tryout < 1:
        raise ValueError("jumlah tryout tidak sah")
    if not 0 < rerata < 1:
        raise ValueError("rata-rata nasional tidak sah")
    return tuple(_rentang(benar, jumlah_tryout, rerata) for benar in range(SOAL_PER_TRYOUT * jumlah_tryout + 1))

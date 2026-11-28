"""Kelas warna `<meter>` laporan Peta versi 4 (DRAF): rendah koral, sedang amber, tinggi hijau.

Ambang memakai `peta_v3_aturan.status_materi` (rasio tepat dengan `Fraction`: >= AMBANG_KUAT tinggi, <= AMBANG_PERLU
rendah, di antaranya sedang), jadi warna selalu sejalan dengan label status. Pemanggil wajib menjaga total >= 1;
tingkat tanpa soal tidak punya meter sama sekali.
"""
from __future__ import annotations

import peta_v3_aturan as aturan

KELAS_METER_V4 = "ortu-peta-v4-meter-st"
KELAS_METER_RENDAH = "ortu-peta-v4-meter-rendah-st"
KELAS_METER_SEDANG = "ortu-peta-v4-meter-sedang-st"
KELAS_METER_TINGGI = "ortu-peta-v4-meter-tinggi-st"
KELAS_PER_STATUS = {
    aturan.STATUS_BELUM: KELAS_METER_RENDAH,
    aturan.STATUS_PERLU: KELAS_METER_SEDANG,
    aturan.STATUS_DIKUASAI: KELAS_METER_TINGGI,
}


def kelas_meter(benar: int, total: int) -> str:
    """Modifier warna meter untuk satu tingkat atau materi dengan `total` >= 1."""
    return KELAS_PER_STATUS[aturan.status_materi(benar, total)]

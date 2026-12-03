"""Filter "Slot pekan ini" Jadwal Private: pekan Senin-Minggu WIB (T4c-6 C1). Murni, tanpa DB."""
from __future__ import annotations

from datetime import date

import jadwal_private_pekan as pekan

SENIN = date(2026, 12, 7)  # Senin 7 Des 2026 (WIB)


def test_slot_minggu_2330_wib_masuk_pekan_ini():
    assert pekan.dalam_pekan("2026-12-13T16:30:00", SENIN)  # Minggu 23.30 WIB = 16.30 UTC


def test_slot_senin_berikutnya_0030_wib_tidak_masuk_pekan_ini():
    assert not pekan.dalam_pekan("2026-12-13T17:30:00", SENIN)  # Senin 00.30 WIB = Minggu 17.30 UTC


def test_slot_senin_0000_wib_masuk_dan_minggu_sebelumnya_tidak():
    assert pekan.dalam_pekan("2026-12-06T17:00:00", SENIN)  # Senin 00.00 WIB
    assert not pekan.dalam_pekan("2026-12-06T16:59:00", SENIN)  # Minggu 23.59 WIB


def test_label_pekan_dalam_satu_bulan():
    assert pekan.label_pekan(SENIN) == "7–13 Des"


def test_label_pekan_lintas_bulan_dan_tahun():
    assert pekan.label_pekan(date(2026, 12, 28)) == "28 Des–3 Jan"

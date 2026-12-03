"""Pekan berjalan untuk filter "Slot pekan ini" di Jadwal Private: Senin sampai Minggu menurut WIB.

Murni tanpa I/O. Waktu slot berupa UTC naif (`mulai`); tanggalnya dihitung ke WIB lewat `jadwal_dasar`.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import List, Sequence

import admin_labels as L
import jadwal_dasar as jd
import kapasitas

HARI_PEKAN = 7
PEMISAH_RENTANG = "–"


def senin_kini(kini: str) -> date:
    """Senin pekan yang memuat `kini` (UTC naif) menurut WIB."""
    return kapasitas.senin_dari(jd.tanggal_wib(kini))


def dalam_pekan(mulai_baku: str, senin: date) -> bool:
    """True bila slot yang mulai pada `mulai_baku` (UTC naif) jatuh Senin sampai Minggu pekan `senin` menurut WIB."""
    return senin <= jd.tanggal_wib(mulai_baku) < senin + timedelta(days=HARI_PEKAN)


def saring_pekan(slot: Sequence, kini: str) -> List:
    """Slot yang jatuh di pekan berjalan `kini`; objek slot tidak diubah."""
    senin = senin_kini(kini)
    return [item for item in slot if dalam_pekan(item.mulai, senin)]


def label_pekan(senin: date) -> str:
    """Rentang tanggal pekan untuk label chip, mis. "7–13 Des" atau "28 Des–3 Jan"."""
    minggu = senin + timedelta(days=HARI_PEKAN - 1)
    awal = str(senin.day) if senin.month == minggu.month else "%d %s" % (senin.day, L.BULAN[senin.month - 1])
    return "%s%s%d %s" % (awal, PEMISAH_RENTANG, minggu.day, L.BULAN[minggu.month - 1])

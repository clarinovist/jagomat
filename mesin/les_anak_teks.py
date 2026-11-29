"""Teks bersama layar les anak: waktu WIB dengan nama hari, dan sapaan guru "Kak <nama>".

Waktu di DB jadwal/catatan adalah UTC naif `YYYY-MM-DDTHH:MM:SS`; WIB = UTC+7 tanpa musim. Nama guru dari
`jadwal_anak_kartu.nama_guru` (nama login guru aktif saja); id akun guru tidak pernah tampil.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, Optional

import format_tanggal
import guru_pertemuan_aturan as pertemuan

SELISIH_WIB = timedelta(hours=7)
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
SAPAAN_GURU_BAWAAN = "Guru"


def _ke_wib(waktu_utc: str) -> datetime:
    if not pertemuan.waktu_sah(waktu_utc):
        raise ValueError("Waktu harus format baku UTC.")
    return datetime.strptime(waktu_utc, pertemuan.FORMAT_WAKTU) + SELISIH_WIB


def hari_tanggal_wib(waktu_utc: str) -> str:
    """'Kamis, 3 Des' (tanpa tahun dan jam)."""
    wib = _ke_wib(waktu_utc)
    return f"{HARI[wib.weekday()]}, {wib.day} {format_tanggal.BULAN_PENDEK[wib.month - 1]}"


def hari_jam_wib(waktu_utc: str) -> str:
    """'Kamis, 3 Des pukul 15.00'."""
    return f"{hari_tanggal_wib(waktu_utc)} pukul {_ke_wib(waktu_utc):%H.%M}"


def jam_wib(waktu_utc: str) -> str:
    return f"{_ke_wib(waktu_utc):%H.%M}"


def sapaan_guru(nama: Optional[str]) -> str:
    """'Kak <nama>' atau 'Guru' bila nama tidak ada (guru nonaktif, akun hilang)."""
    return SAPAAN_GURU_BAWAAN if not nama else f"Kak {nama}"


class PenamaGuru:
    """Sapaan guru per id akun dengan cache satu render, supaya berkas akun hanya dibaca sekali per guru."""

    def __init__(self) -> None:
        self._cache: Dict[str, str] = {}

    def __call__(self, guru_akun: str) -> str:
        if guru_akun not in self._cache:
            import jadwal_anak_kartu
            self._cache[guru_akun] = sapaan_guru(jadwal_anak_kartu.nama_guru(guru_akun))
        return self._cache[guru_akun]

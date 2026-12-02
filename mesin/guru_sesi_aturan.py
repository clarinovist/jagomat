"""Aturan isian form sesi tab "Latihan & Diagnosis" Panel Guru v2 (P3 tahap 3c). Murni: tanpa DB dan tanpa HTTP.

Isian yang lolos aturan ini dipetakan ke layanan pembuatan sesi yang sama dengan rute lama. Pesan galat tidak
memantulkan nilai dari klien.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Optional

import templates
import topics

JENIS_DIAGNOSTIK = "diagnostik"
JENIS_CAMPURAN = "campuran"
JENIS_CEPAT = "cepat"
JENIS_SAH = (JENIS_DIAGNOSTIK, JENIS_CAMPURAN, JENIS_CEPAT)
JUMLAH_PILIHAN = (10, 15, 20, 25, 30)
DURASI_MIN = 5
DURASI_MAKS = 180
DURASI_TANPA_TIMER = 15  # nilai bawaan layanan lama saat timer tidak dipakai
FORMAT_BAWAAN = "isian"
FIELD_WAJIB = frozenset({"token", "jenis", "topik", "jumlah_soal", "durasi_menit", "kembali"})
FIELD_OPSIONAL = frozenset({"level"})
_POLA_JUMLAH = re.compile(r"[0-9]{1,2}")
_POLA_DURASI = re.compile(r"[0-9]{1,3}")


class IsianTidakSah(ValueError):
    """Isian melanggar aturan; pesannya hanya menyebut aturan, tidak nilai klien."""


@dataclass(frozen=True)
class Rencana:
    jenis: str
    topik: str = ""
    jumlah: Optional[int] = None
    durasi_menit: Optional[int] = None
    level: Optional[str] = None


def rencana_dari_isian(isian: Mapping) -> Rencana:
    """Rencana sesi dari isian yang sudah berbentuk benar; IsianTidakSah bila nilainya tidak sah."""
    jenis = isian["jenis"]
    if jenis not in JENIS_SAH:
        raise IsianTidakSah("jenis sesi tidak dikenal")
    if jenis == JENIS_DIAGNOSTIK:
        _kosong(isian["durasi_menit"], "waktu")
        return Rencana(jenis, level=_level(isian.get("level", "")))
    _kosong(isian.get("level", ""), "level")
    topik = _topik(isian["topik"])
    jumlah = _jumlah(isian["jumlah_soal"])
    if jenis == JENIS_CAMPURAN:
        _kosong(isian["durasi_menit"], "waktu")
        return Rencana(jenis, topik=topik, jumlah=jumlah)
    return Rencana(jenis, topik=topik, jumlah=jumlah, durasi_menit=_durasi(isian["durasi_menit"]))


def _kosong(nilai: str, nama: str) -> None:
    if nilai:
        raise IsianTidakSah("%s tidak dipakai untuk jenis sesi ini" % nama)


def _level(teks: str) -> Optional[str]:
    if not teks:
        return None
    if teks not in templates.LEVEL:
        raise IsianTidakSah("level tidak dikenal")
    return teks


def _topik(teks: str) -> str:
    if teks not in topics.daftar_topik():
        raise IsianTidakSah("materi tidak dikenal")
    return teks


def _jumlah(teks: str) -> Optional[int]:
    if not teks:
        return None
    if not _POLA_JUMLAH.fullmatch(teks) or int(teks) not in JUMLAH_PILIHAN:
        raise IsianTidakSah("jumlah soal di luar pilihan")
    return int(teks)


def _durasi(teks: str) -> Optional[int]:
    if not teks:
        return None
    if not _POLA_DURASI.fullmatch(teks) or not DURASI_MIN <= int(teks) <= DURASI_MAKS:
        raise IsianTidakSah("waktu di luar rentang")
    return int(teks)

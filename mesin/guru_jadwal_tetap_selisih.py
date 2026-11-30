"""Ringkasan jadwal tetap untuk layar guru dan admin: selisih dua jadwal, ringkas per hari, total jam. Murni, tanpa I/O.

Blok = tuple (hari ISO, mulai, selesai) menit WIB yang sudah divalidasi `guru_jadwal_tetap_aturan`. None/() = tanpa jam.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional, Sequence, Tuple

import guru_jadwal_tetap_aturan as aturan
import jadwal_dasar as jd

MENIT_PER_JAM = 60
_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def _nama_hari(hari: int) -> str:
    return aturan.NAMA_HARI[hari - aturan.HARI_MIN]


def _rentang(blok_hari: Sequence[tuple]) -> str:
    return ", ".join(f"{aturan.label_menit(m)}–{aturan.label_menit(s)}" for _h, m, s in blok_hari)


def _per_hari(blok: Optional[Sequence[tuple]], hari: int) -> tuple:
    return tuple(b for b in (blok or ()) if b[0] == hari)


def ringkas_selisih(lama: Optional[Sequence[tuple]], baru: Optional[Sequence[tuple]]) -> Tuple[str, ...]:
    """Perubahan per hari: "Tambah Minggu 10.00–12.00", "Hapus Jumat 16.00–18.00", "Ubah Selasa 15.00–17.00 →
    16.00–18.00". Hari yang sama persis dilewati; kosong = tanpa perubahan."""
    hasil = []
    for hari in range(aturan.HARI_MIN, aturan.HARI_MAKS + 1):
        a, b = _per_hari(lama, hari), _per_hari(baru, hari)
        if a == b:
            continue
        nama = _nama_hari(hari)
        if not a:
            hasil.append(f"Tambah {nama} {_rentang(b)}")
        elif not b:
            hasil.append(f"Hapus {nama} {_rentang(a)}")
        else:
            hasil.append(f"Ubah {nama} {_rentang(a)} → {_rentang(b)}")
    return tuple(hasil)


def ringkas_hari(blok: Optional[Sequence[tuple]]) -> Tuple[str, ...]:
    """Satu baris per hari berjadwal: "Senin 15.00–17.00, 18.00–20.00"."""
    return tuple(f"{_nama_hari(hari)} {_rentang(_per_hari(blok, hari))}"
                 for hari in range(aturan.HARI_MIN, aturan.HARI_MAKS + 1) if _per_hari(blok, hari))


def total_jam(blok: Optional[Sequence[tuple]]) -> str:
    """Total jam per minggu sebagai teks: "12" atau "12,5"."""
    menit = sum(s - m for _h, m, s in (blok or ()))
    jam, sisa = divmod(menit, MENIT_PER_JAM)
    return str(jam) if not sisa else f"{jam},5"


def tanggal_pendek(tanggal: date) -> str:
    """"4 Jan"."""
    return f"{tanggal.day} {_BULAN[tanggal.month - 1]}"


def hari_jam_wib(mulai_baku: str) -> str:
    """Waktu UTC baku menjadi "Jumat 16.00" (WIB)."""
    waktu = datetime.strptime(mulai_baku, jd.FORMAT_BAKU).replace(tzinfo=timezone.utc).astimezone(jd.WIB)
    return f"{aturan.NAMA_HARI[waktu.weekday()]} {waktu.hour:02d}.{waktu.minute:02d}"

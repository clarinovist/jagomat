"""Berkas PDF bahan TKA (ringkasan dan panduan) di `aset/tka/`, hanya lewat allowlist.

Kode dari permintaan tidak pernah digabung ke path: path dibentuk dari kunci allowlist yang cocok persis.
"""
from __future__ import annotations

from pathlib import Path
from types import MappingProxyType
from typing import Optional

FOLDER = Path(__file__).resolve().parent / "aset" / "tka"
AWALAN_PDF = b"%PDF-"

RINGKASAN = (
    ("pecahan-persen", "Pecahan dan persen"),
    ("keliling-luas", "Keliling dan luas"),
    ("satuan-volume", "Satuan dan volume"),
    ("membaca-data", "Membaca data"),
)
# Materi soal -> ringkasan yang benar-benar membahasnya. Materi lain diarahkan ke pembahasan, bukan ke PDF yang meleset.
RINGKASAN_MATERI = MappingProxyType({
    "Hubungan pecahan, desimal, dan persen": "pecahan-persen",
    "Keliling dan luas bangun datar": "keliling-luas",
    "Volume kubus, balok, dan gabungannya": "satuan-volume",
    "Volume benda dengan satuan baku": "satuan-volume",
    "Mengambil informasi dan memakai data": "membaca-data",
    "Penyajian data: gambar, piktogram, diagram batang, tabel": "membaca-data",
})
PANDUAN = ("panduan-orang-tua", "Panduan orang tua")
BERKAS = MappingProxyType(dict(RINGKASAN + (PANDUAN,)))


def _path(kode: str) -> Optional[Path]:
    """Path berkas untuk kode di allowlist; None untuk kode lain."""
    return next((FOLDER / (sah + ".pdf") for sah in BERKAS if sah == kode), None)


def _isi(kode: str, batas: int) -> Optional[bytes]:
    """Isi berkas (`batas` byte, -1 = semua) bila ada dan berawalan PDF."""
    path = _path(kode)
    if path is None:
        return None
    try:
        with path.open("rb") as berkas:
            isi = berkas.read(batas)
    except OSError:
        return None
    return isi if isi.startswith(AWALAN_PDF) else None


def ada(kode: str) -> bool:
    return _isi(kode, len(AWALAN_PDF)) is not None


def baca(kode: str) -> Optional[bytes]:
    return _isi(kode, -1)

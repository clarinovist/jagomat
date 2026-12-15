"""Berkas bukti transfer Paket Lomba: subfolder `lomba/` sendiri di folder bukti (alasan sama dengan `harian_langganan_berkas`)."""
from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import bukti_berkas

SUBFOLDER = "lomba"


def folder() -> Path:
    return bukti_berkas.direktori_bukti() / SUBFOLDER


def simpan(isi: bytes) -> str:
    return bukti_berkas.simpan_berkas(isi, folder())


def buka(nama) -> BinaryIO:
    return bukti_berkas.buka_berkas(nama, folder())


def hapus(nama) -> bool:
    return bukti_berkas.hapus_berkas(nama, folder())

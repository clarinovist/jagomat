"""Saran nama login saat nama yang diminta sudah dipakai (mockup Pintu Masuk, layar 2).

Murni dan deterministik: hanya dari isian form sendiri (nama login, nama lengkap, kelas), TANPA membaca
DB. Jadi saran tidak membocorkan nama mana yang terpakai dan tidak dijamin masih kosong; server tetap
memeriksa ulang saat form dikirim. Setiap saran lolos `admin_accounts.validasi_alias`.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional, Tuple

import admin_accounts

MAKS_SARAN = 2
PANJANG_ALIAS_MAKS = 40
_BUKAN_ALNUM = re.compile(r"[^a-z0-9]+")


def _ascii_kecil(teks: str) -> str:
    return unicodedata.normalize("NFKD", teks).encode("ascii", "ignore").decode("ascii").lower()


def _dari_nama_lengkap(nama_lengkap: str) -> str:
    kata = [k for k in _BUKAN_ALNUM.split(_ascii_kecil(nama_lengkap)) if k]
    return ".".join(kata)[:PANJANG_ALIAS_MAKS].strip(".")


def _sah(calon: str) -> bool:
    try:
        admin_accounts.validasi_alias(calon)
    except admin_accounts.KontrakTidakSah:
        return False
    return True


def saran(nama: str, nama_lengkap: str, kelas: Optional[int]) -> Tuple[str, ...]:
    """Paling banyak dua calon nama login yang sah dan berbeda dari `nama` (tanpa membedakan huruf besar)."""
    dasar = nama.strip() if type(nama) is str else ""
    calon = [_dari_nama_lengkap(nama_lengkap) if type(nama_lengkap) is str else ""]
    if type(kelas) is int and not isinstance(kelas, bool):
        calon.append((dasar[:PANJANG_ALIAS_MAKS - 1] + str(kelas)) if dasar else "")
    hasil = []
    for c in calon:
        if c and _sah(c) and c.lower() != dasar.lower() and c not in hasil:
            hasil.append(c)
    return tuple(hasil[:MAKS_SARAN])


def pesan_dengan_saran(pesan: str, nama: str, nama_lengkap: str, kelas: Optional[int]) -> str:
    """Pesan galat + kalimat saran bila ada; tanpa saran pesan dikembalikan apa adanya."""
    daftar = saran(nama, nama_lengkap, kelas)
    if not daftar:
        return pesan
    return "%s Coba %s." % (pesan, " atau ".join(daftar))

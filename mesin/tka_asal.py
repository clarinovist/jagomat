"""Penanda asal `untuk=tka`: keluarga yang mendaftar dari Tryout TKA diantar lagi ke bahan TKA sesudah PIN.

Penanda (query dan kolom form) serta kuki `jagomat_tka=1` hanya memilih tautan dan halaman tujuan dari daftar tetap.
Keduanya bukan izin, tidak disimpan ke DB, dan tidak pernah dipakai sebagai alamat. Kuki fungsional itu disimpan di
peramban yang dipakai mendaftar (hanya untuk jalur `/orang-tua`) supaya tautan bahan TKA tetap ada di sana. Selama TKA
tertutup keduanya diabaikan. Murni kecuali `tka_soal.terbuka()`.
"""
from __future__ import annotations

import urllib.parse
from typing import Optional

import tka_soal

PARAMETER = "untuk"
NILAI = "tka"
KUKI = "jagomat_tka"
NILAI_KUKI = "1"
JALUR_KUKI = "/orang-tua"
UMUR_KUKI_DETIK = 180 * 24 * 60 * 60  # 180 hari


def dari_jalur(path: str) -> bool:
    """Query `untuk` tepat satu dan bernilai "tka" (nilai lain atau ganda diabaikan), saat TKA terbuka."""
    query = urllib.parse.parse_qs(urllib.parse.urlparse(path).query, keep_blank_values=True)
    return query.get(PARAMETER) == [NILAI] and tka_soal.terbuka()


def dari_form(data: dict) -> bool:
    return data.get(PARAMETER) == NILAI and tka_soal.terbuka()


def isian_sah(data: dict) -> bool:
    """Kolom penanda tidak ada, atau persis "tka"; selain itu form ditolak."""
    return data.get(PARAMETER, NILAI) == NILAI


def header_kuki(https: bool) -> str:
    """Nilai header Set-Cookie pengingat "datang dari tryout TKA"; tanpa data pribadi atau id."""
    aman = "; Secure" if https else ""
    return f"{KUKI}={NILAI_KUKI}; Path={JALUR_KUKI}; Max-Age={UMUR_KUKI_DETIK}; HttpOnly; SameSite=Lax{aman}"


def dari_kuki(header: Optional[str]) -> bool:
    """Header Cookie memuat pengingat bernilai persis "1", saat TKA terbuka. Tidak pernah melempar."""
    pasangan = (potongan.strip().partition("=") for potongan in (header or "").split(";"))
    nilai = next((isi for nama, _sama, isi in pasangan if nama == KUKI), None)
    return nilai == NILAI_KUKI and tka_soal.terbuka()


def tandai(jalur: str) -> str:
    pemisah = "&" if "?" in jalur else "?"
    return f"{jalur}{pemisah}{PARAMETER}={NILAI}"


def bidang() -> str:
    return f'<input type="hidden" name="{PARAMETER}" value="{NILAI}">'

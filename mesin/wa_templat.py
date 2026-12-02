"""Templat pesan WhatsApp yang bisa diganti admin (Fase 3): tabel aditif append-only `wa_templat` di latihan.db.

Baris terbaru per momen yang berlaku; belum ada baris = templat bawaan di `wa_antrean.TEMPLAT`. Riwayat tidak pernah
diubah/dihapus (INSERT saja). Validasi: panjang 20-700 karakter, WAJIB memuat `{nama}` dan `{url}` (tautan orang tua
tidak boleh hilang dari pesan), dan hanya penanda `{nama}`, `{url}`, `{ke}` yang dikenal. Pengisian memakai ganti
teks biasa, BUKAN `str.format`, jadi isian admin tidak bisa mengakses atribut objek. Tanpa data anak.
"""
from __future__ import annotations

import re
from typing import Dict, Mapping

TABEL = "wa_templat"
PENANDA = ("{nama}", "{url}", "{ke}")
WAJIB = ("{nama}", "{url}")
PANJANG_MIN = 20
PANJANG_MAKS = 700
# Huruf kecil dan garis bawah (bukti_setuju, bukti_tolak, tawar_jam); diawali huruf; maks 20 sesuai CHECK DDL.
_POLA_MOMEN = re.compile(r"[a-z][a-z_]{0,19}")
DDL = (
    "CREATE TABLE IF NOT EXISTS wa_templat (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    momen TEXT NOT NULL CHECK(length(momen) BETWEEN 1 AND 20),\n"
    "    teks TEXT NOT NULL CHECK(length(teks) BETWEEN 20 AND 700),\n"
    "    dibuat TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL CHECK(length(oleh) BETWEEN 1 AND 64)\n"
    ")"
)


class TemplatTidakSah(ValueError):
    """Isian templat ditolak; pesan tetap (tanpa gema isian)."""


def ada(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def periksa(teks) -> str:
    """Teks templat yang sudah dirapikan (spasi tepi dibuang, baris baru CRLF -> LF), atau TemplatTidakSah."""
    if type(teks) is not str:
        raise TemplatTidakSah("Templat tidak sah.")
    bersih = teks.replace("\r\n", "\n").strip()
    if not PANJANG_MIN <= len(bersih) <= PANJANG_MAKS:
        raise TemplatTidakSah("Panjang templat harus 20 sampai 700 karakter.")
    if any(p not in bersih for p in WAJIB):
        raise TemplatTidakSah("Templat wajib memuat {nama} dan {url}.")
    sisa = bersih
    for p in PENANDA:
        sisa = sisa.replace(p, "")
    if "{" in sisa or "}" in sisa:
        raise TemplatTidakSah("Penanda yang boleh hanya {nama}, {url}, dan {ke}.")
    return bersih


def isi(templat: str, nilai: Mapping[str, str]) -> str:
    """Ganti penanda dengan nilai (ganti teks biasa, sekali jalan per penanda; nilai tidak ditafsirkan ulang)."""
    potongan = re.split(r"(\{nama\}|\{url\}|\{ke\})", templat)
    return "".join(str(nilai.get(p[1:-1], "")) if p in PENANDA else p for p in potongan)


def simpan(kon, momen: str, teks: str, oleh: str, kini: str, *, momen_sah) -> str:
    """Catat templat baru untuk satu momen (append-only). Momen/isian tidak sah = TemplatTidakSah tanpa tulis."""
    if type(momen) is not str or _POLA_MOMEN.fullmatch(momen) is None or momen not in momen_sah:
        raise TemplatTidakSah("Momen tidak dikenal.")
    if type(oleh) is not str or not 1 <= len(oleh) <= 64:
        raise TemplatTidakSah("Pelaku tidak sah.")
    bersih = periksa(teks)
    kon.execute(DDL)
    kon.execute("INSERT INTO wa_templat (momen, teks, dibuat, oleh) VALUES (?, ?, ?, ?)", (momen, bersih, kini, oleh))
    return bersih


def berlaku(kon, bawaan: Mapping[str, str]) -> Dict[str, str]:
    """`{momen: teks}`: templat tersimpan terbaru per momen; yang belum pernah diganti (atau rusak) = bawaan."""
    hasil = dict(bawaan)
    if not ada(kon):
        return hasil
    for momen, teks in kon.execute("SELECT w.momen, w.teks FROM wa_templat w JOIN (SELECT momen, MAX(id) AS id "
                                   "FROM wa_templat GROUP BY momen) t ON t.id = w.id"):
        if momen in hasil:
            try:
                hasil[momen] = periksa(teks)
            except TemplatTidakSah:
                pass
    return hasil

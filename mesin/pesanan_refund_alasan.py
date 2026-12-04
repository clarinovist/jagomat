"""Alasan refund tulis sendiri (K5b): normalisasi, tulis dalam transaksi refund, baca untuk admin.

Domain pesanan; tabel di namespace `refund_*` (`schema_refund`). Teks hanya untuk refund berkode `lainnya` dan hanya
tampil di halaman admin (detail order); tidak pernah ke orang tua/murid, WA, atau LLM.

Aturan:
* teks dirapatkan (spasi beruntun jadi satu, tepi dibuang), 3–200 karakter, tanpa karakter kontrol;
* ditolak bila memuat pola email atau nomor HP Indonesia (alasan refund bukan tempat data kontak);
* ditulis hanya dalam transaksi yang sama dengan catatan refund BARU; replay dengan teks sama = no-op, teks beda = konflik;
  refund lama tanpa teks tidak pernah diisi belakangan.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

import pesanan_dasar as d
import schema_refund as sr

KODE_TEKS = sr.KODE_TEKS
TEKS_MIN = sr.TEKS_MIN
TEKS_MAKS = sr.TEKS_MAKS

# Pola sama dengan `assistant_policy._EMAIL` (disalin agar domain pesanan tidak mengimpor modul asisten).
_EMAIL = re.compile(r"(?i)(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Nomor HP Indonesia: +62 / 62 / 0, lalu 8, lalu 7–12 digit lagi; spasi, titik, atau tanda hubung di antaranya.
_HP = re.compile(r"(?<!\d)(?:\+?62|0)[\s.-]*8(?:[\s.-]*\d){7,12}(?!\d)")


class AlasanTidakSah(d.PesananDataTidakSah):
    """Teks alasan refund tidak memenuhi aturan (panjang, karakter, atau memuat kontak)."""


def normalisasi(teks) -> str:
    """Teks alasan yang sudah dirapatkan; AlasanTidakSah bila tidak memenuhi aturan."""
    if not isinstance(teks, str):
        raise AlasanTidakSah("alasan wajib teks")
    rapat = " ".join(teks.split())
    if not TEKS_MIN <= len(rapat) <= TEKS_MAKS:
        raise AlasanTidakSah("panjang alasan tidak sah")
    if any(unicodedata.category(c).startswith("C") for c in rapat):
        raise AlasanTidakSah("alasan memuat karakter kontrol")
    if _EMAIL.search(rapat) or _HP.search(rapat):
        raise AlasanTidakSah("alasan memuat kontak")
    return rapat


def periksa(catatan_kode: str, keterangan) -> Optional[str]:
    """Teks ternormalisasi untuk `lainnya` (wajib), None untuk kode lain (keterangan wajib None)."""
    if catatan_kode == KODE_TEKS:
        return normalisasi(keterangan)
    if keterangan is not None:
        raise AlasanTidakSah("alasan tulis sendiri hanya untuk kode lainnya")
    return None


def pastikan_terpasang(kon) -> None:
    """Fail-closed: refund `lainnya` butuh tabel alasan; sebelum dimigrasikan ditolak tanpa menulis apa pun."""
    if not sr.terpasang(kon):
        raise d.PesananError("alasan refund belum dipasang")


def tulis(kon, operasi_id: str, order_id: str, teks: str, kini: str, refund_baru: bool) -> None:
    """Tulis teks di transaksi pemanggil, SETELAH baris refund. Replay: teks sama no-op, beda/hilang = konflik."""
    if refund_baru:
        kon.execute("INSERT INTO refund_alasan(operasi_id,order_id,teks,dibuat) VALUES(?,?,?,?)",
                    (operasi_id, order_id, teks, kini))
        return
    lama = kon.execute("SELECT teks FROM refund_alasan WHERE operasi_id=? AND order_id=?",
                       (operasi_id, order_id)).fetchone()
    if lama is None or lama[0] != teks:
        raise d.PesananKonflik("alasan refund berbeda dengan catatan sebelumnya")


def baca(kon, order_id: str) -> Optional[dict]:
    """{kode, teks} catatan refund order (teks None bila tidak ada/belum terpasang), atau None bila belum direfund."""
    baris = kon.execute("SELECT operasi_id,catatan_kode FROM pesanan_refund WHERE order_id=?", (order_id,)).fetchone()
    if baris is None and _ada_tabel(kon, "transfer_refund"):
        baris = kon.execute("SELECT operasi_id,catatan_kode FROM transfer_refund WHERE order_id=?",
                            (order_id,)).fetchone()
    if baris is None:
        return None
    teks = None
    if sr.terpasang(kon):
        ada = kon.execute("SELECT teks FROM refund_alasan WHERE operasi_id=? AND order_id=?",
                          (baris[0], order_id)).fetchone()
        teks = None if ada is None else ada[0]
    return {"kode": baris[1], "teks": teks}


def _ada_tabel(kon, nama: str) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None

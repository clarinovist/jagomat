"""Hitungan kunjungan halaman depan dan daftar per hari (WIB) dan sumber tautan, tanpa cookie, IP, atau UA tersimpan.

Dipanggil SESUDAH respons terkirim, jadi tidak pernah menunda atau mengubah halaman. User-Agent hanya dibaca untuk
melewati bot dan pratinjau tautan. Yang dihitung adalah kunjungan halaman, bukan orang.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from datetime import datetime, timezone

import pantauan_asal
import pantauan_dasar

_log = logging.getLogger(__name__)

HALAMAN_LANDING = "landing"
HALAMAN_DAFTAR = "daftar"
TIMEOUT_CATAT_DETIK = 0.2

# "bot" di akhir kata, kecuali ponsel CUBOT. Peramban dalam aplikasi (Instagram, FBAN/FBAV, TikTok) tidak cocok.
_POLA_BOT = re.compile(
    r"(?<!cu)bot\b|crawl|spider|preview|facebookexternalhit|whatsapp|curl|wget|python|headless|lighthouse"
    r"|inspectiontool|monitor|uptime|okhttp|go-http-client|java/",
    re.IGNORECASE)
_SQL_NAIK = """INSERT INTO kunjungan (tanggal, halaman, sumber, jumlah) VALUES (?, ?, ?, 1)
    ON CONFLICT (tanggal, halaman, sumber) DO UPDATE SET jumlah = jumlah + 1"""


def _sekarang_utc() -> datetime:
    return datetime.now(timezone.utc)


def _dilewati(metode: str, agen: str) -> bool:
    return metode == "HEAD" or not agen.strip() or bool(_POLA_BOT.search(agen))


def catat(penangan, halaman: str) -> None:
    """Naikkan hitungan satu kunjungan; galat penyimpanan ditelan dan hanya nama tipenya yang dicatat."""
    if _dilewati(penangan.command, penangan.headers.get("User-Agent") or ""):
        return
    sumber = pantauan_asal.sumber_dari_jalur(penangan.path)
    tanggal = (_sekarang_utc() + pantauan_dasar.SELISIH_WIB).date().isoformat()
    try:
        with pantauan_dasar.buka_tulis(timeout=TIMEOUT_CATAT_DETIK) as kon:
            kon.execute(_SQL_NAIK, (tanggal, halaman, sumber))
    except (pantauan_dasar.GalatPantauan, sqlite3.Error, OSError) as galat:
        _log.warning("kunjungan tidak tercatat: %s", type(galat).__name__)

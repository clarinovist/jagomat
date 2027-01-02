"""Asal pendaftaran orang tua: tujuan yang dipilih dan sumber tautan (`?dari=`), disimpan ke `pantauan.db`.

Keduanya hanya nilai allowlist `pantauan_dasar`, tidak pernah teks pengguna. Tidak masuk `PermintaanDaftar` atau saga
pendaftaran: gagal menyimpan tidak menggagalkan pendaftaran.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import urllib.parse
from dataclasses import dataclass
from typing import Optional

import pantauan_dasar

_log = logging.getLogger(__name__)

PARAMETER = "dari"
SUMBER_BAWAAN = "langsung"
SUMBER_LAIN = "lain"
TIMEOUT_SIMPAN_DETIK = 1.0
TIMEOUT_BACA_DETIK = 1.0

# Hanya jalur persis: sesudah jalur harus `?`, `#`, atau penutup kutip.
_POLA_TAUTAN = re.compile(
    rb'href="(/daftar|/cek-kemampuan|/paket-coba|/contoh-peta-kemampuan|/tka|/tka/tryout/1|/tka/bahasa/tryout/1)(\?[^"#]*)?(#[^"]*)?"')
_POLA_SUDAH_ADA = re.compile(rb"(\?|&|&amp;)" + PARAMETER.encode("ascii") + rb"=")
_SQL_SIMPAN = """INSERT INTO asal_daftar (id_akun, tujuan, sumber, dibuat) VALUES (?, ?, ?, ?)
    ON CONFLICT (id_akun) DO NOTHING"""
_SQL_SUMBER = "SELECT sumber FROM asal_daftar WHERE id_akun = ?"


@dataclass(frozen=True)
class Asal:
    """Pilihan asal satu pendaftaran; nilainya sudah lolos allowlist."""

    tujuan: Optional[str] = None
    sumber: str = SUMBER_BAWAAN


def normalisasi_sumber(nilai) -> str:
    """Kosong/tidak ada = langsung; kode tak dikenal = lain. Tidak pernah menolak."""
    if not isinstance(nilai, str) or not nilai.strip():
        return SUMBER_BAWAAN
    kode = nilai.strip().lower()
    return kode if kode in pantauan_dasar.SUMBER_SAH else SUMBER_LAIN


def tujuan_sah(nilai) -> Optional[str]:
    return nilai if nilai in pantauan_dasar.TUJUAN_SAH else None


def dari_form(data) -> Asal:
    return Asal(tujuan_sah(data.get("tujuan")), normalisasi_sumber(data.get(PARAMETER)))


def sumber_dari_jalur(jalur: str) -> str:
    """Sumber dari query jalur permintaan (`/daftar?dari=ig`)."""
    query = urllib.parse.parse_qs(urllib.parse.urlparse(jalur).query)
    return normalisasi_sumber(query.get(PARAMETER, [""])[0])


def teruskan_sumber(isi: bytes, sumber: str) -> bytes:
    """Salinan `isi` dengan `dari=<sumber>` pada tautan funnel dan daftar; sumber langsung = tidak diubah.

    `sumber` harus sudah dinormalisasi (`normalisasi_sumber`).
    """
    if sumber == SUMBER_BAWAAN:
        return isi
    tambahan = ("%s=%s" % (PARAMETER, sumber)).encode("ascii")

    def _ganti(cocok) -> bytes:
        jalur, query, jangkar = cocok.group(1), cocok.group(2) or b"", cocok.group(3) or b""
        if _POLA_SUDAH_ADA.search(query):
            return cocok.group(0)
        pemisah = b"&amp;" if len(query) > 1 else b""
        baru = (query or b"?") + pemisah + tambahan
        return b'href="' + jalur + baru + jangkar + b'"'

    return _POLA_TAUTAN.sub(_ganti, isi)


def simpan(id_akun: str, tujuan: Optional[str], sumber: str, waktu_utc: str) -> bool:
    """Catat sekali per akun. False bila sudah ada atau gagal; galat penyimpanan tidak diteruskan.

    Nilai di luar allowlist ditolak CHECK tabel (bukan diabaikan diam-diam) dan tercatat di log.
    """
    try:
        with pantauan_dasar.buka_tulis(timeout=TIMEOUT_SIMPAN_DETIK) as kon:
            return kon.execute(_SQL_SIMPAN, (id_akun, tujuan, sumber, waktu_utc)).rowcount == 1
    except (pantauan_dasar.GalatPantauan, sqlite3.Error, OSError) as galat:
        _log.warning("asal pendaftaran tidak tersimpan: %s", type(galat).__name__)
        return False


def sumber_akun(id_akun: str) -> Optional[str]:
    """Sumber pendaftaran yang tercatat untuk satu akun. Baca-saja, tidak membuat berkas.

    None bila tidak tercatat, DB belum ada, atau tak terbaca (dicatat tanpa id akun).
    """
    try:
        with pantauan_dasar.buka_baca(timeout=TIMEOUT_BACA_DETIK) as kon:
            baris = None if kon is None else kon.execute(_SQL_SUMBER, (id_akun,)).fetchone()
    except (pantauan_dasar.GalatPantauan, sqlite3.Error, OSError) as err:
        _log.warning("asal pendaftaran tidak terbaca: %s", type(err).__name__)
        return None
    return None if baris is None else baris[0]

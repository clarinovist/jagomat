"""Momen yang layak dikabarkan lewat email, DITURUNKAN (baca saja) dari ledger yang sudah ada.

Sumber pembayaran dan masa paket ada di `surel_ortu_momen_bayar`; sumber jadwal dan catatan les memakai pembaca antrean
WhatsApp (`wa_antrean`) supaya aturannya satu. Satu sumber yang rusak hanya mencatat jenis galatnya dan tidak mematikan
yang lain. Anak tanpa wali (akun orang tua) dilewati.

Momen paket les, Peta, pengganti, guru baru, dan kelompok dibaca dari `admin-control.db` yang dibuka lewat
`jadwal_store`: bila kelas atau jadwal belum dipasang di sana, momen-momen itu (termasuk tagihan Peta) tidak ada.
"""
from __future__ import annotations

import logging
import sqlite3
from functools import partial
from pathlib import Path
from types import MappingProxyType
from typing import List, Optional, Tuple

import admin_store
import admin_store_core
import akun_ortu_store as ortu
import database
import jadwal_store
import surel_ortu_dasar as dasar
import surel_ortu_momen_bayar as bayar
import wa_antrean
from surel_ortu_dasar import Momen, geser, ke_baku

_log = logging.getLogger(__name__)


def _dari_wa(jenis: str, butir) -> Momen:
    data = {"ke": int(butir["ke"])} if butir.get("ke") is not None else {}
    return Momen(butir["kunci"], jenis, dasar.PRODUK_KELAS, int(butir["siswa_id"]), butir["waktu"],
                 MappingProxyType(data))


def _pengganti(kon, kini: str) -> List[Momen]:
    """Hanya guru pengganti; jadwal ulang tidak dikabarkan lewat email."""
    return [_dari_wa(dasar.JENIS_PENGGANTI, b) for b in wa_antrean._momen_izin(kon, kini)
            if b["momen"] == wa_antrean.GANTI]


def _guru_baru(kon, kini: str) -> List[Momen]:
    return [_dari_wa(dasar.JENIS_GURU_BARU, b) for b in wa_antrean._momen_guru_baru(kon, kini)]


def _kelompok(kon, kini: str) -> List[Momen]:
    return [_dari_wa(dasar.JENIS_KELOMPOK, b) for b in wa_antrean._momen_kelompok(kon, kini)]


def _catatan(kini: str) -> List[Momen]:
    return [_dari_wa(dasar.JENIS_CATATAN, b) for b in wa_antrean._momen_catatan(kini)]


_SUMBER_BELAJAR = (bayar.harian_tagihan, bayar.harian_bukti, bayar.harian_habis, bayar.lomba_tagihan,
                   bayar.lomba_bukti)
_SUMBER_ADMIN = (bayar.kelas_tagihan, bayar.kelas_bukti, bayar.kelas_habis, bayar.peta_tagihan, bayar.peta_bukti,
                 _pengganti, _guru_baru, _kelompok)


def _sumber(kon_belajar, kon_admin) -> list:
    """(nama, pembaca `(kini) -> momen`) yang bisa dijalankan dengan koneksi yang ada."""
    daftar = [(f.__name__, partial(f, kon_belajar)) for f in _SUMBER_BELAJAR] + [("catatan", _catatan)]
    if kon_admin is not None:
        daftar += [(f.__name__, partial(f, kon_admin)) for f in _SUMBER_ADMIN]
    return daftar


def _aman(nama: str, pembaca, kini: str) -> List[Momen]:
    try:
        return list(pembaca(kini))
    except Exception as galat:  # noqa: BLE001 - satu sumber rusak tidak boleh mematikan yang lain
        _log.warning("sumber momen %s tidak terbaca: %s", nama, type(galat).__name__)
        return []


def momen(kon_belajar, kon_admin: Optional[sqlite3.Connection], kini) -> Tuple[Momen, ...]:
    """Momen dalam `JENDELA_HARI` terakhir untuk anak yang punya wali. Hanya membaca."""
    waktu = ke_baku(kini)
    sejak = geser(waktu, hari=-bayar.JENDELA_HARI)
    calon = [m for nama, pembaca in _sumber(kon_belajar, kon_admin) for m in _aman(nama, pembaca, waktu)
             if sejak <= m.waktu <= waktu]
    if not bayar.ada_tabel(kon_belajar, "wali_anak"):
        return ()
    return tuple(m for m in calon if ortu.wali_dari(kon_belajar, m.siswa_id) is not None)


def _momen_dengan_admin(kon_belajar, kini: str) -> Tuple[Momen, ...]:
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon_admin:
            return momen(kon_belajar, kon_admin, kini)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError):
        return momen(kon_belajar, None, kini)


def momen_berakun(kini) -> Tuple[Tuple[str, Momen], ...]:
    """(id akun orang tua, momen) dari DB aplikasi yang berjalan."""
    if not Path(database.BAWAAN).exists():
        return ()
    waktu = ke_baku(kini)
    with database.buka() as kon:
        return tuple((ortu.wali_dari(kon, m.siswa_id), m) for m in _momen_dengan_admin(kon, waktu))

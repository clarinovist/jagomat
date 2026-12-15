"""Deteksi nominal transfer kembar lintas produk untuk spanduk verifikasi admin (baca-saja, gagal-aman).

Empat alokator kode unik (harian, kelas, Peta, Paket Lomba) sengaja tidak saling melihat saat mengalokasi, jadi nominal sebuah
tagihan bisa sama dengan tagihan produk lain yang masih dipegang. Spanduk ini memperingatkan admin SEBELUM menyetujui:
salah cocok bukti transfer adalah risiko manual, bukan pemindahan dana otomatis.

Predikat "dipegang" (terbuka atau lunas dalam `HARI_TAHAN_KODE_LUNAS` hari) DIPAKAI ULANG dari store masing-masing,
bukan disalin: salinan SQL akan menyimpang diam-diam dan membuat peringatan ini bohong.

Gagal baca satu sumber = sumber itu dianggap tidak bertabrakan + log; ini hanya petunjuk tampilan, bukan penjaga
uang. Penjaga sesungguhnya: validasi harga kembar saat penyimpanan (`harga_validasi`).
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Optional

import admin_store
import database

_log = logging.getLogger(__name__)
JENIS = ("harian", "kelas", "peta", "lomba")
BATAS_DETIK = 2


def _buka_baca(path: Path) -> sqlite3.Connection:
    kon = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=BATAS_DETIK)
    kon.row_factory = sqlite3.Row
    kon.execute("PRAGMA query_only = ON")
    return kon


def _dipegang(jenis: str, path_latihan: Path, path_admin: Path, kini: str) -> set:
    """Nominal yang masih dipegang produk `jenis`; predikat diambil dari modul pemiliknya."""
    if jenis == "harian":
        import harian_langganan_store as store
        with closing(_buka_baca(path_latihan)) as kon:
            return store._nominal_dipegang(kon, kini)
    if jenis == "kelas":
        import kelas_status
        with closing(_buka_baca(path_admin)) as kon:
            return kelas_status.nominal_dipegang(kon, kini)
    if jenis == "lomba":
        import lomba_paket_beli
        with closing(_buka_baca(path_latihan)) as kon:
            return set(lomba_paket_beli.nominal_dipegang(kon, kini))
    import pesanan_transfer
    with closing(_buka_baca(path_admin)) as kon:
        return pesanan_transfer._nominal_dipegang(kon, kini)


def lain(jenis: str, nominal, kini: str, *, path_latihan: Optional[Path] = None,
         path_admin: Optional[Path] = None) -> bool:
    """True bila nominal yang sama masih dipegang produk LAIN (selain `jenis`).

    `jenis` = "harian" | "kelas" | "peta" | "lomba". Nominal tak sah atau sumber tak terbaca = False (spanduk hanya petunjuk).
    """
    if jenis not in JENIS or type(nominal) is not int or nominal < 1:
        return False
    latihan = database.BAWAAN if path_latihan is None else path_latihan
    admin = admin_store.BAWAAN if path_admin is None else path_admin
    for sumber in JENIS:
        if sumber == jenis:
            continue
        try:
            if nominal in _dipegang(sumber, latihan, admin, kini):
                return True
        except (sqlite3.Error, OSError) as galat:
            _log.warning("nominal kembar: %s tidak terbaca (%s)", sumber, type(galat).__name__)
    return False

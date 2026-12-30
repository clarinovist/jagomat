"""Sapuan alamat email orang tua: retensi 365 hari sejak aktivitas terakhir dan akun yang sudah tidak ada.

Jaring pengaman seperti `kontak_sapuan`: jalur hapus akun sudah menghapus sinkron (`surel_ortu_alamat.hapus`).
Fail-safe: daftar akun hidup kosong atau tidak terbaca = tidak ada yang dihapus; yatim lebih dari batas aman =
seluruh putaran dibatalkan dengan WARNING agregat (tanpa id atau alamat).
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import auth
import kontak_akun
import kontak_sapuan
from surel_ortu_alamat import buang
from surel_ortu_dasar import FORMAT_WAKTU, ada_berkas, buka_tulis, geser, ke_baku, path_db, transaksi

_log = logging.getLogger(__name__)
_BATAS = (kontak_sapuan.BATAS_YATIM_BARIS, kontak_sapuan.BATAS_YATIM_PERSEN, kontak_sapuan.BATAS_YATIM_BAWAH)

# Hanya optimasi jadwal per proses; restart menyapu lagi (aman, idempoten).
_terakhir: dict = {}


def _akun_hidup(path_auth) -> frozenset:
    return frozenset(a["id_akun"] for a in auth.muat_akun(Path(path_auth))
                     if auth.id_akun_sah(a.get("id_akun")))


def _kedaluwarsa(kon, waktu: str) -> list:
    batas = geser(waktu, hari=-kontak_akun.RETENSI_HARI)
    return [b[0] for b in kon.execute("SELECT id_akun FROM alamat WHERE aktivitas_terakhir < ?", (batas,))]


def _yatim(kon, hidup: frozenset, waktu: str) -> list:
    """Akun tidak hidup dan barisnya lebih tua dari tenggang (melindungi pendaftaran yang sedang berjalan)."""
    batas = geser(waktu, menit=-(kontak_sapuan.TENGGANG_YATIM_DETIK // 60))
    return [b[0] for b in kon.execute("SELECT id_akun FROM alamat WHERE diperbarui <= ?", (batas,))
            if b[0] not in hidup]


def sapu(kon, hidup: frozenset, waktu: str) -> dict:
    """Satu sapuan di transaksi pemanggil; hasil agregat saja. `SapuanDitahan` bila yatim melebihi batas."""
    kontak_akun._periksa_akun_hidup(hidup)
    lama = _kedaluwarsa(kon, waktu)
    for id_akun in lama:
        buang(kon, id_akun)
    total = kon.execute("SELECT COUNT(*) FROM alamat").fetchone()[0]
    yatim = _yatim(kon, hidup, waktu)
    if kontak_akun._batas_yatim_terlampaui(len(yatim), total, _BATAS):
        raise kontak_akun.SapuanDitahan(len(yatim), total)
    for id_akun in yatim:
        buang(kon, id_akun)
    return {"kedaluwarsa": len(lama), "yatim": len(yatim)}


def _belum_waktunya(kunci: str, waktu: str) -> bool:
    terakhir = _terakhir.get(kunci)
    if terakhir is None:
        return False
    selisih = (datetime.strptime(waktu, FORMAT_WAKTU) - datetime.strptime(terakhir, FORMAT_WAKTU)).total_seconds()
    return 0 <= selisih < kontak_sapuan.INTERVAL_SAPUAN_DETIK


def sapu_terjadwal(kini, *, path=None, path_auth=None) -> Optional[dict]:
    """Sapuan ber-throttle 6 jam; None bila dilewati (belum waktunya, DB belum ada, atau ditahan)."""
    waktu = ke_baku(kini)
    kunci = str(path_db(path))
    if _belum_waktunya(kunci, waktu) or not ada_berkas(path):
        return None
    # Dicatat sebelum mencoba: galat tidak boleh membuat percobaan berulang tiap putaran.
    _terakhir[kunci] = waktu
    try:
        with buka_tulis(path) as kon, transaksi(kon):
            # Daftar akun dibaca setelah kunci tulis dipegang: mempersempit race dengan pendaftaran.
            return sapu(kon, _akun_hidup(path_auth or auth.BERKAS_SANDI), waktu)
    except kontak_akun.SapuanDitahan as galat:
        _log.warning("sapuan email orang tua ditahan: %d yatim dari %d baris melebihi batas aman",
                     galat.yatim, galat.total)
        return None

"""Sapuan kontak WhatsApp terjadwal (retensi dan yatim), dipanggil pemeliharaan admin.

Jaring pengaman: jalur hapus akun/anak sudah menghapus kontak sinkron. Sapuan ini
menangkap sisa (galat di tengah, akun dihapus lewat jalur lama) dan kedaluwarsa 365 hari.
Fail-safe: daftar akun hidup tidak terbaca atau kosong = tidak ada yang dihapus; yatim
lebih dari batas aman = seluruh putaran dilewati dengan WARNING agregat (tanpa id/nomor).
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import auth
import kontak_akun

LOG = logging.getLogger(__name__)

INTERVAL_SAPUAN_DETIK = 6 * 3600
TENGGANG_YATIM_DETIK = 24 * 3600
BATAS_YATIM_BARIS = 25
BATAS_YATIM_PERSEN = 20
BATAS_YATIM_BAWAH = 3  # di bawah ini yatim tetap disapu walau persentasenya besar (tabel kecil)
_TIMEOUT_DB_DETIK = 5.0
_BATAS = (BATAS_YATIM_BARIS, BATAS_YATIM_PERSEN, BATAS_YATIM_BAWAH)

# Hanya optimasi jadwal per proses; restart menyapu lagi (aman, idempoten).
_terakhir: dict = {}


def _akun_hidup(path_auth) -> frozenset:
    """id_akun kanonik semua akun di sandi.json; himpunan kosong bila tidak ada."""
    return frozenset(
        a["id_akun"] for a in auth.muat_akun(Path(path_auth))
        if auth.id_akun_sah(a.get("id_akun"))
    )


def _waktu_iso(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def sapu_terjadwal(path_db, path_auth, *, sekarang: int):
    """Satu putaran sapuan. Mengembalikan hasil agregat, atau None bila dilewati.

    Dilewati: belum waktunya (throttle), DB/tabel belum ada, atau batas yatim
    terlampaui (WARNING). Galat baca daftar akun merambat ke pemanggil.
    """
    kunci = str(Path(path_db))
    terakhir = _terakhir.get(kunci)
    if terakhir is not None and 0 <= sekarang - terakhir < INTERVAL_SAPUAN_DETIK:
        return None
    # Dicatat sebelum mencoba: berkas akun hilang/kosong atau DB terkunci tidak boleh membuat
    # percobaan (dan kunci tulis DB) berulang tiap putaran 60 detik.
    _terakhir[kunci] = sekarang
    kon = sqlite3.connect(Path(path_db).resolve().as_uri() + "?mode=rw", uri=True, timeout=_TIMEOUT_DB_DETIK)
    try:
        kon.execute("BEGIN IMMEDIATE")
        if not kontak_akun._tabel_kontak_ada(kon):
            kon.rollback()
            return None
        # Daftar akun dibaca setelah kunci tulis DB dipegang: mempersempit jendela
        # race dengan registrasi; sisanya ditutup tenggang yatim.
        hidup = _akun_hidup(path_auth)
        try:
            hasil = kontak_akun.sapu_kontak(
                kon, hidup, _waktu_iso(sekarang),
                tenggang_yatim_detik=TENGGANG_YATIM_DETIK, batas_yatim=_BATAS,
            )
        except kontak_akun.SapuanDitahan as galat:
            kon.rollback()
            LOG.warning("Sapuan kontak ditahan: %d yatim dari %d baris melebihi batas aman.",
                        galat.yatim, galat.total)
            return None
        kon.commit()
    except Exception:
        if kon.in_transaction:
            kon.rollback()
        raise
    finally:
        kon.close()
    return hasil

"""Pemeliharaan bounded untuk audit admin dan draft batch transient."""

from dataclasses import dataclass
import sqlite3
import sys

import admin_bulk
import admin_store


@dataclass(frozen=True)
class HasilPemeliharaan:
    audit_dihapus: int
    draft_dihapus: int


def _kirim_surel() -> None:
    """Satu putaran email orang tua di thread sendiri; galat apa pun tidak menggagalkan pemeliharaan."""
    try:
        import surel_ortu_kirim
        surel_ortu_kirim.jalankan_latar()
    except Exception as galat:  # noqa: BLE001 - email tidak boleh menggagalkan pemeliharaan
        print("Email orang tua tertunda: %s" % type(galat).__name__, file=sys.stderr)


def jalankan(
    path_admin,
    path_transient,
    *,
    sekarang=None,
    batas_audit=500,
    batas_batch=100,
    path_kontak_db=None,
    path_auth_kontak=None,
) -> HasilPemeliharaan:
    """Purge sekali secara bounded; lifecycle/thread tetap milik caller.

    Sapuan kontak WhatsApp (retensi + yatim) hanya berjalan bila `path_kontak_db` dan
    `path_auth_kontak` diberikan eksplisit (server); pemanggil lain tidak menyentuh DB aplikasi.
    Putaran email orang tua dipicu di cabang yang sama.
    """
    audit = admin_store.purge_audit(
        path_admin, sekarang=sekarang, batas_baris=batas_audit
    )
    draft = admin_bulk.purge_draft(
        path_transient, sekarang=sekarang, batas_batch=batas_batch
    )
    import time
    import product_analytics_store
    kini = int(time.time()) if sekarang is None else sekarang
    product_analytics_store.retensi(path_admin, sekarang=kini)
    import sensor_store
    sensor_store.retensi(path_admin, sekarang=kini)
    import sensor_cleanup
    import database
    import auth
    import assistant_schema
    try:
        sensor_cleanup.bersihkan(path_admin, database.BAWAAN, assistant_schema.BAWAAN,
                                  auth.BERKAS_SANDI, sekarang=kini)
    except (OSError, ValueError, RuntimeError, sqlite3.Error):
        sensor_store.gangguan()
    if path_kontak_db is not None and path_auth_kontak is not None:
        import kontak_sapuan
        try:
            kontak_sapuan.sapu_terjadwal(path_kontak_db, path_auth_kontak, sekarang=kini)
        except (OSError, ValueError, RuntimeError, sqlite3.Error):
            # Tanpa rincian galat: path/isi tidak ikut ke log.
            print("Sapuan kontak tertunda; akan dicoba pada putaran berikutnya.", file=sys.stderr)
        _kirim_surel()
    return HasilPemeliharaan(audit, draft)

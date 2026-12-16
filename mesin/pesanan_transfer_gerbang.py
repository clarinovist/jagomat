"""Gerbang transfer rekening Paket Coba: terpisah dari gerbang Midtrans/QRIS, fail-closed.

Terbuka HANYA bila keempatnya terpenuhi:

1. env `PESANAN_TRANSFER_AKTIF` bernilai tepat "1" (tanpa trim: " 1", "true", "01" tetap tutup),
   dibaca hanya di sini lewat `transfer_aktif()`;
2. `funnel_flag.funnel_aktif()` True;
3. runtime produksi atau izin server khusus transfer manual dengan kedua ledger siap;
4. rekening tujuan sudah diisi admin (`pesanan_rekening.baca_publik()` tidak None).

Sakelar/tahap pembayaran Midtrans TIDAK dibaca: membuka transfer tidak membuka QRIS, dan
menutup QRIS tidak menutup transfer. Galat apa pun = tertutup. Bawaan tertutup.
"""
from __future__ import annotations

import os
from typing import Optional

import feature_switch
import funnel_flag
import pesanan_rekening

NAMA_SAKELAR = "PESANAN_TRANSFER_AKTIF"
_NILAI_AKTIF = "1"


def dari_env() -> bool:
    return os.environ.get(NAMA_SAKELAR) == _NILAI_AKTIF


def transfer_aktif() -> bool:
    """DB sakelar (admin) menang; env `PESANAN_TRANSFER_AKTIF` persis "1"
    hanya fallback bila DB/baris belum ada."""
    return feature_switch.aktif(NAMA_SAKELAR, dari_env)


def merchant_transfer(runtime) -> Optional[str]:
    """Identitas internal khusus transfer tanpa kredensial penyedia. Tidak membuka QRIS."""
    if runtime is not None:
        return runtime.config.merchant
    if os.environ.get("OSN_TRANSFER_PRODUKSI") != "1":
        return None
    import admin_store
    import pesanan_transfer
    import sqlite3
    import admin_store_core
    try:
        with pesanan_transfer.buka(admin_store.BAWAAN):
            return "transfer_manual"
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError):
        return None


def rekening_bila_terbuka(runtime) -> Optional[pesanan_rekening.RekeningPublik]:
    """Rekening publik bila gerbang transfer terbuka; selain itu None (fail-closed)."""
    try:
        if not transfer_aktif() or not funnel_flag.funnel_aktif() or runtime is None:
            return None
        return pesanan_rekening.baca_publik()
    except Exception:
        return None

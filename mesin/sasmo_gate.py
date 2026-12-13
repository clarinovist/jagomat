"""Gerbang bank Simulasi SASMO: sakelar admin `OSN_LOMBA_SASMO`, env hanya fallback.

Modul kecil sengaja: hanya mengimpor `feature_switch`, jadi `sakelar_registry` bisa memakainya tanpa menarik
katalog lomba. Urutan baca (lihat `feature_switch.aktif`): baris DB sakelar menang; berkas DB atau barisnya belum ada
-> env `OSN_LOMBA_SASMO` (bawaan mati; hanya nilai persis "1" setelah strip yang menyalakan, nilai lain mati, sama
seperti sebelum sakelar ini masuk halaman admin); DB rusak atau skema tak dikenal -> mati tanpa menyentuh env.
Keputusan Pemilik 14 Des 2026: SASMO dinyalakan dari halaman sakelar admin.
"""
from __future__ import annotations

import os

import feature_switch

NAMA_SAKELAR = "OSN_LOMBA_SASMO"


def dari_env() -> bool:
    """Nilai env saja: fallback sakelar dan nilai awal (seed) halaman admin."""
    return os.environ.get(NAMA_SAKELAR, "").strip() == "1"


def aktif() -> bool:
    return feature_switch.aktif(NAMA_SAKELAR, dari_env)

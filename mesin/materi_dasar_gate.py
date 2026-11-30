"""Gerbang materi dasar (tingkat P1 dan P2): sakelar admin `OSN_MATERI_DASAR`, env hanya fallback.

Modul kecil sengaja: hanya mengimpor `feature_switch`, jadi `sakelar_registry` dan `question_context` bisa
memakainya tanpa menarik seluruh registri topik. Urutan baca (lihat `feature_switch.aktif`): baris DB sakelar
menang; berkas DB atau barisnya belum ada -> env `OSN_MATERI_DASAR` (bawaan mati; hanya "0" dan "1" yang sah,
nilai lain ValueError); DB rusak atau skema tak dikenal -> mati tanpa menyentuh env.
"""
from __future__ import annotations

import os

import feature_switch

NAMA_SAKELAR = "OSN_MATERI_DASAR"
BAWAAN = "0"


def dari_env() -> bool:
    """Nilai env saja: fallback sakelar dan nilai awal (seed) halaman admin."""
    nilai = os.environ.get(NAMA_SAKELAR, BAWAAN).strip()
    if nilai not in ("0", "1"):
        raise ValueError(f"{NAMA_SAKELAR} hanya menerima 0 atau 1")
    return nilai == "1"


def aktif() -> bool:
    return feature_switch.aktif(NAMA_SAKELAR, dari_env)

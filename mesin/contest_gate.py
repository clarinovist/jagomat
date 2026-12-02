"""Gerbang fitur Latihan Lomba: sakelar admin `OSN_LOMBA` (env hanya fallback).

Sakelar ini saklar INDUK: Mode Lomba baru tampil untuk satu anak bila sakelar hidup DAN Guru sudah
mengaktifkannya untuk anak itu (`aktif_untuk`, baris `lomba_penugasan` dengan `aktif=1`; tanpa baris = mati).
Event yang ditugaskan (`lomba_event.status`) juga harus `aktif`; draf, arsip, atau event yang tidak terbaca = mati
untuk anak itu (404 identik, tanpa efek samping).

Urutan (lihat `feature_switch.aktif`): baris DB sakelar menang; berkas DB atau barisnya belum ada ->
env `OSN_LOMBA` (bawaan mati; hanya nilai persis "1" menyalakan); DB rusak atau skema tak dikenal ->
mati tanpa menyentuh env. Saat mati, semua rute `/murid/lomba/...` dan `/anak/<id>/lomba` tidak dikenali
(404 yang identik dengan jalur lain yang tidak ada).
"""
from __future__ import annotations

import os
import sqlite3
from typing import Optional

import contest_assignment_store
import contest_event
import feature_switch

NAMA_SAKELAR = "OSN_LOMBA"
ENV_LOMBA = NAMA_SAKELAR


def dari_env() -> bool:
    """Nilai env saja: fallback sakelar dan nilai awal (seed) halaman admin."""
    return os.environ.get(ENV_LOMBA, "0").strip() == "1"


def aktif() -> bool:
    return feature_switch.aktif(NAMA_SAKELAR, dari_env)


def _event_penugasan_aktif(kon, siswa_id: int) -> Optional[str]:
    """`paket_id` (id event) penugasan anak bila aktif; None bila tidak. Tabel tak ada -> None (fail-closed)."""
    try:
        penugasan = contest_assignment_store.ambil(kon, siswa_id)
    except sqlite3.OperationalError as galat:
        if "no such table" in str(galat):
            return None
        raise
    return penugasan.paket_id if penugasan is not None and penugasan.aktif else None


def penugasan_aktif(kon, siswa_id: int) -> bool:
    """Guru mengaktifkan Mode Lomba untuk anak ini (tidak menilai status event). Fail-closed: tanpa baris -> False."""
    return _event_penugasan_aktif(kon, siswa_id) is not None


def aktif_untuk(kon, siswa_id: int) -> bool:
    """Sakelar induk hidup, penugasan anak aktif, DAN event penugasan berstatus 'aktif'; gerbang tunggal sisi murid.

    Event arsip/draf, event yang tidak terbaca, atau galat baca -> False (404 yang sama dengan jalur tak dikenal).
    """
    if not aktif():
        return False
    paket_id = _event_penugasan_aktif(kon, siswa_id)
    return paket_id is not None and contest_event.aktif(kon, paket_id)

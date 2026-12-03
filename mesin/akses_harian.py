"""Kontrak akses Latihan Harian: sakelar admin `LATIHAN_HARIAN` dan siapa yang boleh berlatih tanpa batas.

Sakelar `LATIHAN_HARIAN` (bawaan mati; baris DB sakelar menang, env `LATIHAN_HARIAN=1` hanya fallback).
Urutan aturan `akses()`:
1. langganan aktif (kait `_langganan_aktif`, diisi F5) -> tanpa batas, sumber `langganan`;
2. murid les: anak dipegang guru ANGGOTA lembaga antrean (`OSN_LEMBAGA_ANTREAN`) -> tanpa batas, sumber `les`.
   Pemilik lembaga (koordinator) sendiri bukan murid les; lembaga antrean tak terkonfigurasi -> bukan les;
3. order paket kelas LUNAS (status AKTIF, keputusan Pemilik D2) milik anak ini di DB admin, walau belum ditempatkan
   ke guru -> tanpa batas, sumber `paket`. Hanya bila sakelar `PAKET_BELAJAR` hidup; galat baca = bukan paket;
4. selain itu -> sumber `gratis`, dibatasi `BATAS_GRATIS_PER_HARI` sesi DIKERJAKAN per hari (WIB; dimulai atau dijawab hari itu; ditegakkan pemanggil).
"""
from __future__ import annotations

from dataclasses import dataclass
import logging
import os
import sqlite3
from typing import Optional

import admin_store
import admin_store_core
import daftar_anak_gate
import feature_switch
import harian_langganan_akses
import jadwal_anak_baca
import jadwal_store
import paket_belajar_gate

NAMA_SAKELAR = "LATIHAN_HARIAN"
BATAS_GRATIS_PER_HARI = 1
SUMBER_LANGGANAN = "langganan"
SUMBER_LES = "les"
SUMBER_GRATIS = "gratis"
SUMBER_PAKET = "paket"
GALAT_BACA_PAKET = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)
_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Akses:
    tanpa_batas: bool
    sumber: str
    berakhir: Optional[str] = None


def dari_env() -> bool:
    """Nilai env saja: fallback sakelar dan nilai awal (seed) halaman admin."""
    return os.environ.get(NAMA_SAKELAR, "0").strip() == "1"


def aktif() -> bool:
    return feature_switch.aktif(NAMA_SAKELAR, dari_env)


def _langganan_aktif(kon: sqlite3.Connection, siswa_id: int, kini) -> Optional[str]:
    """Tanggal berakhir langganan yang masih aktif pada `kini`, atau None (tabel `harian_akses` absen = None, bukan galat).

    Diisi F5 (`harian_langganan_akses`): hak tanpa batas hanya dari langganan yang disetujui admin.
    """
    return harian_langganan_akses.berakhir_aktif(kon, siswa_id, kini)


def _murid_les(kon: sqlite3.Connection, siswa_id: int) -> bool:
    lembaga_id = daftar_anak_gate.id_lembaga_antrean()
    if lembaga_id is None:
        return False
    baris = kon.execute(
        "SELECT 1 FROM siswa s JOIN anggota_lembaga a ON a.guru = s.pemilik "
        "JOIN lembaga l ON l.id = a.lembaga_id "
        "WHERE s.id = ? AND a.lembaga_id = ? AND s.pemilik <> l.pemilik",
        (siswa_id, lembaga_id)).fetchone()
    return baris is not None


def _paket_lunas(siswa_id: int, kini) -> bool:
    """Anak punya order paket kelas LUNAS di DB admin (`jadwal_anak_baca.ada_order_aktif_siswa`); fail-closed.

    Sakelar `PAKET_BELAJAR` mati -> False tanpa membuka DB admin. Galat baca (DB admin belum siap, rusak, atau tak
    terbaca) -> False, dicatat dengan nama tipe galat saja (tanpa berkas atau data), supaya Latihan Harian tidak rusak.
    """
    if not paket_belajar_gate.aktif():
        return False
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon_admin:
            return jadwal_anak_baca.ada_order_aktif_siswa(kon_admin, siswa_id, kini)
    except GALAT_BACA_PAKET as galat:
        _log.warning("status paket anak tidak terbaca: %s", type(galat).__name__)
        return False


def akses(kon: sqlite3.Connection, siswa_id: int, kini) -> Akses:
    berakhir = _langganan_aktif(kon, siswa_id, kini)
    if berakhir is not None:
        return Akses(True, SUMBER_LANGGANAN, berakhir)
    if _murid_les(kon, siswa_id):
        return Akses(True, SUMBER_LES, None)
    if _paket_lunas(siswa_id, kini):
        return Akses(True, SUMBER_PAKET, None)
    return Akses(False, SUMBER_GRATIS, None)

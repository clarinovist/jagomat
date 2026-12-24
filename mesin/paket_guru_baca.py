"""Pembaca bersama guru dan kelompok satu paket (Fase 1): nama guru, nama kelompok Mini, dan jumlah anggota.

Dipakai Laporan Perkembangan (LPK-3) serta kartu les halaman orang tua dan Ruang Anak. Baca-saja ke DB jadwal; galat
apa pun = tanpa data (None/0), halaman tetap tampil. Jumlah anggota hanya angka: nama anak lain tidak pernah dibaca
atau dikembalikan.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Optional

import admin_store
import admin_store_core
import jadwal_store
import kelas_alur_baca

_log = logging.getLogger(__name__)
GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)
_SQL_PENEMPATAN = """SELECT COALESCE(k.guru_id, p.guru_id) AS guru_id, p.kelompok_id AS kelompok_id,
       k.nama AS kelompok_nama,
       (SELECT COUNT(*) FROM jadwal_penempatan x WHERE x.kelompok_id=p.kelompok_id) AS anggota
    FROM jadwal_penempatan p LEFT JOIN jadwal_kelompok k ON k.id=p.kelompok_id
    WHERE p.order_id=?"""
_KOSONG = {"guru": None, "kelompok": None, "anggota": 0}


def guru_pemegang(kon, order_id: str, guru_awal: Optional[str]) -> Optional[str]:
    """Guru pemegang order Private sekarang: hasil ganti guru admin terakhir, selain itu `guru_awal` penempatan.

    None bila riwayat ganti guru tak terbaca (lebih baik tanpa nama daripada nama yang mungkin salah). `kon` = koneksi
    jadwal. Kelompok Mini tidak memakai ini: gurunya dibaca dari kelompok.
    """
    import guru_murid_baca  # di dalam fungsi: rantai impor modul ini melingkar
    ganti = guru_murid_baca.guru_ganti_per_order(kon)
    return None if ganti is None else ganti.get(order_id, guru_awal)


def ringkas_penempatan(kon, order_id) -> dict:
    """Sama seperti `ringkas_order`, tetapi memakai koneksi jadwal `kon` yang sudah dibuka pemanggil (tanpa buka baru)."""
    hasil = dict(_KOSONG)
    if not order_id:
        return hasil
    baris = kon.execute(_SQL_PENEMPATAN, (order_id,)).fetchone()
    if baris is None:
        return hasil
    guru_id = (guru_pemegang(kon, order_id, baris["guru_id"]) if baris["kelompok_id"] is None
               else baris["guru_id"])
    hasil["guru"] = kelas_alur_baca.nama_guru(guru_id)
    nama = (baris["kelompok_nama"] or "").strip()
    if baris["kelompok_id"] is not None and nama:
        hasil["kelompok"] = nama
        hasil["anggota"] = int(baris["anggota"] or 0)
    return hasil


def ringkas_order(order_id) -> dict:
    """`{"guru": nama atau None, "kelompok": nama Mini atau None, "anggota": jumlah angka}` untuk satu order.

    Private = tanpa kelompok dan anggota 0. Order tanpa penempatan, DB rusak, atau DB belum dipasang = kosong.
    """
    hasil = dict(_KOSONG)
    if not order_id:
        return hasil
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            return ringkas_penempatan(kon, order_id)
    except GALAT_BACA as galat:
        _log.warning("guru/kelompok paket tidak terbaca: %s", type(galat).__name__)
    return hasil


def nama_guru_order(order_id) -> Optional[str]:
    """Nama guru penempatan satu order, atau None bila belum ada/tak terbaca (gagal-diam)."""
    return ringkas_order(order_id)["guru"]

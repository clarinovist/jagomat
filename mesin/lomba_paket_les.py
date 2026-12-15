"""Status les anak untuk Paket Lomba: beli penuh, upgrade dari Private, atau tunggu masa Mini selesai (baca-saja).

Keputusan Pemilik 15 Des 2026 (P-a): belum les = beli penuh; sedang les Private = upgrade (guru sama, sisa pertemuan
dipakai untuk lomba, tanpa jadwal kedua); sedang Mini = tunggu masa Mini selesai. "Sedang les" = order lunas yang masa
aksesnya belum lewat. Private yang seluruh pertemuannya sudah selesai dihitung belum les: tidak ada sisa yang bisa dipakai.
Galat baca (DB kelas belum dipasang, rusak) diteruskan sebagai GALAT_BACA: pemanggil menutup penawaran, bukan menebak.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import admin_store
import admin_store_core
import jadwal_anak_baca
import jadwal_dasar as jd
import jadwal_store
import kelas_dasar as kd
import kelas_status as ks
import paket_belajar_katalog as katalog
import schema_lomba_paket as sk

TUNGGU_MINI = "tunggu_mini"
GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError)


@dataclass(frozen=True)
class StatusLes:
    jenis: str                       # `penuh`, `upgrade`, atau `tunggu_mini`
    les_order: Optional[str] = None  # order Private yang di-upgrade; tidak pernah tampil
    guru_id: Optional[str] = None    # None = belum ditempatkan; tidak pernah tampil (hanya namanya)
    sisa: int = 0


def _berjalan(kon, siswa_id: int, kini: str) -> list:
    """Order lunas anak ini yang masa aksesnya belum lewat, terbaru dulu (akun mana pun)."""
    hasil = []
    for order in kon.execute("SELECT %s FROM kelas_order WHERE siswa_id=? ORDER BY dibuat DESC,id DESC"
                             % ks.KOLOM_ORDER, (siswa_id,)).fetchall():
        if ks.status_dari(order, ks.fakta_order(kon, order["id"]), kini) != kd.STATUS_AKTIF:
            continue
        akhir = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE order_id=?", (order["id"],)).fetchone()[0]
        if akhir is None or akhir > kini:
            hasil.append(order)
    return hasil


def _selesai(kon, order_id: str, kini: str) -> int:
    waktu = datetime.strptime(kini, jd.FORMAT_BAKU)
    baris = kon.execute("SELECT mulai,menit FROM jadwal_pertemuan WHERE order_id=? AND dibatalkan=0",
                        (order_id,)).fetchall()
    return sum(1 for b in baris if datetime.strptime(b["mulai"], jd.FORMAT_BAKU) + timedelta(minutes=b["menit"]) <= waktu)


def baca_dari(kon, siswa_id: int, sekarang) -> StatusLes:
    """Status les dari koneksi jadwal yang sudah terbuka. Hanya SELECT."""
    kini = kd.ke_baku(sekarang)
    berjalan = _berjalan(kon, kd.periksa_siswa_id(siswa_id), kini)
    total = katalog.ambil(katalog.KODE_PRIVATE).pertemuan
    for order in berjalan:
        if order["paket"] != katalog.KODE_PRIVATE:
            continue
        sisa = total - _selesai(kon, order["id"], kini)
        if sisa > 0:
            tempat = jadwal_anak_baca.penempatan_order(kon, order["id"])
            return StatusLes(sk.JENIS_UPGRADE, order["id"], tempat["guru_id"] if tempat else None, sisa)
    if any(order["paket"] == katalog.KODE_MINI for order in berjalan):
        return StatusLes(TUNGGU_MINI)
    return StatusLes(sk.JENIS_PENUH)


def baca(siswa_id: int, sekarang, path=None) -> StatusLes:
    with jadwal_store.buka(admin_store.BAWAAN if path is None else path) as kon:
        return baca_dari(kon, siswa_id, sekarang)

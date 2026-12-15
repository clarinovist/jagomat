"""Akses Mode Lomba gratis dari admin (keputusan Pemilik 15 Des 2026, P-b dan P-f): beri, cabut, dan riwayatnya.

Hanya admin, alasan wajib, tercatat siapa dan kapan. Dipakai juga untuk memindahkan anak ke event lain bila eventnya batal.
Tiap perubahan menyelaraskan `lomba_penugasan` di transaksi yang sama. Tanpa HTTP; tidak melakukan apa pun pada tagihan.
"""
from __future__ import annotations

import sqlite3
from typing import Tuple

import lomba_paket_akses as akses
import lomba_paket_dasar as dasar
import pesanan_dasar as d
import schema_lomba_paket as sk


class AksesKonflik(d.PesananKonflik):
    """Anak masih punya Mode Lomba yang berjalan, event tertutup, atau akses sudah dicabut."""


def alasan_sah(nilai) -> str:
    bersih = " ".join(nilai.split()) if type(nilai) is str else ""
    if not sk.ALASAN_MIN <= len(bersih) <= sk.ALASAN_MAKS or not bersih.isprintable():
        raise d.PesananDataTidakSah("alasan akses lomba tidak sah")
    return bersih


def event_terbuka(kon, sekarang) -> Tuple[dict, ...]:
    """Event aktif yang belum lewat hari H, terdekat dulu."""
    return tuple(dict(b) for b in kon.execute(
        "SELECT id,nama,tanggal FROM lomba_event WHERE status='aktif' AND (tanggal IS NULL OR tanggal>=?) "
        "ORDER BY tanggal IS NULL,tanggal,id", (dasar.hari_wib(sekarang),)))


def riwayat(kon, siswa_id: int) -> Tuple[dict, ...]:
    return tuple(dict(b) for b in kon.execute(
        "SELECT m.id,m.event_id,e.nama AS event,m.alasan,m.oleh,m.dibuat,m.dicabut,m.dicabut_oleh FROM lomba_akses_manual m "
        "JOIN lomba_event e ON e.id=m.event_id WHERE m.siswa_id=? ORDER BY m.id DESC", (siswa_id,)))


def beri(kon, siswa_id: int, event_id: str, alasan, admin_id: str, sekarang) -> int:
    """Catat akses dan nyalakan Mode Lomba; mengembalikan id akses. Menolak bila lomba lain (atau yang sama) masih berjalan."""
    alasan, kini = alasan_sah(alasan), dasar.h.ke_baku(sekarang)
    d.periksa_pelaku(admin_id)
    with d.tulis(kon):
        if kon.execute("SELECT 1 FROM siswa WHERE id=?", (siswa_id,)).fetchone() is None:
            raise d.PesananTidakDitemukan()
        if akses.hak(kon, siswa_id, kini) or event_id not in {e["id"] for e in event_terbuka(kon, kini)}:
            raise AksesKonflik("anak masih punya Mode Lomba atau event tidak terbuka")
        try:
            akses_id = kon.execute("INSERT INTO lomba_akses_manual(siswa_id,event_id,alasan,oleh,dibuat) VALUES(?,?,?,?,?)",
                                   (siswa_id, event_id, alasan, admin_id, kini)).lastrowid
        except sqlite3.IntegrityError:
            raise AksesKonflik("akses lomba bentrok dengan catatan yang ada") from None
        akses.selaraskan(kon, siswa_id, kini)
    return akses_id


def cabut(kon, siswa_id: int, akses_id: int, admin_id: str, sekarang) -> None:
    """Cabut satu akses milik anak ini; Mode Lomba berhenti saat itu juga, riwayat latihan tetap."""
    kini = dasar.h.ke_baku(sekarang)
    d.periksa_pelaku(admin_id)
    with d.tulis(kon):
        berubah = kon.execute("UPDATE lomba_akses_manual SET dicabut=?,dicabut_oleh=? WHERE id=? AND siswa_id=? "
                              "AND dicabut IS NULL", (kini, admin_id, akses_id, siswa_id)).rowcount
        if berubah != 1:
            raise AksesKonflik("akses lomba sudah dicabut atau bukan milik anak ini")
        akses.selaraskan(kon, siswa_id, kini)

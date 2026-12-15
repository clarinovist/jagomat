"""Hak Mode Lomba seorang anak, diturunkan HANYA dari ledger Paket Lomba, dan penyelarasan ke `lomba_penugasan`.

Berhak untuk satu event bila: ada order event itu yang lunas dan belum direfund, event berstatus aktif, dan hari ini
belum lewat hari H (WIB). Pertemuan yang habis tidak menghentikan akses (keputusan Pemilik 15 Des 2026, P-c).
`lomba_penugasan` menyimpan pengaturan Guru (target, durasi, hitung mundur); modul ini hanya menyalakan/mematikannya dan
selalu meneruskan pengaturan lama. `diubah_oleh` hanya catatan asal, tidak pernah dipakai memutuskan hak.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

import contest_assignment_store as AS
import lomba_paket_dasar as dasar
import schema_lomba_paket as sk

OLEH_SISTEM = "sistem:paket-lomba"

_SQL_LUNAS = (
    "SELECT o.event_id AS event_id, v.dibuat AS sejak, 'paket:'||o.id AS oleh FROM lombapaket_order o "
    "JOIN lombapaket_verifikasi v ON v.order_id=o.id AND v.keputusan='setuju' "
    "JOIN lomba_event e ON e.id=o.event_id AND e.status='aktif' AND (e.tanggal IS NULL OR e.tanggal>=?) "
    "WHERE o.siswa_id=? AND NOT " + sk.SQL_DIREFUND)


@dataclass(frozen=True)
class Hak:
    event_id: str
    sejak: str
    oleh: str


def hak(kon, siswa_id: int, sekarang) -> Tuple[Hak, ...]:
    """Semua hak yang berlaku hari ini, terbaru dulu. Hanya SELECT; galat baca diteruskan (jangan dianggap tidak berhak)."""
    baris = kon.execute(_SQL_LUNAS, (dasar.hari_wib(sekarang), siswa_id)).fetchall()
    return tuple(sorted((Hak(b["event_id"], b["sejak"], b["oleh"]) for b in baris),
                        key=lambda x: (x.sejak, x.oleh), reverse=True))


def berhak(kon, siswa_id: int, event_id: str, sekarang) -> bool:
    return any(x.event_id == event_id for x in hak(kon, siswa_id, sekarang))


def _setel(kon, siswa_id: int, event_id: str, lama: Optional[AS.Penugasan], aktif: bool, epoch: int, oleh: str) -> None:
    AS.atur(kon, siswa_id, aktif=aktif, paket_id=event_id, sekarang=epoch, oleh=oleh[:AS.MAKS_PANJANG_OLEH],
            target_harian=lama.target_harian if lama else None,
            tampil_hitung_mundur=lama.tampil_hitung_mundur if lama else None,
            durasi_latihan_detik=lama.durasi_latihan_detik if lama else None,
            durasi_simulasi_detik=lama.durasi_simulasi_detik if lama else None,
            tanggal_lomba=lama.tanggal_lomba if lama else None, nama_lomba=lama.nama_lomba if lama else None)


def selaraskan(kon, siswa_id: int, sekarang) -> Optional[str]:
    """Samakan `lomba_penugasan` anak dengan haknya; mengembalikan id event yang aktif atau None. Idempoten.

    Dipanggil di dalam transaksi pemanggil (persetujuan, refund). Satu anak satu lomba berjalan: hak terbaru menyala,
    baris lain mati. Baris yang sudah sesuai tidak ditulis ulang.
    """
    berlaku = hak(kon, siswa_id, sekarang)
    pilihan = berlaku[0] if berlaku else None
    epoch = dasar.epoch(sekarang)
    for baris in kon.execute("SELECT paket_id FROM lomba_penugasan WHERE siswa_id=? AND aktif=1 ORDER BY paket_id",
                             (siswa_id,)).fetchall():
        if pilihan is None or baris["paket_id"] != pilihan.event_id:
            _setel(kon, siswa_id, baris["paket_id"], AS.ambil_event(kon, siswa_id, baris["paket_id"]), False, epoch,
                   OLEH_SISTEM)
    if pilihan is None:
        return None
    lama = AS.ambil_event(kon, siswa_id, pilihan.event_id)
    if lama is None or not lama.aktif:
        _setel(kon, siswa_id, pilihan.event_id, lama, True, epoch, pilihan.oleh)
    return pilihan.event_id

"""Hak Mode Lomba seorang anak, diturunkan HANYA dari ledger Paket Lomba dan akses manual admin, serta penyelarasannya.

Berhak untuk satu event bila: ada order event itu yang lunas dan belum direfund ATAU akses manual admin yang belum dicabut,
event berstatus aktif, dan hari ini belum lewat hari H (WIB). Pertemuan yang habis tidak menghentikan akses (keputusan Pemilik 15 Des 2026, P-c).
`lomba_penugasan` menyimpan pengaturan Guru (target, durasi, hitung mundur); modul ini hanya menyalakan/mematikannya dan
selalu meneruskan pengaturan lama. `diubah_oleh` hanya catatan asal, tidak pernah dipakai memutuskan hak.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional, Tuple

import contest_assignment_store as AS
import lomba_paket_dasar as dasar
import pesanan_dasar as d
import schema_lomba_paket as sk

_log = logging.getLogger(__name__)
OLEH_SISTEM = "sistem:paket-lomba"

_SQL_LUNAS = (
    "SELECT o.event_id AS event_id, v.dibuat AS sejak, 'paket:'||o.id AS oleh FROM lombapaket_order o "
    "JOIN lombapaket_verifikasi v ON v.order_id=o.id AND v.keputusan='setuju' "
    "JOIN lomba_event e ON e.id=o.event_id AND e.status='aktif' AND (e.tanggal IS NULL OR e.tanggal>=?) "
    "WHERE o.siswa_id=? AND NOT " + sk.SQL_DIREFUND)

_SQL_MANUAL = (
    "SELECT m.event_id AS event_id, m.dibuat AS sejak, 'manual:'||m.id AS oleh FROM lomba_akses_manual m "
    "JOIN lomba_event e ON e.id=m.event_id AND e.status='aktif' AND (e.tanggal IS NULL OR e.tanggal>=?) "
    "WHERE m.siswa_id=? AND m.dicabut IS NULL")
# Penugasan menyala tanpa dasar sama sekali (bukan sekadar lewat hari H: baris itu masih dipakai guru mencatat hasil).
_SQL_TANPA_DASAR = (
    "SELECT p.siswa_id,p.paket_id FROM lomba_penugasan p WHERE p.aktif=1 "
    "AND NOT EXISTS(SELECT 1 FROM lombapaket_order o WHERE o.siswa_id=p.siswa_id AND o.event_id=p.paket_id AND "
    + sk.SQL_SUDAH_LUNAS + " AND NOT " + sk.SQL_DIREFUND + ") "
    "AND NOT EXISTS(SELECT 1 FROM lomba_akses_manual m WHERE m.siswa_id=p.siswa_id AND m.event_id=p.paket_id "
    "AND m.dicabut IS NULL) ORDER BY p.siswa_id,p.paket_id")


@dataclass(frozen=True)
class Hak:
    event_id: str
    sejak: str
    oleh: str


def hak(kon, siswa_id: int, sekarang) -> Tuple[Hak, ...]:
    """Semua hak yang berlaku hari ini, terbaru dulu. Hanya SELECT; galat baca diteruskan (jangan dianggap tidak berhak)."""
    nilai = (dasar.hari_wib(sekarang), siswa_id)
    baris = kon.execute(_SQL_LUNAS, nilai).fetchall() + kon.execute(_SQL_MANUAL, nilai).fetchall()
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

    Dipanggil di dalam transaksi pemanggil (persetujuan, refund, akses manual). Satu anak satu lomba berjalan: hak terbaru menyala,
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


def tutup_tanpa_dasar(kon, sekarang) -> int:
    """Matikan penugasan gratis lama (tanpa paket lunas dan tanpa akses manual); mengembalikan jumlahnya. Idempoten.

    Hanya mematikan, tidak pernah menyalakan: aman dijalankan tiap startup, juga untuk anak yang sudah dianonimkan.
    Target, durasi, dan seluruh riwayat latihan tetap. Satu transaksi: gagal di tengah = tidak ada yang berubah.
    """
    with d.tulis(kon):
        baris = kon.execute(_SQL_TANPA_DASAR).fetchall()
        for b in baris:
            _setel(kon, b["siswa_id"], b["paket_id"], AS.ambil_event(kon, b["siswa_id"], b["paket_id"]), False,
                   dasar.epoch(sekarang), OLEH_SISTEM)
    return len(baris)


def siapkan_saat_start() -> None:
    """Panggilan startup: gagal dicatat dan server tetap menyala (penugasan lama dibiarkan apa adanya)."""
    import database
    import pesanan_alur
    try:
        with database.buka() as kon:
            jumlah = tutup_tanpa_dasar(kon, pesanan_alur.waktu_sekarang())
    except Exception as galat:  # noqa: BLE001 - startup tidak boleh gagal karena penutupan ini
        _log.error("penutupan lomba gratis lama gagal: %s", type(galat).__name__)
        return
    if jumlah:
        _log.warning("lomba gratis lama ditutup: %d penugasan", jumlah)

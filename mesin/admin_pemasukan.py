"""Pembacaan pemasukan lunas bersama: kartu K6 "Hari ini" dan kartu "Pemasukan per bulan" di Laporan.

Sumber lunas = `admin_pembayaran_semua.baca` (Peta Kemampuan, Latihan Harian, Paket Belajar, Paket Lomba). Waktu lunas tiap jenis
diambil dari sumber yang paling dekat dengan keputusan pembayaran: `pesanan_receipt`/`transfer_lunas` untuk Peta,
`harian_akses.dibuat` untuk Latihan Harian, `kelas_akses.dibuat` untuk Paket Belajar, dan keputusan setuju `lombapaket_verifikasi` untuk Paket Lomba (semuanya waktu admin
menyetujui bukti, bukan waktu tagihan dibuat).

Modul ini hanya membaca. Bulan dihitung menurut kalender WIB; waktu ledger disimpan UTC naif.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional, Sequence, Tuple

import admin_pembayaran_semua as bayar
import database
import kelas_store
import pesanan

WIB = timezone(timedelta(hours=7))
UTC = timezone.utc
BATAS_PEMASUKAN = 1_000  # batas aman per jenis; jauh di atas volume bulanan wajar

_SQL_WAKTU_PETA = (
    "SELECT o.order_id AS order_id,"
    "COALESCE((SELECT r.dibuat FROM pesanan_receipt r WHERE r.order_id=o.order_id AND r.hasil='lunas'),"
    "(SELECT t.dibuat FROM transfer_lunas t WHERE t.order_id=o.order_id)) AS waktu "
    "FROM pesanan_order o WHERE o.order_id IN (%s)")


@dataclass(frozen=True)
class Pembacaan:
    """Pasangan (nominal, waktu lunas UTC) semua pembayaran lunas; `terpotong` bila satu jenis mencapai batas baca."""

    pasangan: Tuple[Tuple[int, str], ...]
    terpotong: bool


@dataclass(frozen=True)
class TotalBulan:
    """Jumlah pembayaran lunas pada satu bulan kalender WIB; `jumlah` = banyak pembayaran yang dijumlah."""

    tahun: int
    bulan: int
    total: int
    jumlah: int


def waktu_utc(nilai) -> Optional[datetime]:
    """Waktu ledger UTC naif (atau ISO berzona) sebagai datetime UTC; None bila tidak sah."""
    if not nilai:
        return None
    try:
        dt = datetime.fromisoformat(str(nilai).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def bulan_wib(waktu) -> Optional[Tuple[int, int]]:
    """(tahun, bulan) kalender WIB tempat waktu ledger jatuh; None bila waktu tidak sah.

    Waktu ledger disimpan UTC naif; tanggal 1 pukul 00.30 WIB masih tanggal terakhir bulan lalu di UTC.
    """
    dt = waktu_utc(waktu)
    if dt is None:
        return None
    lokal = dt.astimezone(WIB)
    return (lokal.year, lokal.month)


def bulan_wib_dari_epoch(sekarang: float) -> Tuple[int, int]:
    kini = datetime.fromtimestamp(sekarang, WIB)
    return (kini.year, kini.month)


def dalam_bulan_wib(waktu, sekarang: float) -> bool:
    """True bila waktu ledger jatuh pada bulan kalender WIB yang memuat epoch ``sekarang``."""
    return bulan_wib(waktu) == bulan_wib_dari_epoch(sekarang)


def bulan_mundur(sekarang: float, jumlah: int) -> Tuple[Tuple[int, int], ...]:
    """(tahun, bulan) WIB dari bulan berjalan ke belakang sebanyak `jumlah`, terbaru dulu."""
    tahun, bulan = bulan_wib_dari_epoch(sekarang)
    hasil = []
    for _ in range(jumlah):
        hasil.append((tahun, bulan))
        bulan -= 1
        if bulan == 0:
            tahun, bulan = tahun - 1, 12
    return tuple(hasil)


def hitung_per_bulan(pasangan: Sequence[Tuple[Optional[int], Optional[str]]], sekarang: float,
                     jumlah: int) -> Tuple[TotalBulan, ...]:
    """Total lunas per bulan WIB untuk `jumlah` bulan terakhir, terbaru dulu; bulan tanpa bayar tetap 0.

    Nominal bukan bilangan bulat dan waktu tak sah dilewati, sama seperti `hitung_pemasukan`.
    """
    sah = tuple((bulan_wib(waktu), nominal) for nominal, waktu in pasangan if type(nominal) is int)
    return tuple(
        TotalBulan(tahun, bulan,
                   sum(nominal for kunci, nominal in sah if kunci == (tahun, bulan)),
                   sum(1 for kunci, _nominal in sah if kunci == (tahun, bulan)))
        for tahun, bulan in bulan_mundur(sekarang, jumlah))


def _markah(jumlah: int) -> str:
    return ",".join("?" * jumlah)


def _waktu_lunas(path_admin, baris: Sequence[bayar.BarisBayar]) -> dict:
    """{order_id: waktu lunas} dari sumber terdekat tiap jenis; galat baca diteruskan."""
    peta = tuple(b.order_id for b in baris if b.jenis == bayar.JENIS_PETA)
    harian = tuple(b.order_id for b in baris if b.jenis == bayar.JENIS_HARIAN)
    kelas = tuple(b.order_id for b in baris if b.jenis == bayar.JENIS_KELAS)
    lomba = tuple(b.order_id for b in baris if b.jenis == bayar.JENIS_LOMBA)
    hasil = {}
    if peta:
        with pesanan.buka(path_admin) as kon:
            hasil.update((b["order_id"], b["waktu"]) for b in kon.execute(_SQL_WAKTU_PETA % _markah(len(peta)), peta))
    if harian:
        with database.buka() as kon:
            hasil.update((b["order_id"], b["dibuat"]) for b in kon.execute(
                "SELECT order_id,dibuat FROM harian_akses WHERE order_id IN (%s)" % _markah(len(harian)), harian))
    if lomba:
        with database.buka() as kon:
            hasil.update((b["order_id"], b["dibuat"]) for b in kon.execute(
                "SELECT order_id,dibuat FROM lombapaket_verifikasi WHERE keputusan='setuju' AND order_id IN (%s)"
                % _markah(len(lomba)), lomba))
    if kelas:
        with kelas_store.buka(path_admin) as kon:
            hasil.update((b["order_id"], b["dibuat"]) for b in kon.execute(
                "SELECT order_id,dibuat FROM kelas_akses WHERE order_id IN (%s)" % _markah(len(kelas)), kelas))
    return hasil


def _terpotong(baris: Sequence[bayar.BarisBayar], batas: int) -> bool:
    """True bila satu jenis mengembalikan tepat `batas` baris: order yang lebih lama mungkin tidak terbaca."""
    return any(n >= batas for n in Counter(b.jenis for b in baris).values())


def baca_lunas(path_admin, sekarang: float, batas: int = BATAS_PEMASUKAN) -> Optional[Pembacaan]:
    """Pasangan (nominal, waktu lunas) semua pembayaran lunas; None bila sumber gagal atau ada waktu/nominal hilang."""
    iso = datetime.fromtimestamp(sekarang, UTC).strftime("%Y-%m-%dT%H:%M:%S")
    baris, gagal = bayar.baca(path_admin, iso, batas=batas)
    if gagal:
        return None
    terpotong = _terpotong(baris, batas)
    lunas = tuple(b for b in baris if b.status == bayar.S_LUNAS)
    if not lunas:
        return Pembacaan((), terpotong)
    waktu = _waktu_lunas(path_admin, lunas)
    pasangan = []
    for item in lunas:
        waktu_item = waktu.get(item.order_id)
        if item.nominal is None or waktu_item is None:
            return None
        pasangan.append((item.nominal, waktu_item))
    return Pembacaan(tuple(pasangan), terpotong)

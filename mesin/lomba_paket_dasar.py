"""Dasar pembelian Paket Lomba: kode order, status turunan, dan galat. Tanpa HTTP, env, atau tulis DB.

Waktu ledger = UTC naif `YYYY-MM-DDTHH:MM:SS` (sama dengan ledger pembayaran lain); hari H lomba dibandingkan dalam WIB.
Alat waktu, pemeriksa bukti, dan nama status dipakai ulang dari `harian_langganan_dasar` supaya keempat produk sama.
"""
from __future__ import annotations

import calendar
import re
import secrets
import time
from dataclasses import dataclass
from typing import Optional

import harian_langganan_dasar as h
import pembayaran_lanjutan as pl
import pesanan_dasar as d
from schema_transfer import KODE_MAKS, KODE_MIN, MAKS_BUKTI

PREFIX_ORDER = "lor_"
KEDALUWARSA_JAM = d.KEDALUWARSA_JAM
HARI_TAHAN_KODE_LUNAS = h.HARI_TAHAN_KODE_LUNAS
STATUS_BELUM_BAYAR = h.STATUS_BELUM_BAYAR
STATUS_MENUNGGU = h.STATUS_MENUNGGU
STATUS_DITOLAK = h.STATUS_DITOLAK
STATUS_KEDALUWARSA = h.STATUS_KEDALUWARSA
STATUS_LUNAS = h.STATUS_AKTIF
STATUS_DIREFUND = h.STATUS_DIREFUND
STATUS_TERBUKA = (STATUS_BELUM_BAYAR, STATUS_MENUNGGU, STATUS_DITOLAK)
_POLA_ORDER = re.compile(r"lor_[0-9a-f]{32}")



class BeliKonflik(d.PesananKonflik):
    """Keadaan bentrok: tagihan lain berjalan, penawaran berubah, atau status tidak menerima tindakan ini."""


class KodeUnikHabis(BeliKonflik):
    def __init__(self):
        super().__init__("kode unik paket lomba habis")


class BatasBukti(BeliKonflik):
    def __init__(self):
        super().__init__("batas bukti paket lomba tercapai")


@dataclass(frozen=True)
class Fakta:
    lunas: bool
    putusan_terakhir: Optional[str]
    alasan: Optional[str]
    bukti_terakhir_id: Optional[int]
    jumlah_bukti: int
    menunggu: bool
    direfund: bool


def id_order_baru() -> str:
    return PREFIX_ORDER + secrets.token_hex(16)


def periksa_order_id(nilai) -> str:
    if type(nilai) is not str or _POLA_ORDER.fullmatch(nilai) is None:
        raise d.PesananDataTidakSah("order_id tidak sah")
    return nilai


def epoch(baku: str) -> int:
    """Epoch detik dari waktu ledger (UTC naif)."""
    return calendar.timegm(time.strptime(h.ke_baku(baku), h.FORMAT_WAKTU))


def hari_wib(sekarang) -> str:
    """Tanggal kalender WIB (`YYYY-MM-DD`) dari waktu ledger atau epoch."""
    return h.tanggal_wib(h.ke_baku(sekarang)).isoformat()


def fakta_order(kon, order_id: str) -> Fakta:
    """Fakta mentah satu order dari ledger; status diturunkan `status_dari`."""
    putusan = kon.execute("SELECT keputusan,alasan,bukti_hingga_id FROM lombapaket_verifikasi WHERE order_id=? "
                          "ORDER BY id DESC LIMIT 1", (order_id,)).fetchone()
    lunas = kon.execute("SELECT 1 FROM lombapaket_verifikasi WHERE order_id=? AND keputusan='setuju'",
                        (order_id,)).fetchone() is not None
    terakhir, jumlah = tuple(kon.execute("SELECT MAX(id),COUNT(*) FROM lombapaket_bukti WHERE order_id=?",
                                         (order_id,)).fetchone())
    menunggu = terakhir is not None and (putusan is None or terakhir > putusan["bukti_hingga_id"])
    direfund = kon.execute("SELECT 1 FROM lombapaket_refund WHERE order_id=?", (order_id,)).fetchone() is not None
    return pl.warisi(kon, pl.LEDGER_LOMBA, order_id, Fakta(
        lunas, putusan["keputusan"] if putusan else None, putusan["alasan"] if putusan else None,
        terakhir, jumlah, menunggu, direfund))


def status_dari(order, fakta: Fakta, kini: str) -> str:
    if fakta.direfund:
        return STATUS_DIREFUND
    if fakta.lunas:
        return STATUS_LUNAS
    if fakta.menunggu:
        return STATUS_MENUNGGU
    if kini >= order["kedaluwarsa"]:
        return STATUS_KEDALUWARSA
    return STATUS_DITOLAK if fakta.putusan_terakhir == h.KEPUTUSAN_TOLAK else STATUS_BELUM_BAYAR

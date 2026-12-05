"""Catatan uang kembali (refund) Latihan Harian: domain tulis dan baca, tanpa HTTP.

Ledger `harian_refund` (append-only, `schema_harian_langganan`) di DB belajar; satu order lunas paling banyak satu catatan.
Efek ke akses dibaca dari ledger (`harian_langganan_akses`): akses order itu berakhir pada `berlaku`, order lain tidak bergeser.
Nominal: NULL = refund penuh; 1..tagihan-1 = sebagian. Tagihan = `harian_order.rupiah` (harga paket, tanpa kode unik).
Replay identik = no-op; replay beda = PesananKonflik tanpa tulisan.
"""
from __future__ import annotations

import sqlite3
from typing import Optional

import harian_langganan_dasar as h
import pesanan_dasar as d
import pesanan_refund_alasan as refund_alasan
from schema_pesanan import CATATAN_REFUND

_PANJANG_OPERASI_MIN = 8
_PANJANG_OPERASI_MAKS = 64


def rupiah_order(kon, order_id: str) -> int:
    """Tagihan order (`harian_order.rupiah`, sebelum kode unik); PesananTidakDitemukan bila order tak ada."""
    baris = kon.execute("SELECT rupiah FROM harian_order WHERE id=?", (order_id,)).fetchone()
    if baris is None:
        raise d.PesananTidakDitemukan()
    return baris[0]


def periksa_nominal(nominal, rupiah: int) -> Optional[int]:
    """None untuk refund penuh (tidak diisi atau sama dengan tagihan); bilangan bulat 1..tagihan-1 untuk sebagian."""
    if nominal is None:
        return None
    if type(nominal) is not int or not 0 < nominal <= rupiah:
        raise d.PesananDataTidakSah("nominal refund tidak sah")
    return None if nominal == rupiah else nominal


def baca(kon, order_id: str) -> Optional[dict]:
    """{kode, nominal, berlaku} catatan refund order, atau None bila belum direfund. Keterangan tidak dibaca di sini."""
    baris = kon.execute("SELECT catatan_kode,nominal,berlaku FROM harian_refund WHERE order_id=?",
                        (order_id,)).fetchone()
    if baris is None:
        return None
    return {"kode": baris[0], "nominal": baris[1], "berlaku": baris[2]}


def _periksa_catatan(catatan) -> str:
    if catatan not in CATATAN_REFUND:
        raise d.PesananDataTidakSah("catatan refund tidak sah")
    return catatan


def _periksa_operasi(operasi_id) -> str:
    if type(operasi_id) is not str or not _PANJANG_OPERASI_MIN <= len(operasi_id) <= _PANJANG_OPERASI_MAKS:
        raise d.PesananDataTidakSah("operasi refund tidak sah")
    return operasi_id


def _catatan_ada(kon, order_id: str):
    return kon.execute("SELECT operasi_id,catatan_kode,keterangan,nominal FROM harian_refund WHERE order_id=?",
                       (order_id,)).fetchone()


def _replay(ada, operasi_id: str, catatan: str, teks, sebagian) -> dict:
    if tuple(ada) != (operasi_id, catatan, teks, sebagian):
        raise d.PesananKonflik("catatan uang kembali berbeda dengan catatan sebelumnya")
    return {"status": h.STATUS_DIREFUND, "baru": False}


def _pastikan_lunas(kon, order_id: str) -> None:
    if kon.execute("SELECT 1 FROM harian_akses WHERE order_id=?", (order_id,)).fetchone() is None:
        raise d.PesananKonflik("order langganan belum lunas")


def _tulis(kon, order_id: str, operasi_id: str, dicatat_oleh: str, catatan: str, teks, sebagian, kini: str) -> dict:
    try:
        kon.execute(
            "INSERT INTO harian_refund(order_id,operasi_id,catatan_kode,keterangan,nominal,berlaku,dicatat_oleh,dibuat) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (order_id, operasi_id, catatan, teks, sebagian, kini, dicatat_oleh, kini))
    except sqlite3.IntegrityError:
        raise d.PesananKonflik("catatan uang kembali bentrok dengan catatan yang ada") from None
    return {"status": h.STATUS_DIREFUND, "baru": True}


def catat_refund_harian(kon, order_id, operasi_id, actor, catatan, sekarang, keterangan=None, nominal=None) -> dict:
    """Catat uang kembali satu order lunas dalam SATU transaksi; akses order itu berhenti pada `sekarang`.

    `catatan` = kode dari `schema_pesanan.CATATAN_REFUND`; `keterangan` wajib untuk `lainnya` (dinormalisasi
    `pesanan_refund_alasan`), None untuk kode lain. `nominal` = None penuh, atau 1..tagihan-1 sebagian.
    Order tak ada -> PesananTidakDitemukan; belum lunas -> PesananKonflik. Mengembalikan {status, baru}.
    """
    d.periksa_koneksi(kon)
    h.periksa_order_id(order_id)
    d.periksa_pelaku(actor)
    catatan = _periksa_catatan(catatan)
    teks = refund_alasan.periksa(catatan, keterangan)
    kini = h.ke_baku(sekarang)
    operasi = _periksa_operasi(operasi_id)
    with d.tulis(kon):
        sebagian = periksa_nominal(nominal, rupiah_order(kon, order_id))
        ada = _catatan_ada(kon, order_id)
        if ada is not None:
            return _replay(ada, operasi, catatan, teks, sebagian)
        _pastikan_lunas(kon, order_id)
        return _tulis(kon, order_id, operasi, actor, catatan, teks, sebagian, kini)

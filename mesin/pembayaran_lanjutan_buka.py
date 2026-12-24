"""Penulis lanjutan 24 jam (lihat `pembayaran_lanjutan`): dipanggil fungsi `tolak` keempat ledger.

Semua fungsi `buka_*` dipanggil DI DALAM transaksi tulis pemanggil, sesudah keputusan tolak tercatat, dan
mengembalikan True bila lanjutan dibuka. Jendela yang belum lewat = tidak melakukan apa pun. Gagal membuka
(syarat tidak terpenuhi atau ditolak DB) dibatalkan utuh lewat SAVEPOINT: penolakannya tetap tercatat.
Nominal, kode unik, dan harga selalu disalin persis dari tagihan yang ditolak.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Callable

import kelas_rincian
import lomba_paket_dasar
import pembayaran_lanjutan as pl
import pesanan_dasar as d
import pesanan_jendela as jd
import pesanan_status as st
from schema_transfer import MAKS_BUKTI

_log = logging.getLogger(__name__)
_SAVEPOINT = "pembayaran_lanjutan"


def _coba(kon, ledger: str, langkah: Callable[[], bool]) -> bool:
    """Jalankan `langkah` dalam SAVEPOINT; catatan log tanpa id, nominal, atau nama."""
    kon.execute("SAVEPOINT " + _SAVEPOINT)
    try:
        dibuka, sebab = langkah(), "syarat tidak terpenuhi"
    except (sqlite3.Error, d.PesananError) as galat:
        kon.execute("ROLLBACK TO " + _SAVEPOINT)
        dibuka, sebab = False, type(galat).__name__
    kon.execute("RELEASE " + _SAVEPOINT)
    if not dibuka:
        _log.warning("lanjutan bayar %s tidak dibuka: %s", ledger, sebab)
    return dibuka


def _sisipkan(kon, tabel: str, isi: dict) -> None:
    kon.execute("INSERT INTO %s(%s) VALUES(%s)" % (tabel, ",".join(isi), ",".join("?" * len(isi))),
                tuple(isi.values()))


def _salin_order(kon, ledger: str, order, verifikasi_id: int, kini: str) -> None:
    """Order + tagihan baru bersyarat sama dengan `order`, berlaku `JAM_LANJUTAN` sejak `kini`."""
    baru = pl.id_lanjutan(ledger, order["id"], verifikasi_id)
    tagihan = kon.execute("SELECT * FROM %s_tagihan WHERE order_id=?" % ledger, (order["id"],)).fetchone()
    _sisipkan(kon, ledger + "_order", {**dict(order), "id": baru, "dibuat": kini,
                                       "kedaluwarsa": d.tambah_jam(kini, pl.JAM_LANJUTAN)})
    _sisipkan(kon, ledger + "_tagihan", {**dict(tagihan), "order_id": baru, "dibuat": kini})


def _buka_order(kon, ledger: str, order_id: str, verifikasi_id: int, kini: str,
                layak: Callable[[object], bool]) -> bool:
    """Lanjutan ledger berbasis order; `layak(order)` = syarat tambahan di luar trigger DB."""
    order = kon.execute("SELECT * FROM %s_order WHERE id=?" % ledger, (order_id,)).fetchone()
    if kini < order["kedaluwarsa"]:
        return False

    def langkah() -> bool:
        if not layak(order):
            return False
        _salin_order(kon, ledger, order, verifikasi_id, kini)
        return True

    return _coba(kon, ledger, langkah)


def buka_kelas(kon, order_id: str, verifikasi_id: int, kini: str) -> bool:
    """Deposit Peta yang dipotongkan harus masih aktif dan bebas; kalau tidak, pembeli membuat tagihan baru."""
    def layak(order) -> bool:
        deposit = kon.execute("SELECT deposit_order_id FROM kelas_tagihan WHERE order_id=?",
                              (order_id,)).fetchone()[0]
        return deposit is None or kelas_rincian.deposit_masih_tersedia(
            kon, order["akun_id"], order["siswa_id"], order["paket"], deposit, kini)

    return _buka_order(kon, pl.LEDGER_KELAS, order_id, verifikasi_id, kini, layak)


def buka_harian(kon, order_id: str, verifikasi_id: int, kini: str) -> bool:
    return _buka_order(kon, pl.LEDGER_HARIAN, order_id, verifikasi_id, kini, lambda _order: True)


def buka_lomba(kon, order_id: str, verifikasi_id: int, kini: str) -> bool:
    """Event harus masih dijual; katalog yang berubah atau diarsipkan ditolak trigger `lombapaket_order_katalog`."""
    def layak(order) -> bool:
        return kon.execute(
            "SELECT 1 FROM lomba_event WHERE id=? AND status='aktif' AND (tanggal IS NULL OR tanggal>=?)",
            (order["event_id"], lomba_paket_dasar.hari_wib(kini))).fetchone() is not None

    return _buka_order(kon, pl.LEDGER_LOMBA, order_id, verifikasi_id, kini, layak)


def _peta_layak(kon, order_id: str, jendela) -> bool:
    """Masih ada jatah jendela dan bukti, dan order belum dibayar lewat penyedia."""
    bukti = kon.execute("SELECT COUNT(*) FROM transfer_bukti WHERE order_id=?", (order_id,)).fetchone()[0]
    return (jendela["urutan"] < jd.MAKS_JENDELA and bukti < MAKS_BUKTI
            and st.receipt_order(kon, order_id) is None)


def _jendela_baru(kon, order_id: str, urutan: int, verifikasi_id: int, kini: str) -> None:
    """Jendela ke-(urutan+1) beserta tagihan bernominal sama dengan jendela ke-`urutan`."""
    tagihan = kon.execute("SELECT kode_unik,nominal_transfer FROM transfer_tagihan WHERE order_id=? AND urutan=?",
                          (order_id, urutan)).fetchone()
    jd.sisipkan_jendela(kon, order_id=order_id, urutan=urutan + 1,
                        idempotency_key=jd.kunci_ulang(order_id, urutan + 1),
                        operasi_id=pl.operasi_peta(verifikasi_id), dibuat=kini, jam=pl.JAM_LANJUTAN)
    _sisipkan(kon, "transfer_tagihan", {"order_id": order_id, "urutan": urutan + 1, **dict(tagihan), "dibuat": kini})


def buka_peta(kon, order_id: str, verifikasi_id: int, kini: str) -> bool:
    """Peta: order tetap sama, lanjutannya jendela bayar baru."""
    jendela = st.jendela_terbaru(kon, order_id)
    if kini < jendela["kedaluwarsa"]:
        return False

    def langkah() -> bool:
        if not _peta_layak(kon, order_id, jendela):
            return False
        _jendela_baru(kon, order_id, jendela["urutan"], verifikasi_id, kini)
        return True

    return _coba(kon, "peta", langkah)

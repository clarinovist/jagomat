"""Nominal refund sebagian (K1a): periksa nominal, tulis dalam transaksi refund, baca untuk admin.

Domain pesanan; tabel di namespace `nominal_*` (`schema_refund_nominal`). Nominal tidak diisi atau sama dengan tagihan
= refund penuh: tidak menulis apa pun. Nominal 1..tagihan-1 = refund sebagian: satu baris, wajib tabel terpasang
(fail-closed). Nominal hanya untuk pembukuan: status turunan tetap `direfund` dan paket tetap berhenti.

Replay: nominal sama = no-op; nominal beda (termasuk penuh vs sebagian) = konflik, tanpa tulisan.
"""
from __future__ import annotations

from typing import Optional

import pesanan_dasar as d
import schema_refund_nominal as srn


def rupiah_order(kon, order_id: str) -> int:
    """Tagihan order (`pesanan_order.rupiah`); PesananTidakDitemukan bila order tak ada."""
    baris = kon.execute("SELECT rupiah FROM pesanan_order WHERE order_id=?", (order_id,)).fetchone()
    if baris is None:
        raise d.PesananTidakDitemukan()
    return baris[0]


def periksa(nominal, rupiah: int) -> Optional[int]:
    """None untuk refund penuh (tidak diisi atau sama dengan tagihan); bilangan bulat 1..tagihan-1 untuk sebagian."""
    if nominal is None:
        return None
    if type(nominal) is not int or not 0 < nominal <= rupiah:
        raise d.PesananDataTidakSah("nominal refund tidak sah")
    return None if nominal == rupiah else nominal


def periksa_order(kon, order_id: str, nominal) -> Optional[int]:
    """Periksa nominal terhadap tagihan order di transaksi pemanggil; tagihan tidak dibaca bila refund penuh."""
    if nominal is None:
        return None
    return periksa(nominal, rupiah_order(kon, order_id))


def pastikan_terpasang(kon) -> None:
    """Fail-closed: refund sebagian butuh tabel nominal; sebelum dimigrasikan ditolak tanpa menulis apa pun."""
    if not srn.terpasang(kon):
        raise d.PesananError("nominal refund belum dipasang")


def _nominal_lama(kon, operasi_id: str, order_id: str) -> Optional[int]:
    if not srn.terpasang(kon):
        return None
    baris = kon.execute("SELECT nominal FROM nominal_refund WHERE operasi_id=? AND order_id=?",
                        (operasi_id, order_id)).fetchone()
    return None if baris is None else baris[0]


def tulis(kon, operasi_id: str, order_id: str, nominal: Optional[int], kini: str, refund_baru: bool) -> None:
    """Tulis nominal sebagian di transaksi pemanggil, SETELAH baris refund (penuh = tanpa baris).

    Replay: nominal sama no-op; beda (termasuk penuh vs sebagian) = PesananKonflik.
    """
    if refund_baru:
        if nominal is not None:
            kon.execute("INSERT INTO nominal_refund(operasi_id,order_id,nominal,dibuat) VALUES(?,?,?,?)",
                        (operasi_id, order_id, nominal, kini))
        return
    if _nominal_lama(kon, operasi_id, order_id) != nominal:
        raise d.PesananKonflik("nominal refund berbeda dengan catatan sebelumnya")


def baca(kon, order_id: str) -> Optional[int]:
    """Nominal refund sebagian order; None bila refund penuh, belum direfund, atau tabel belum terpasang."""
    if not srn.terpasang(kon):
        return None
    baris = kon.execute("SELECT nominal FROM nominal_refund WHERE order_id=?", (order_id,)).fetchone()
    return None if baris is None else baris[0]

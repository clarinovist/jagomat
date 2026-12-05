"""Pembaca akses langganan Latihan Harian: kait `akses_harian._langganan_aktif` dan ringkasan halaman orang tua.

Modul kecil tanpa impor domain lain supaya `akses_harian`, `orang_tua_data`, dan `harian_langganan_putusan` memakainya
tanpa siklus impor. Tabel `harian_akses` absen (DB lama) = tidak ada langganan, bukan galat.

Akhir EFEKTIF sebuah akses = `min(berakhir, berlaku)` bila order-nya direfund (`harian_refund`), selain itu `berakhir`.
Refund hanya memotong akses order itu; akses order lain di rantai tidak bergeser.
"""
from __future__ import annotations

from typing import Optional

import harian_langganan_dasar as h

_SUMBER_DENGAN_REFUND = (
    "SELECT a.id,a.order_id,a.mulai,a.berakhir,o.paket,r.berlaku FROM harian_akses a "
    "JOIN harian_order o ON o.id=a.order_id LEFT JOIN harian_refund r ON r.order_id=a.order_id")
_SUMBER_TANPA_REFUND = (
    "SELECT a.id,a.order_id,a.mulai,a.berakhir,o.paket,NULL FROM harian_akses a "
    "JOIN harian_order o ON o.id=a.order_id")


def _ada_tabel(kon, nama: str) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None


def _efektif(baris) -> dict:
    id_akses, order_id, mulai, berakhir, paket, berlaku = baris
    terpotong = berlaku is not None and berlaku < berakhir
    return {"id": id_akses, "order_id": order_id, "mulai": mulai,
            "berakhir": berlaku if terpotong else berakhir, "bulan": h.PAKET[paket].bulan,
            "direfund": berlaku is not None, "terpotong": terpotong}


def baris_efektif(kon, siswa_id: int) -> tuple:
    """Akses anak urut id naik sebagai dict {id, order_id, mulai, berakhir (efektif), bulan, direfund, terpotong}.

    `direfund` = order sudah dicatat refund; `terpotong` = refund memotong akses (berlaku sebelum berakhir).
    Tanpa tabel `harian_akses` = kosong.
    """
    if not _ada_tabel(kon, "harian_akses"):
        return ()
    sumber = _SUMBER_DENGAN_REFUND if _ada_tabel(kon, "harian_refund") else _SUMBER_TANPA_REFUND
    baris = kon.execute(sumber + " WHERE a.siswa_id=? ORDER BY a.id", (siswa_id,)).fetchall()
    return tuple(_efektif(b) for b in baris)


def akhir_run(baris: tuple, waktu: str) -> Optional[str]:
    """Akhir rentang sambung yang aktif pada `waktu` (baku), atau None bila tidak ada akses aktif.

    Aktif = ada baris dengan mulai <= waktu < akhir efektif. Rentang diperpanjang selama baris berikutnya mulai
    tepat di akhirnya (perpanjangan yang sudah disetujui dan menyambung). Celah akibat refund memutus rentang.
    """
    aktif = [b["berakhir"] for b in baris if b["mulai"] <= waktu < b["berakhir"]]
    if not aktif:
        return None
    akhir = max(aktif)
    berubah = True
    while berubah:
        berubah = False
        for b in baris:
            if b["mulai"] == akhir and b["berakhir"] > akhir:
                akhir = b["berakhir"]
                berubah = True
    return akhir


def berakhir_aktif(kon, siswa_id: int, kini) -> Optional[str]:
    """Akhir masa langganan (UTC naif baku) bila anak sedang aktif pada `kini`, selain itu None.

    `kini` boleh str ISO, date, datetime, atau epoch (`harian_langganan_dasar.ke_baku`). Nilainya akhir efektif
    rentang aktif: perpanjangan yang sudah disetujui dan menyambung ikut dihitung.
    """
    return akhir_run(baris_efektif(kon, siswa_id), h.ke_baku(kini))


def dihentikan_refund(kon, siswa_id: int) -> bool:
    """True bila akses TERAKHIR anak (akhir efektif terbesar) dipotong refund; untuk kalimat status saja, tanpa nominal."""
    baris = baris_efektif(kon, siswa_id)
    if not baris:
        return False
    terakhir = max(baris, key=lambda b: (b["berakhir"], b["id"]))
    return terakhir["terpotong"]

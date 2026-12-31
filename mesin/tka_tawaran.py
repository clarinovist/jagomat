"""Boleh tidaknya tawaran Mini Class ikut di halaman bahan TKA orang tua, beserta harga dan tujuannya. Baca-saja.

Tidak ada tawaran bila: sakelar `PAKET_BELAJAR` mati, harga admin tidak terbaca, anak belum ada, atau salah satu anak
sudah punya paket kelas aktif. Galat baca = tanpa tawaran; halaman bahan tetap tampil. Pesan WhatsApp tidak memuat nama,
nilai, atau kode anak.
"""
from __future__ import annotations

import logging
import time
import urllib.parse
from dataclasses import dataclass
from typing import Optional, Sequence

import admin_store
import akses_harian
import funnel_http
import harian_waktu
import jadwal_anak_baca
import jadwal_store
import paket_belajar_gate
import paket_belajar_katalog as katalog

PESAN_WA = "Halo Admin Jagomat, saya dari halaman TKA kelas 6. Saya ingin tanya jadwal Mini Class."
RUTE_PAKET = "/orang-tua/anak/%d/ruang/murid/paket"

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Tawaran:
    paket: katalog.PaketBelajar
    tujuan: str
    lewat_wa: bool


def _ada_paket_aktif(anak: Sequence) -> bool:
    """True juga bila tidak terbaca: lebih baik tidak menawarkan daripada menawarkan yang sudah dibeli."""
    kini = harian_waktu.kini_baku(int(time.time()))
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            return any(jadwal_anak_baca.ada_order_aktif_siswa(kon, a.siswa_id, kini) for a in anak)
    except akses_harian.GALAT_BACA_PAKET as galat:
        _log.warning("status paket untuk tawaran TKA tidak terbaca: %s", type(galat).__name__)
        return True


def untuk(anak: Sequence) -> Optional[Tawaran]:
    """Tawaran untuk orang tua dengan `anak` ini, atau None."""
    if not anak or not paket_belajar_gate.aktif():
        return None
    harga = funnel_http._harga_kelas_aktif()
    if harga is None or _ada_paket_aktif(anak):
        return None
    paket = katalog.paket_dengan_harga(katalog.KODE_MINI, harga[katalog.KODE_MINI])
    dukungan = funnel_http._dukungan()
    if dukungan is None:
        return Tawaran(paket, RUTE_PAKET % anak[0].siswa_id, False)
    return Tawaran(paket, dukungan.whatsapp_url + "?text=" + urllib.parse.quote(PESAN_WA, safe=""), True)

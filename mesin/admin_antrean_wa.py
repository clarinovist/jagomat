"""Butir antrean Hari ini untuk Pesan WhatsApp: hitungan pesan siap kirim (baca-saja, tanpa nama atau nomor).

"Siap kirim" = nomor orang tua dan tautan WhatsApp sama-sama ada, sama dengan lencana menu Pesan WhatsApp.
Galat baca berarti 0 dan jenis galatnya dicatat; antrean Hari ini tidak boleh jatuh karena satu sumber ini.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Tuple

import admin_store
import database
import jadwal_store
import wa_antrean
import wa_antrean_aturan
from admin_antrean_pages import ItemAntrean

_log = logging.getLogger(__name__)
JALUR_PESAN_WA = "/admin/kelas/pesan-wa"
KALIMAT_PESAN_WA = ("Pesan ini siap dikirim lewat WhatsApp admin; server tidak mengirim apa pun. "
                    "Nomor orang tua hanya tampil di halaman Pesan WhatsApp.")


def jumlah_siap(sekarang: float) -> int:
    """Pesan WA yang siap kirim pada detik epoch `sekarang`; sakelar mati atau galat baca = 0."""
    try:
        if not wa_antrean_aturan.aktif():
            return 0
        kini = datetime.fromtimestamp(sekarang, timezone.utc).strftime(wa_antrean.FORMAT)
        with database.buka() as kon_belajar:
            try:
                with jadwal_store.buka(admin_store.BAWAAN) as kon_jadwal:
                    daftar = wa_antrean.antrean(kon_belajar, kon_jadwal, kini)
            except admin_store.StoreBelumSiap:
                daftar = wa_antrean.antrean(kon_belajar, None, kini)
        return sum(1 for item in daftar if item["wa"] and item["tautan_wa"])
    except Exception as galat:  # noqa: BLE001  antrean Hari ini tidak boleh patah karena pesan WA
        _log.warning("Antrean Pesan WA tidak terbaca (%s); butir WA dilewati", type(galat).__name__)
        return 0


def butir(jumlah: int) -> Tuple[ItemAntrean, ...]:
    """Satu baris agregat per antrean (tanpa nama anak, orang tua, atau nomor); kosong bila tidak ada pesan siap."""
    if not jumlah:
        return ()
    return (ItemAntrean("tinjau", "%d pesan WhatsApp siap dikirim" % jumlah, KALIMAT_PESAN_WA,
                        JALUR_PESAN_WA, "Buka Pesan WhatsApp"),)

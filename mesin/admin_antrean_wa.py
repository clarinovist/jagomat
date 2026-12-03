"""Butir antrean Hari ini untuk Pesan WhatsApp: satu baris per pesan yang siap kirim (baca-saja, tanpa nomor).

"Siap kirim" = nomor orang tua dan tautan WhatsApp sama-sama ada, sama dengan lencana menu Pesan WhatsApp.
Baris memuat momen dan nama anak; nomor dan tautan tetap hanya tampil di halaman Pesan WhatsApp.
Galat baca berarti tidak ada baris dan jenis galatnya dicatat; antrean Hari ini tidak boleh jatuh karena satu sumber ini.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Iterable, Tuple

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
LABEL_MOMEN_CADANGAN = "Pesan"


def daftar_siap(sekarang: float) -> Tuple[dict, ...]:
    """Pesan WA siap kirim pada detik epoch `sekarang`; sakelar mati atau galat baca = kosong."""
    try:
        if not wa_antrean_aturan.aktif():
            return ()
        kini = datetime.fromtimestamp(sekarang, timezone.utc).strftime(wa_antrean.FORMAT)
        with database.buka() as kon_belajar:
            try:
                with jadwal_store.buka(admin_store.BAWAAN) as kon_jadwal:
                    daftar = wa_antrean.antrean(kon_belajar, kon_jadwal, kini)
            except admin_store.StoreBelumSiap:
                daftar = wa_antrean.antrean(kon_belajar, None, kini)
        return tuple(item for item in daftar if item["wa"] and item["tautan_wa"])
    except Exception as galat:  # noqa: BLE001  antrean Hari ini tidak boleh patah karena pesan WA
        _log.warning("Antrean Pesan WA tidak terbaca (%s); butir WA dilewati", type(galat).__name__)
        return ()


def jumlah_siap(sekarang: float) -> int:
    """Jumlah pesan siap kirim (lencana menu Pesan WhatsApp)."""
    return len(daftar_siap(sekarang))


def _baris(item: dict) -> ItemAntrean:
    momen = wa_antrean.LABEL.get(item.get("momen"), LABEL_MOMEN_CADANGAN)
    return ItemAntrean("tinjau", "%s · %s" % (momen, item.get("nama") or "Anak"), KALIMAT_PESAN_WA,
                       JALUR_PESAN_WA, "Buka Pesan WhatsApp")


def butir(siap: Iterable[dict]) -> Tuple[ItemAntrean, ...]:
    """Satu baris per pesan siap kirim (momen dan nama anak); kosong bila tidak ada pesan siap."""
    return tuple(_baris(item) for item in siap)

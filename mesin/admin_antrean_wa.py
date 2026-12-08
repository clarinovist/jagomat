"""Butir antrean Hari ini untuk Pesan WhatsApp: satu baris per pesan yang siap kirim (baca-saja, tanpa nomor).

"Siap kirim" = nomor orang tua dan tautan WhatsApp sama-sama ada, sama dengan lencana menu Pesan WhatsApp.
Baris memuat momen dan nama anak; nomor dan tautan tetap hanya tampil di halaman Pesan WhatsApp.
Galat baca berarti tidak ada baris dan jenis galatnya dicatat; antrean Hari ini tidak boleh jatuh karena satu sumber ini.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Iterable, Optional, Tuple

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


DETIK_PER_JAM = 3600
JAM_PER_HARI = 24


def _umur_jam(waktu, sekarang: Optional[float]) -> Optional[int]:
    """Jam sejak pesan masuk antrean (ledger UTC naif, sama dengan "masuk" di halaman Pesan WhatsApp).

    Tanpa `sekarang`, waktu kosong/tak sah, atau waktu di masa depan = None (umur tidak ditampilkan)."""
    if sekarang is None or not waktu:
        return None
    try:
        awal = datetime.strptime(str(waktu)[:19], wa_antrean.FORMAT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    detik = sekarang - awal.timestamp()
    return None if detik < 0 else int(detik // DETIK_PER_JAM)


def _baris(item: dict, sekarang: Optional[float] = None) -> ItemAntrean:
    momen = wa_antrean.LABEL.get(item.get("momen"), LABEL_MOMEN_CADANGAN)
    jam = _umur_jam(item.get("waktu"), sekarang)
    return ItemAntrean("tinjau", "%s · %s" % (momen, item.get("nama") or "Anak"), KALIMAT_PESAN_WA,
                       JALUR_PESAN_WA, "Kirim", umur_hari=None if jam is None else jam // JAM_PER_HARI,
                       umur_jam=jam)


def butir(siap: Iterable[dict], sekarang: Optional[float] = None) -> Tuple[ItemAntrean, ...]:
    """Satu baris per pesan siap kirim (momen dan nama anak, umur sejak masuk); kosong bila tidak ada pesan siap."""
    return tuple(_baris(item, sekarang) for item in siap)

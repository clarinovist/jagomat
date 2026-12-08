"""Jam spesifik tiap calon guru pada form kunci Private (hanya baca, untuk tampilan Penempatan ikut mockup).

Calon yang boleh dipilih tetap ditentukan `oto.calon_manual`; modul ini hanya menambah keterangan jam.
Keputusan tetap di `oto.kunci_order`, yang memeriksa ulang guru pilihan admin di dalam transaksi.
"""
from typing import Dict, List, Sequence

import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_private_pola_aturan as pola
import kapasitas

PANJANG_NAMA_HARI = 3  # "Kam", "Sab" seperti mockup


def label_jam_pendek(pilihan) -> str:
    """Pilihan jam seperti mockup, mis. "Kam 16.00 & Sab 16.00" (hari tiga huruf, jam dengan titik)."""
    jam = pilihan.jam.replace(":", ".")
    return "%s %s & %s %s" % (pola.NAMA_HARI[pilihan.hari_a][:PANJANG_NAMA_HARI], jam,
                              pola.NAMA_HARI[pilihan.hari_b][:PANJANG_NAMA_HARI], jam)


def jam_per_calon(kon, order_id: str, kini: str, pilihan: Sequence) -> Dict[str, List[str]]:
    """Guru -> label jam pilihan yang belum penuh tempat guru itu kosong di semua pertemuan. Hanya baca."""
    peta = oto._peta_di(kon, kini, order_id)  # peta kapasitas yang sama dengan calon_manual (tanpa tulis)
    hasil: Dict[str, List[str]] = {}
    for p in pilihan:
        if p.status == oto.STATUS_PENUH:
            continue
        rencana = oto.rencana(p.hari_a, p.hari_b, p.jam, kini)
        for guru in kapasitas.guru_kosong_semua(peta, rencana, dsr.MENIT_SESI):
            hasil.setdefault(guru, []).append(label_jam_pendek(p))
    return hasil

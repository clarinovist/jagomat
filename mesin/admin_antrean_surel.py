"""Butir antrean "Hari ini" untuk email orang tua (baca-saja); paling banyak satu, yang terparah.

Urutan: pengiriman mati (kunci kosong padahal ada yang harus dikirim), jatah habis, lalu ada kiriman gagal 24 jam.
Galat apa pun = tanpa butir (dicatat jenisnya saja), supaya papan "Hari ini" tidak ikut gagal.
"""
from __future__ import annotations

import logging
from typing import Optional, Tuple

import admin_surel_ortu as baca
from admin_antrean_pages import ItemAntrean

_log = logging.getLogger(__name__)

JALUR = "/admin/email"
CTA = "Lihat email"
JUDUL_MATI = "Email orang tua tidak terkirim"
KALIMAT_MATI = "Pengiriman mati karena kunci Resend belum dipasang, padahal ada alamat atau email yang menunggu."
JUDUL_JATAH = "Jatah email hari ini habis"
KALIMAT_JATAH = "Email yang tersisa menunggu sampai jatah 24 jam berkurang."
JUDUL_GAGAL = "%d email orang tua gagal dikirim"
KALIMAT_GAGAL = "Gagal dalam 24 jam terakhir. Buka halaman Email untuk melihat jenis dan akunnya."


def _butir(angka: baca.Angka, kunci: bool) -> Optional[ItemAntrean]:
    if not kunci and (angka.antre or angka.alamat_tersimpan):
        return ItemAntrean("penting", JUDUL_MATI, KALIMAT_MATI, JALUR, CTA)
    if angka.jatah_habis:
        return ItemAntrean("penting", JUDUL_JATAH, KALIMAT_JATAH, JALUR, CTA)
    if angka.gagal_sehari:
        return ItemAntrean("tinjau", JUDUL_GAGAL % angka.gagal_sehari, KALIMAT_GAGAL, JALUR, CTA)
    return None


def butir(sekarang) -> Tuple[ItemAntrean, ...]:
    try:
        item = _butir(baca.baca_angka(sekarang), baca.kunci_terpasang())
    except Exception as galat:  # noqa: BLE001 - pantauan email tidak boleh menggagalkan antrean admin
        _log.warning("antrean email orang tua tidak terbaca: %s", type(galat).__name__)
        return ()
    return () if item is None else (item,)

"""Tujuan kembali layar sesi guru di Panel Guru v2 (P3 tahap 3d).

URL tujuan dihitung server dari principal dan siswa sesi, bukan dari parameter klien. Modul ini hanya memilih
salah satu dari dua pola tetap (profil anak atau order Private); akses ke rute tujuan tetap dijaga rute itu sendiri.
Impor modul guru dilakukan lazy agar tidak membuat siklus impor.
"""
from __future__ import annotations

import logging
import sqlite3
import urllib.parse
from typing import Callable, Optional

import admin_store_core

_log = logging.getLogger(__name__)
PERAN_GURU = "guru"
_GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError)


def _layak(principal, siswa_id) -> bool:
    if type(siswa_id) is not int or siswa_id < 1:
        return False
    if principal is None or principal.peran != PERAN_GURU:
        return False
    import guru_murid_http
    import guru_panel_http
    if not guru_panel_http.v2_aktif():
        return False
    return guru_murid_http.aktif()


def _order_private_aktif(principal, siswa_id: int) -> Optional[str]:
    """Order Private aktif milik guru ini untuk anak ini (sama dengan penjaga rute order). Galat baca -> None."""
    import admin_store
    import guru_jadwal_http
    import guru_murid_baca
    import jadwal_private_dasar
    import jadwal_store
    import schema_jadwal
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            murid = guru_murid_baca.murid_saya(kon, principal.id_akun, guru_jadwal_http._kini())
    except _GALAT_BACA + (jadwal_private_dasar.GalatJadwalPrivate,) as galat:
        _log.warning("tujuan kembali: jadwal tidak terbaca: %s", type(galat).__name__)
        return None
    return next(
        (m["order_id"] for m in murid
         if m["siswa_id"] == siswa_id and m["paket"] == schema_jadwal.KODE_PAKET_PRIVATE),
        None,
    )


def profil_v2(principal, siswa_id) -> Optional[str]:
    """URL dasar profil v2 yang boleh dipakai guru ini; None bila tampilan lama yang berlaku."""
    if not _layak(principal, siswa_id):
        return None
    order_id = _order_private_aktif(principal, siswa_id)
    if order_id is not None:
        return "/guru/murid/%s" % order_id
    return "/guru/anak/%d" % siswa_id


def tujuan(principal, siswa_id, pesan: str = "", sorot=None) -> Optional[str]:
    """Tab Latihan & Diagnosis di profil v2, dengan pesan dan sorot bila ada; None = URL lama dipakai."""
    profil = profil_v2(principal, siswa_id)
    if profil is None:
        return None
    url = "%s?tab=diagnosis" % profil
    if pesan:
        url += "&pesan=" + urllib.parse.quote(pesan)
    if sorot is not None:
        url += "&sorot=%d" % int(sorot)
    return url


def bungkus_v2(principal, aktif: str = "/guru/murid") -> Callable[[str, str], Optional[bytes]]:
    """Pembungkus isi layar ke shell Panel Guru v2 (`aktif` = item menu yang ditandai); None dari pembungkus = tampilan lama."""

    def _bungkus(judul: str, isi_html: str) -> Optional[bytes]:
        import guru_murid_http
        import guru_panel_http
        import guru_v2_shell
        try:
            menu = guru_murid_http._menu_v2(principal)
            nama = guru_panel_http._nama_guru(principal)
            wa = guru_panel_http._wa_guru(principal)
        except _GALAT_BACA as galat:
            _log.warning("layar sesi v2: menu tidak terbaca: %s", type(galat).__name__)
            return None
        return guru_v2_shell.halaman(aktif, menu, isi_html, judul=judul, nama=nama, wa=wa)

    return _bungkus

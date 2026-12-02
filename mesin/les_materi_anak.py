"""Halaman ringkasan materi pertemuan terlewat untuk anak: `GET /murid/les/pertemuan/<ke>`.

Hanya menampilkan tanggal, judul pertemuan, nama topik, sapaan guru, dan tombol kembali ke beranda. Catatan guru,
jurnal lain, kehadiran anak lain, kunci, jawaban, dan data orang tua tidak pernah dirender.
"""
from __future__ import annotations

import html
import logging
import re
import sqlite3
from typing import Optional

import admin_store
import admin_store_core
import brand
import guru_tugas_aturan
import jadwal_anak_kartu
import jadwal_anak_baca
import jadwal_store
import les_anak_style_r6
import les_anak_teks as teks
import paket_belajar_gate
import perjalanan_les_kartu as pk
import pesanan_alur
import tugas_anak_pages

_log = logging.getLogger(__name__)
POLA_RUTE = re.compile(r"/murid/les/pertemuan/([1-8])")


def _sapaan_guru_paket(akun_id: str, siswa_id: int, kini: str) -> str:
    """Sapaan 'Kak <nama>' dari penempatan aktif anak, atau 'gurumu' bila nama guru tidak tersedia."""
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            penempatan = jadwal_anak_baca.penempatan_terbaru(kon, akun_id, siswa_id, kini)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError):
        return "gurumu"
    if not penempatan or not penempatan.get("guru_id"):
        return "gurumu"
    nama = jadwal_anak_kartu.nama_guru(penempatan["guru_id"])
    return teks.sapaan_guru(nama) if nama else "gurumu"


def halaman(akun_id: Optional[str], siswa_id: int, ke: int, kini: Optional[str] = None) -> Optional[bytes]:
    """Render halaman ringkasan materi pertemuan ke-N, atau None (pemanggil memberi 404 identik)."""
    if (akun_id is None or not guru_tugas_aturan.guru_tugas_aktif()
            or not paket_belajar_gate.aktif() or not 1 <= ke <= 8):
        return None
    waktu = pesanan_alur.waktu_sekarang() if kini is None else kini
    try:
        paket = pk.paket_anak(akun_id, siswa_id, waktu)
    except pk.GALAT_BACA as galat:
        _log.warning("ringkasan materi pertemuan dilewati: %s", type(galat).__name__)
        return None
    if not paket or not paket.get("titik"):
        return None
    titik = next((t for t in paket["titik"] if int(t["ke"]) == ke), None)
    if titik is None or not titik.get("sudah_mulai") or not titik.get("topik"):
        return None
    if titik.get("hadir") not in (pk.TIDAK_HADIR, pk.IZIN):  # hanya pertemuan terlewat (review keamanan #2)
        return None
    tanggal = teks.hari_tanggal_wib(titik["mulai"])
    sapaan = _sapaan_guru_paket(akun_id, siswa_id, waktu)
    topbar_kanan = f'<span class="la-topbar-anak"><b>Pertemuan {ke}</b><span>{html.escape(tanggal)}</span></span>'
    isi = (f'<style>{les_anak_style_r6.GAYA}</style>'
           f'<header class="la-sapa">{brand.maskot("menyapa", 96, kelas="la-sapa-maskot")}'
           f'<div><h1 id="judul-tugas">Materi pertemuan {ke}</h1>'
           f'<p class="la-sapa-meta">{html.escape(tanggal)}</p></div></header>'
           '<section class="la-materi-kartu" aria-label="Ringkasan materi">'
           '<span class="la-materi-alis">Yang dipelajari</span>'
           f'<h2 class="la-materi-topik">{html.escape(titik["topik"])}</h2>'
           '</section>'
           '<div class="la-info"><p>Kamu tidak ikut pertemuan ini. Tanyakan bagian yang belum jelas ke '
           f'{html.escape(sapaan)} di les berikutnya, ya.</p></div>'
           '<a class="la-btn teal" href="/murid">Kembali ke beranda</a>')
    return tugas_anak_pages.bungkus_halaman(
        f"Materi pertemuan {ke}", isi, kembali="/murid", label_kembali="Beranda", topbar_kanan=topbar_kanan)

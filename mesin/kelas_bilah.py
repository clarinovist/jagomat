"""Bilah atas produk untuk layar alur pembelian kelas (Pilih, Ringkasan, Terdaftar, dan kartu jadwal di /murid/paket).

Hanya string: pasangan (baris tebal, baris kedua) untuk `kelas_pages.bungkus_alur`, yang merender logo dan escape lewat
`pesanan_murid_pages.topbar_pembayaran`. Tanpa DB dan HTTP.
"""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

import paket_belajar_katalog as k

LABEL_PRODUK = {k.KODE_PRIVATE: "Kelas private", k.KODE_MINI: "Mini Class"}
COPY_UNTUK = "Untuk %s"
COPY_ANAK_CADANGAN = "anak"


def untuk_nama(nama_anak: str) -> str:
    """'Untuk Raka'; tanpa nama anak = 'Untuk anak'."""
    return COPY_UNTUK % (nama_anak or COPY_ANAK_CADANGAN)


def label_produk(kode: str, nama_anak: str = "") -> str:
    """'Mini Class · Raka'; tanpa nama anak hanya label produk. Kode tanpa label memakai nama paket katalog."""
    label = LABEL_PRODUK.get(kode) or k.ambil(kode).nama
    return f"{label} · {nama_anak}" if nama_anak else label


def bilah_pilih(nama_anak: str, pilihan_jadwal: Sequence, menunggu_kelompok: bool,
                privat: str) -> Optional[Tuple[str, str]]:
    """Bilah halaman Pilih paket bila kartu jadwal tampil: kartu Mini mengalahkan Private; None = bilah murid bawaan."""
    if pilihan_jadwal or menunggu_kelompok:
        return LABEL_PRODUK[k.KODE_MINI], untuk_nama(nama_anak)
    if privat:
        return LABEL_PRODUK[k.KODE_PRIVATE], untuk_nama(nama_anak)
    return None

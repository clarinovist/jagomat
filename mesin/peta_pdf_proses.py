"""Penjaga bagian proses PDF Peta Kemampuan (F6).

Laporan versi 3 ke atas menyimpan butir per soal (`soal`); laporan versi 1 dan 2 tidak. Bagian yang bergantung pada
butir itu (hitungan soal benar, perilaku belajar, cara mengerjakan) tidak digambar untuk laporan lama dan tidak diisi
nilai bawaan. Renderer web v3 juga hanya dipanggil untuk versi 3 dan 4 (peta_laporan_ortu_pages).
"""
from __future__ import annotations


def punya_proses(isi: dict) -> bool:
    """True bila snapshot menyimpan butir per soal, seperti laporan versi 3 ke atas."""
    return "soal" in isi

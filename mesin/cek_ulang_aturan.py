"""Gerbang rilis cek ulang gratis setelah paket + Laporan Perkembangan (Fase 2, keputusan Pemilik P4).

`CEK_ULANG_AKTIF` False = rute `/murid/cek-ulang*` 404 identik, tombol cek ulang tidak tampil, kartu Laporan Perkembangan
tidak dirender, dan tidak ada baca/tulis tabel `cek_ulang`. Juga butuh gerbang tugas guru (paket selesai diturunkan dari
pertemuan les), sakelar paket belajar, dan sakelar funnel (layar cek anak `/mulai/<token>` hanya hidup bersama funnel).
"""
from __future__ import annotations

import funnel_flag
import guru_tugas_aturan
import paket_belajar_gate

CEK_ULANG_AKTIF = True


def aktif() -> bool:
    if not CEK_ULANG_AKTIF:
        return False
    import pengaturan_les
    return (pengaturan_les.nilai("cek_ulang_aktif") is True and guru_tugas_aturan.guru_tugas_aktif()
            and paket_belajar_gate.aktif() and funnel_flag.funnel_aktif())

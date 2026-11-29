"""Gerbang rilis antrean "Pesan WhatsApp" admin (Fase 3, keputusan Pemilik P2: semi-otomatis, tanpa vendor).

`WA_ANTREAN_AKTIF` False = rute `/admin/kelas/pesan-wa` 404 identik (juga untuk admin), tautan menu tidak tampil, dan
tidak ada baca/tulis tabel `wa_terkirim`.
"""
from __future__ import annotations

WA_ANTREAN_AKTIF = True


def aktif() -> bool:
    """Konstanta kode DAN sakelar admin Pengaturan les."""
    if not WA_ANTREAN_AKTIF:
        return False
    import pengaturan_les
    return pengaturan_les.nilai("wa_antrean_aktif") is True

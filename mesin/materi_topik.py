"""Pemetaan topik jurnal pertemuan -> materi cek (kunci `cek_materi.urutan_materi(kelas)`); modul data murni.

Dipakai label "Cocok dengan Peta Kemampuan" (`kelompok_cocok`) dan "Dilatih di sesi N–M" Laporan Perkembangan.
Sumber: blueprint kelas anak (`cek_materi.BLUEPRINT`: template -> materi) dan pemilik template
(`topics.pemilik_template`: template -> topik). Satu topik bisa jatuh ke lebih dari satu materi (mis. Berhitung
kelas 4 = bilangan dan pecahan); semuanya dikembalikan. Topik `lainnya`, topik tanpa template blueprint, dan topik
wadah blueprint sendiri (`cek-blueprint`, pemilik template khusus cek) = kosong: tidak pernah menebak.
"""
from __future__ import annotations

from typing import FrozenSet, Optional

TOPIK_WADAH_BLUEPRINT = "cek-blueprint"


def materi_untuk_topik(topik_id: str, kelas: Optional[int] = None) -> FrozenSet[str]:
    """Kunci materi untuk satu topik. `kelas` ber-blueprint = hanya blueprint kelas itu; selain itu semua blueprint."""
    import cek_materi
    import topics
    if not isinstance(topik_id, str) or topik_id == TOPIK_WADAH_BLUEPRINT:
        return frozenset()
    sumber = (cek_materi.BLUEPRINT[kelas],) if kelas in cek_materi.BLUEPRINT else tuple(cek_materi.BLUEPRINT.values())
    return frozenset(materi for baris in sumber for _, materi, template in baris
                     if topics.pemilik_template(template) == topik_id)

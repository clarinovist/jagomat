"""Data usulan jadwal tetap yang menunggu untuk kartu "Perlu keputusan" di Ketersediaan guru (baca-saja).

Per guru aktif: keterangan usulan (mulai, selisih, sesi terdampak dari `guru_jadwal_tetap_dampak`) dan token putus
bila ada sesi berkuki. Setujui/Tolak memakai form putus halaman guru (`admin_jadwal_tetap_http`) dengan `kembali=kapasitas`."""
from __future__ import annotations

from typing import List, Mapping, Optional

import admin_jadwal_tetap_http as ajt
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as tetap


def data(sesi: Optional[str], principal, guru_map: Mapping[str, str]) -> List[dict]:
    """Usulan menunggu milik guru aktif, urut nama guru, dengan keterangan dan token (None tanpa sesi berkuki)."""
    hasil = []
    for guru, menunggu in tetap.menunggu_semua().items():
        if guru not in guru_map:
            continue
        versi = tetap.versi(guru)
        lini = aturan.linimasa(versi) if versi else ()
        token = None if sesi is None else ajt.token_putus(principal, sesi, menunggu["usulan_id"])
        hasil.append({**menunggu, **ajt.keterangan_usulan(guru, menunggu, lini), "guru": guru,
                      "nama": guru_map[guru], "token": token})
    return sorted(hasil, key=lambda x: x["nama"].casefold())

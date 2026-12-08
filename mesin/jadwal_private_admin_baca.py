"""Baca saja untuk layar admin Jadwal Private (mockup L.private): pilihan jam tiap pengajuan pola dan order slot terisi.

Tanpa tulis. Koneksi admin (`kon`) dibuka pemanggil; DB private dibaca lewat `jadwal_private_dasar.dengan_baca`.
Aturan jam sama dengan tawaran admin (`jadwal_private_tawar`), hanya saja jam pilihan orang tua juga diperiksa.
"""
from __future__ import annotations

from typing import Dict, Mapping, Sequence

import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_private_tawar as jtw
import paket_belajar_katalog as katalog
import schema_jadwal

TABEL_PENGAJUAN = "private_pengajuan"
STATUS_DISETUJUI = "disetujui"


def _jam_pola_kosong(kon, pola, guru_id: str, kini: str, linimasa) -> bool:
    """Jam pilihan orang tua (`pola.jam`) masih kosong untuk guru ini. Syarat order sama dengan `jtw.kandidat`."""
    fakta = bc.fakta_order(kon, pola.order_id, kini)
    if not fakta.aktif or fakta.berjadwal or fakta.terhalang or fakta.batas is None or kini >= fakta.batas:
        return False
    menit = katalog.ambil(schema_jadwal.KODE_PAKET_PRIVATE).menit
    return jtw._chip(kon, pola, guru_id, pola.jam, kini, fakta.batas, linimasa, menit) is not None


def pilihan_pola(kon, pola_list: Sequence, guru_ids: Sequence[str], kini: str,
                 linimasa: Mapping[str, object]) -> Dict[int, dict]:
    """{pola_id: {"bisa": guru yang jam pilihan masih kosong, "chips": {guru: jam kosong}}} (baca saja).

    `linimasa` = {guru_id: jadwal tetap guru}; guru tanpa entri dianggap tanpa batas jadwal tetap.
    """
    hasil: Dict[int, dict] = {}
    for pola in pola_list:
        bisa = tuple(g for g in guru_ids if _jam_pola_kosong(kon, pola, g, kini, linimasa.get(g)))
        chips = {g: jtw.kandidat(kon, pola, g, kini, linimasa.get(g)) for g in guru_ids}
        hasil[pola.id] = {"bisa": bisa, "chips": chips}
    return hasil


def order_per_slot(slot_ids: Sequence[int]) -> Dict[int, str]:
    """{slot_id: order_id} untuk pengajuan yang sudah disetujui (status "terisi" di layar admin). Baca saja."""
    if not slot_ids:
        return {}

    def baca(kon) -> Dict[int, str]:
        if not dsr.ada_tabel(kon, TABEL_PENGAJUAN):
            return {}
        tanda = ", ".join("?" * len(slot_ids))
        baris = kon.execute("SELECT slot_id, order_id FROM %s WHERE status=? AND slot_id IN (%s)"
                            % (TABEL_PENGAJUAN, tanda), (STATUS_DISETUJUI, *slot_ids)).fetchall()
        return {int(b["slot_id"]): b["order_id"] for b in baris}

    return dsr.dengan_baca(None, baca, {})

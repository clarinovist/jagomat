"""Panel samping Lomba guru per anak (T4b-C, C3/C4): data satu anak untuk satu event, dan alamat panel.

Anak hanya dibuka bila ada di `HalamanLomba.ditugaskan` (penugasan aktif ke event yang dipilih, aktif atau arsip).
Di luar itu `muat` mengembalikan None dan pemanggil menjawab 404 identik. Riwayat sesi dibaca lewat `contest_results`
dengan `paket_id` event yang dibuka: sesi event lain tidak ikut.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional, Tuple

import contest_assignment_store as AS
import contest_guru_pages as H
import contest_paket as PK
import contest_results as R
import guru_lomba_baca as baca

_POLA_ID = re.compile(r"[1-9][0-9]{0,9}")


@dataclass(frozen=True)
class PanelAnak:
    anak: baca.AnakLomba
    event_id: str
    paket: PK.PaketLomba
    aktif: bool                          # event aktif: form Atur tampil; arsip hanya baca
    penugasan: Optional[AS.Penugasan]    # baris penugasan anak ke event ini (nilai bawaan form)
    progres: R.Progres
    sering: Tuple[R.JenisSering, ...] = ()   # paling sering salah, hanya dari sesi event ini


def ada_anak(data: baca.HalamanLomba, siswa_id: int) -> bool:
    return any(a.siswa_id == siswa_id for a in data.ditugaskan)


def muat(kon, data: baca.HalamanLomba, mentah: str, epoch: int) -> Optional[PanelAnak]:
    """Panel untuk anak `mentah` (id ASCII) bila ada di daftar event ini; None bila tidak sah atau tidak ditugaskan."""
    if _POLA_ID.fullmatch(mentah) is None:
        return None
    siswa_id = int(mentah)
    anak = next((a for a in data.ditugaskan if a.siswa_id == siswa_id), None)
    if anak is None:
        return None
    return PanelAnak(
        anak=anak, event_id=data.event_id, paket=data.paket, aktif=data.aktif,
        penugasan=AS.ambil_event(kon, siswa_id, data.event_id),
        progres=R.progres(kon, siswa_id, epoch, paket_id=data.event_id),
        sering=R.jenis_sering_salah(kon, siswa_id, epoch, paket_id=data.event_id))


def alamat_panel_anak(kon, principal, siswa_id: int, epoch: int, baku: str) -> Optional[str]:
    """C4: alamat panel anak di event AKTIF yang ada padanya; None bila tidak ada (halaman Latihan lama tetap dipakai)."""
    for event_id, _ in baca.penugasan_guru_aktif(kon, [siswa_id]):
        data = baca.muat_halaman(kon, principal, epoch, baku, event_id)
        if data is not None and data.aktif and ada_anak(data, siswa_id):
            return H.alamat_panel(event_id, siswa_id)
    return None

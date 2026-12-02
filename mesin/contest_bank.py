"""Bank soal Mode Lomba (P7g-1): bank = konstanta kode di atas katalog template, bukan tabel.

Satu bank sekarang (`lomba_level_1`): seluruh katalog `contest_templates.katalog()`. Angka (jumlah jenis, pilihan ganda
dan isian, sebaran topik) selalu DIHITUNG dari katalog saat dipanggil, tidak pernah ditulis tangan, jadi tidak bisa
basi bila template ditambah. `lomba_event.bank_id` NULL berarti bank bawaan (event lama sebelum P7g).
Bank tidak punya label kelas (keputusan 3 Des 2026): kelas peserta diatur per event (KP-17).
Murni: tanpa I/O; jumlah event pemakai dihitung pemanggil.
"""
from __future__ import annotations

from typing import Dict, Iterable, Optional, Tuple

import contest_core as C

BANK_BAWAAN = "lomba_level_1"
BANK_LOMBA: Dict[str, str] = {BANK_BAWAAN: "Lomba Level 1"}
LABEL_TOPIK_BANK = {"bilangan": "Bilangan", "operasi": "Operasi", "pengukuran": "Pengukuran", "bangun": "Bangun"}


def bank_sah(bank_id) -> bool:
    return type(bank_id) is str and bank_id in BANK_LOMBA


def bank_efektif(bank_id: Optional[str]) -> str:
    """Bank yang berlaku untuk nilai kolom `lomba_event.bank_id` (NULL = bawaan)."""
    return BANK_BAWAAN if bank_id is None else bank_id


def _katalog(bank_id: str) -> Tuple[C.Template, ...]:
    if not bank_sah(bank_id):
        raise KeyError(bank_id)
    import contest_templates
    return contest_templates.katalog()


def ringkas(bank_id: str) -> dict:
    """Jenis soal, pilihan ganda, isian, dan sebaran per topik (urutan `C.TOPIK`) untuk satu bank."""
    katalog = _katalog(bank_id)
    sebaran = tuple((t, sum(1 for x in katalog if x.topik == t)) for t in C.TOPIK)
    return {
        "id": bank_id, "nama": BANK_LOMBA[bank_id], "jenis": len(katalog),
        "pg": sum(1 for x in katalog if x.jenis == C.JENIS_PG),
        "isian": sum(1 for x in katalog if x.jenis == C.JENIS_ISIAN),
        "sebaran": sebaran,
    }


def pemakaian(bank_event: Iterable[Optional[str]]) -> Dict[str, int]:
    """Jumlah event per bank dari daftar nilai `bank_id` event (NULL dihitung ke bank bawaan)."""
    hasil = {b: 0 for b in BANK_LOMBA}
    for bank_id in bank_event:
        efektif = bank_efektif(bank_id)
        if efektif in hasil:
            hasil[efektif] += 1
    return hasil

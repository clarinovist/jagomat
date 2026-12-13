"""Bank soal Mode Lomba (P7g-1): bank = konstanta kode di atas katalog template, bukan tabel.

Dua bank: `lomba_level_1` (seluruh template Level 1) dan `lomba_level_2` (pengembangan, keputusan Pemilik 13 Des 2026).
Pool Level 2 = template Level 2 untuk topik yang sudah punya minimal `MIN_JENIS_TOPIK_L2` jenis Level 2, ditambah
template Level 1 untuk topik yang belum dikembangkan, jadi Latihan dan Simulasi tetap bisa dirakit (sebaran 4 topik)
selama pengembangan berjalan bertahap. Angka (jumlah jenis, pilihan ganda dan isian, sebaran topik) selalu DIHITUNG dari
pool saat dipanggil, tidak pernah ditulis tangan. `lomba_event.bank_id` NULL berarti bank bawaan (event lama sebelum P7g).
Bank tidak punya label kelas (keputusan 3 Des 2026): kelas peserta diatur per event (KP-17).
Murni: tanpa I/O; jumlah event pemakai dihitung pemanggil, bank event dibaca `contest_event.bank`.
"""
from __future__ import annotations

from typing import Dict, Iterable, Optional, Tuple

import dataclasses
import os

import contest_core as C
import contest_format_bank as FB

BANK_BAWAAN = C.BANK_LEVEL_1
BANK_LEVEL_2 = C.BANK_LEVEL_2
BANK_OSN_K = FB.BANK_OSN_K
BANK_OSN_P = FB.BANK_OSN_P
# Bank program (OSN): bisa dipilih admin untuk event. Format, skor, dan pool diturunkan dari `contest_format_bank`.
BANK_PROGRAM: Dict[str, str] = {
    BANK_OSN_K: "Persiapan OSN-K (30 pilihan ganda)",
    BANK_OSN_P: "Persiapan OSN-P (20 isian singkat)",
}
BANK_LOMBA: Dict[str, str] = {BANK_BAWAAN: "Lomba Level 1", BANK_LEVEL_2: "Lomba Level 2 (pengembangan)",
                              **BANK_PROGRAM}
# Bank kelas SASMO (5 pilihan A-E). Ada di kode tetapi hanya bisa dipilih bila sakelar env hidup (bawaan MATI,
# keputusan orkestrator 13 Des 2026): image live/recovery sebelum rilis ini crash pada hasil sesi 5 pilihan, jadi
# sakelar baru boleh dinyalakan setelah pin recovery maju ke rilis yang membawa 5 pilihan.
SAKELAR_SASMO = "OSN_LOMBA_SASMO"
BANK_SASMO_PROGRAM: Dict[str, str] = {
    bank: f"Simulasi SASMO kelas {bank[-1]} (25 soal)" for bank in C.BANK_SASMO_KELAS
}


def sasmo_aktif() -> bool:
    """Sakelar env `OSN_LOMBA_SASMO` (dibaca saat dipakai): hanya "1" yang menghidupkan."""
    return os.environ.get(SAKELAR_SASMO, "").strip() == "1"


def daftar_bank() -> Dict[str, str]:
    """Bank yang bisa dipilih admin sekarang: `BANK_LOMBA`, ditambah bank SASMO bila sakelarnya hidup."""
    return {**BANK_LOMBA, **BANK_SASMO_PROGRAM} if sasmo_aktif() else dict(BANK_LOMBA)


LABEL_TOPIK_BANK = {"bilangan": "Bilangan", "operasi": "Operasi", "pengukuran": "Pengukuran", "bangun": "Bangun"}


def label_topik(topik: str) -> str:
    """Label topik untuk ringkasan bank di admin (Corexis dan program)."""
    return LABEL_TOPIK_BANK.get(topik) or C.LABEL_TOPIK.get(topik, topik)
# Bank event OSN -> jenis soal template `osn` yang dipakai (OSN-K pilihan ganda, OSN-P isian singkat).
_JENIS_BANK_OSN = {BANK_OSN_K: C.JENIS_PG, BANK_OSN_P: C.JENIS_ISIAN}
MIN_JENIS_TOPIK_L2 = 6    # Simulasi: 9 soal per topik, satu jenis paling banyak dua kali, perlu cukup PG dan isian


def bank_sah(bank_id) -> bool:
    return type(bank_id) is str and bank_id in daftar_bank()


def bank_dikenal(bank_id) -> bool:
    """Bank yang punya pool (sama dengan bank event yang sah)."""
    return bank_sah(bank_id)


def bank_efektif(bank_id: Optional[str]) -> str:
    """Bank yang berlaku untuk nilai kolom `lomba_event.bank_id` (NULL = bawaan)."""
    return BANK_BAWAAN if bank_id is None else bank_id


def topik_berkembang() -> Tuple[str, ...]:
    """Topik (urutan `C.TOPIK`) yang di bank Level 2 sudah memakai template Level 2."""
    import contest_templates
    level2 = contest_templates.katalog(BANK_LEVEL_2)
    return tuple(t for t in C.TOPIK if sum(1 for x in level2 if x.topik == t) >= MIN_JENIS_TOPIK_L2)


def pool(bank_id: str) -> Tuple[C.Template, ...]:
    """Template yang dipakai perakit sesi untuk bank ini, terurut menurut id. Bank asing -> KeyError."""
    if not bank_dikenal(bank_id):
        raise KeyError(bank_id)
    import contest_templates
    if bank_id in _JENIS_BANK_OSN:
        # Template milik bank `osn` ditandai ulang ke bank event supaya perakit membaca format OSN-K/OSN-P.
        return tuple(dataclasses.replace(t, bank=bank_id) for t in contest_templates.katalog(C.BANK_OSN)
                     if t.jenis == _JENIS_BANK_OSN[bank_id])
    if bank_id in BANK_SASMO_PROGRAM:
        return contest_templates.katalog(bank_id)
    level1 = contest_templates.katalog(BANK_BAWAAN)
    if bank_id == BANK_BAWAAN:
        return level1
    maju = topik_berkembang()
    hasil = [t for t in contest_templates.katalog(BANK_LEVEL_2) if t.topik in maju]
    hasil += [t for t in level1 if t.topik not in maju]
    return tuple(sorted(hasil, key=lambda t: t.id))


def ringkas(bank_id: str) -> dict:
    """Jenis soal, pilihan ganda, isian, dan sebaran per topik (urutan `C.TOPIK`) untuk satu bank."""
    katalog = pool(bank_id)
    sebaran = tuple((t, sum(1 for x in katalog if x.topik == t)) for t in FB.format_untuk_bank(bank_id).topik)
    return {
        "id": bank_id, "nama": daftar_bank()[bank_id], "jenis": len(katalog),
        "pg": sum(1 for x in katalog if x.jenis == C.JENIS_PG),
        "isian": sum(1 for x in katalog if x.jenis == C.JENIS_ISIAN),
        "sebaran": sebaran,
    }


def pemakaian(bank_event: Iterable[Optional[str]]) -> Dict[str, int]:
    """Jumlah event per bank dari daftar nilai `bank_id` event (NULL dihitung ke bank bawaan)."""
    hasil = {b: 0 for b in daftar_bank()}
    for bank_id in bank_event:
        efektif = bank_efektif(bank_id)
        if efektif in hasil:
            hasil[efektif] += 1
    return hasil

"""Pembantu template Bank Soal OSN SD (bank template `osn`, id berawalan `osn_`): soal buatan Jagomat bergaya OSN.

Satu konsep didaftarkan sebagai dua template sekeluarga: pilihan ganda `osn_<nama>` (untuk OSN-K) dan isian
`osn_<nama>_isian` (untuk OSN-P) bila kuncinya bilangan bulat positif. Keduanya memakai sampler, inti soal, dan
verifikator yang sama; verifikator menghitung ulang kunci dengan cara kedua (enumerasi/simulasi), bukan rumus inti.
Keputusan Pemilik 13 Des 2026: bukan salinan naskah Puspresnas. Murni: tanpa DB, berkas, jaringan, atau acak global.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Sequence

import contest_core as C

BANK = C.BANK_OSN
AKHIRAN_ISIAN = "_isian"


@dataclass(frozen=True)
class Inti:
    """Isi soal yang sama untuk versi pilihan ganda dan isian."""

    teks: str
    kunci: str
    pengecoh: Sequence[C.Pengecoh]
    pembahasan: Sequence[str]
    svg: str = ""


def nama_anak(p: Mapping) -> str:
    return C.NAMA_ANAK[p["nama"] % len(C.NAMA_ANAK)]


def angka(n: int) -> str:
    """Bilangan dengan titik ribuan ala Indonesia (12.500)."""
    return f"{n:,}".replace(",", ".")


def _bangun(template_id: str, topik: str, jenis: str, tingkat: int,
            inti_fn: Callable[[Mapping], Inti]) -> Callable[[Mapping], C.SoalLomba]:
    def bangun(p: Mapping) -> C.SoalLomba:
        inti = inti_fn(p)
        nilai = int(inti.kunci) if inti.kunci.isdigit() else None
        pengecoh = C.ambil_pengecoh(inti.kunci, list(inti.pengecoh)) if jenis == C.JENIS_PG else ()
        return C.SoalLomba(template_id=template_id, topik=topik, jenis=jenis, tingkat=tingkat, teks=inti.teks,
                           svg=inti.svg, kunci=inti.kunci, pengecoh=pengecoh, pembahasan=tuple(inti.pembahasan),
                           parameter=C.kanonik(p), nilai=nilai)
    return bangun


def daftar(nama: str, topik: str, tingkat: int, sampler: Callable, inti_fn: Callable[[Mapping], Inti],
           verifikator: Callable[[Mapping], str], isian: bool = True) -> List[C.Template]:
    """Daftarkan versi PG (selalu) dan isian (bila `isian`; kunci wajib bilangan bulat positif)."""
    keluarga = f"osn_{nama}"
    jenis_semua = [C.JENIS_PG] + ([C.JENIS_ISIAN] if isian else [])
    hasil = []
    for jenis in jenis_semua:
        template_id = keluarga if jenis == C.JENIS_PG else keluarga + AKHIRAN_ISIAN
        hasil.append(C.daftarkan(C.Template(
            id=template_id, topik=topik, jenis=jenis, tingkat=tingkat, sampler=sampler,
            bangun=_bangun(template_id, topik, jenis, tingkat, inti_fn), verifikator=verifikator,
            keluarga=keluarga, bank=BANK)))
    return hasil


def sekitar(kunci: int, *selisih: int) -> List[int]:
    """Kandidat angka dekat kunci (positif) untuk pengecoh salah hitung."""
    return [kunci + d for d in selisih if kunci + d > 0]


def pengecoh_angka(daftar_nilai: Sequence[tuple]) -> List[C.Pengecoh]:
    """[(nilai, kesalahan), ...] -> Pengecoh; nilai bukan bilangan bulat positif dibuang `ambil_pengecoh`."""
    return [C.Pengecoh(str(nilai), kesalahan) for nilai, kesalahan in daftar_nilai]

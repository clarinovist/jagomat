"""Format sesi per bank soal Mode Lomba: data, bukan konstanta perakit (langkah 1 Bank Soal OSN).

Tiap bank punya satu `FormatBank`: topik (urut), format Latihan, dan format Simulasi. Perakit (`contest_session`)
membaca format dari sini, sehingga bank lain (mis. OSN: 5 topik, Simulasi 30 PG) bisa dirakit oleh perakit yang sama.
`FORMAT_COREXIS` memuat nilai yang dipakai Corexis sekarang; perilaku Corexis tidak boleh berubah (golden di __tests__).
Murni: tanpa I/O. Hanya mengimpor `contest_core` (topik, nama bank) dan `contest_paket` (angka wajib Corexis).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

import contest_core as C
import contest_paket as PK

PasanganBatas = Tuple[Tuple[int, Tuple[int, int]], ...]   # ((tingkat, (minimal, maksimal)), ...), tuple agar beku
PasanganSebaran = Tuple[Tuple[str, int], ...]              # ((topik, jumlah soal), ...), urut topik bank
RentangIsian = Tuple[int, int]                             # (minimal, maksimal) isian yang bisa dirakit


@dataclass(frozen=True)
class FormatLatihan:
    jumlah_soal: int
    isian_bawaan: int
    isian_rentang: RentangIsian
    soal_per_topik_dasar: int          # tiap topik minimal sekian soal; sisanya dibagi ke topik berbeda
    batas_per_tingkat: PasanganBatas   # banyak soal tiap tingkat
    maks_inggris: int


@dataclass(frozen=True)
class FormatSimulasi:
    jumlah_soal: int
    sebaran: PasanganSebaran           # jumlah soal tiap topik (tetap, bukan hasil acak)
    isian_bawaan: int
    isian_rentang: RentangIsian
    min_topik_isian: int               # isian harus tersebar di minimal sekian topik
    maks_isian_per_topik: int
    maks_pakai_jenis: int              # satu keluarga template paling banyak sekian kali per sesi
    maks_inggris: int
    batas_per_tingkat: PasanganBatas


@dataclass(frozen=True)
class FormatBank:
    id: str
    topik: Tuple[str, ...]
    latihan: FormatLatihan
    simulasi: FormatSimulasi

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id format bank wajib diisi")
        if sum(jumlah for _, jumlah in self.simulasi.sebaran) != self.simulasi.jumlah_soal:
            raise ValueError("jumlah sebaran topik Simulasi harus sama dengan jumlah soal Simulasi")
        if tuple(topik for topik, _ in self.simulasi.sebaran) != self.topik:
            raise ValueError("topik sebaran Simulasi harus sama dan urut dengan topik bank")
        _periksa_isian_bawaan("Latihan", self.latihan.isian_rentang, self.latihan.isian_bawaan)
        _periksa_isian_bawaan("Simulasi", self.simulasi.isian_rentang, self.simulasi.isian_bawaan)


def _periksa_isian_bawaan(mode: str, rentang: RentangIsian, bawaan: int) -> None:
    lo, hi = rentang
    if not lo <= bawaan <= hi:
        raise ValueError(f"isian bawaan {mode} {bawaan} di luar rentang {lo} sampai {hi}")


FORMAT_COREXIS = FormatBank(
    id="corexis",
    topik=C.TOPIK,
    latihan=FormatLatihan(
        jumlah_soal=PK.JUMLAH_SOAL_WAJIB,
        isian_bawaan=PK.JUMLAH_ISIAN_WAJIB,
        isian_rentang=PK.ISIAN_LATIHAN_RENTANG,
        soal_per_topik_dasar=2,
        batas_per_tingkat=((1, (2, 4)), (2, (2, 5)), (3, (2, 4))),
        maks_inggris=1,
    ),
    simulasi=FormatSimulasi(
        jumlah_soal=PK.JUMLAH_SOAL_SIMULASI_WAJIB,
        sebaran=(("bilangan", 9), ("operasi", 9), ("pengukuran", 8), ("bangun", 9)),   # ikut PDF contoh lomba
        isian_bawaan=PK.JUMLAH_ISIAN_SIMULASI_WAJIB,
        isian_rentang=PK.ISIAN_SIMULASI_RENTANG,
        min_topik_isian=3,
        maks_isian_per_topik=2,
        maks_pakai_jenis=2,
        maks_inggris=2,
        batas_per_tingkat=((1, (7, 14)), (2, (7, 17)), (3, (7, 14))),   # Latihan x3,5 dibulatkan
    ),
)

FORMAT_PER_BANK = {C.BANK_LEVEL_1: FORMAT_COREXIS, C.BANK_LEVEL_2: FORMAT_COREXIS}


def format_untuk_bank(bank_id: str) -> FormatBank:
    """Format milik `bank_id`; bank yang tidak dikenal -> KeyError."""
    return FORMAT_PER_BANK[bank_id]


def format_untuk_pool(pool: Iterable[C.Template]) -> FormatBank:
    """Format yang dipakai satu pool: bank tiap template harus memakai format yang sama.

    Pool kosong -> FORMAT_COREXIS. Lebih dari satu format berbeda -> ValueError (sesi tidak boleh campur format).
    """
    formats = {format_untuk_bank(template.bank) for template in pool}
    if not formats:
        return FORMAT_COREXIS
    if len(formats) > 1:
        raise ValueError("pool memuat template dari bank dengan format berbeda")
    (satu,) = formats
    return satu


def isian_efektif(rentang: RentangIsian, bawaan: int, jumlah_isian: Optional[int]) -> int:
    """Jumlah isian yang dipakai perakit untuk satu event.

    None -> bawaan. Rentang tetap (lo == hi) selalu lo: format berisian tetap mengabaikan nilai event.
    Selain itu nilai harus bilangan bulat (bukan bool) di dalam rentang, atau ValueError.
    """
    lo, hi = rentang
    if jumlah_isian is None:
        return bawaan
    if lo == hi:
        return lo
    if type(jumlah_isian) is not int or not lo <= jumlah_isian <= hi:
        raise ValueError(f"jumlah isian {jumlah_isian!r} di luar rentang {lo} sampai {hi}")
    return jumlah_isian

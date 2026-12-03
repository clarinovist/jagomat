"""Kapasitas guru (Fase 1 sisa mockup): slot kosong = jadwal tetap - sesi terisi - izin. Murni: tanpa DB, berkas, atau jam.

Satu sumber untuk peta kapasitas admin, tampilan minggu guru, dan pilihan jadwal Private orang tua (Fase 4).
Masukan sudah dibaca pemanggil (`kapasitas_baca`):
- `blok`: guru -> tuple blok jadwal tetap AKTIF (hari ISO 1=Senin..7=Minggu, mulai, selesai) menit WIB. Hanya guru
  aktif yang punya jadwal tetap yang menjadi kandidat; guru tanpa jadwal tetap tidak pernah dihitung kosong.
- `sesi`: (guru, mulai UTC baku, menit) pertemuan aktif (tidak dibatalkan), guru efektif (pengganti bila ada).
- `izin`: (guru, tanggal WIB) seharian; guru izin tidak kosong di tanggal itu.
- `versi` (opsional, F3 tanggal mulai berlaku): guru -> linimasa `aturan.linimasa`. Bila ada, blok guru pada suatu
  tanggal = `aturan.berlaku_pada` (perubahan yang disetujui berlaku sejak Senin mulainya); `blok` tinggal penanda guru
  berjadwal. Tanpa `versi`, `blok` berlaku untuk semua tanggal (perilaku lama).

Kosong pada [mulai, mulai+menit) = tidak izin di tanggal WIB-nya, seluruh rentang di dalam SATU blok (aturan sama dengan
`guru_jadwal_tetap_aturan.luar_jam`), dan tidak beririsan dengan sesi guru itu (bersentuhan tepat bukan irisan).
Hari pola Private memakai 0=Senin..5=Sabtu (`date.weekday()`); jadwal tetap memakai ISO. Konversi HANYA lewat
`hari_iso_dari_pola`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

import guru_jadwal_tetap_aturan as aturan
import jadwal_dasar as jd

LANGKAH_MENIT = aturan.LANGKAH_MENIT
MENIT_SESI_BAWAAN = 60
HARI_PEKAN = 7
_Interval = Tuple[datetime, datetime]


@dataclass(frozen=True)
class Peta:
    blok: Mapping[str, tuple]
    sesi: Mapping[str, Tuple[_Interval, ...]]
    izin: FrozenSet[Tuple[str, date]]
    versi: Mapping[str, tuple] = field(default_factory=dict)


@dataclass(frozen=True)
class Sel:
    """Satu sel peta pekan: guru kosong dan guru yang jadwal tetapnya mencakup sel tetapi terisi/izin."""
    kosong: Tuple[str, ...]
    terisi: Tuple[str, ...]


def hari_iso_dari_pola(hari_pola: int) -> int:
    """Hari pola Private (0=Senin..6=Minggu, `date.weekday()`) ke hari ISO jadwal tetap (1=Senin..7=Minggu)."""
    if type(hari_pola) is not int or not 0 <= hari_pola <= 6:
        raise ValueError("hari pola tidak sah")
    return hari_pola + 1


def _ke_dt(mulai_baku: str) -> datetime:
    return datetime.strptime(mulai_baku, jd.FORMAT_BAKU)


def interval(mulai_baku: str, menit: int) -> _Interval:
    awal = _ke_dt(mulai_baku)
    return awal, awal + timedelta(minutes=menit)


def _wib_ke_utc(tanggal: date, menit_hari: int) -> datetime:
    awal = datetime(tanggal.year, tanggal.month, tanggal.day, tzinfo=jd.WIB) + timedelta(minutes=menit_hari)
    return awal.astimezone(timezone.utc).replace(tzinfo=None)


def ke_baku_wib(tanggal: date, menit_hari: int) -> str:
    """Waktu UTC baku untuk tanggal WIB + menit sejak 00.00 WIB."""
    return _wib_ke_utc(tanggal, menit_hari).isoformat(timespec="seconds")


def bangun(blok: Mapping[str, tuple], sesi: Iterable[Tuple[str, str, int]],
           izin: Iterable[Tuple[str, date]] = (), versi: Optional[Mapping[str, tuple]] = None) -> Peta:
    """Peta dari bacaan mentah. Blok divalidasi ulang (teks rusak sudah disaring pemanggil); sesi diurutkan per guru."""
    per_guru: Dict[str, List[_Interval]] = {}
    for guru, mulai, menit in sesi:
        if not guru:
            continue
        per_guru.setdefault(guru, []).append(interval(mulai, menit))
    return Peta(
        blok={g: tuple(sorted(b)) for g, b in blok.items()},
        sesi={g: tuple(sorted(v)) for g, v in per_guru.items()},
        izin=frozenset(izin),
        versi={g: tuple((m, tuple(sorted(b))) for m, b in lini) for g, lini in (versi or {}).items()},
    )


def blok_pada(peta: Peta, guru: str, tanggal: date) -> Optional[tuple]:
    """Blok jadwal tetap guru yang berlaku pada tanggal WIB itu; None = belum/tidak berjadwal di tanggal itu."""
    lini = peta.versi.get(guru)
    if lini is not None:
        return aturan.berlaku_pada(lini, tanggal)
    return peta.blok.get(guru)


def _beririsan(a: _Interval, b: _Interval) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def _sibuk(peta: Peta, guru: str, rentang: _Interval) -> bool:
    return any(_beririsan(rentang, ada) for ada in peta.sesi.get(guru, ()))


def kosong(peta: Peta, guru: str, mulai_baku: str, menit: int) -> bool:
    tanggal = jd.tanggal_wib(mulai_baku)
    blok = blok_pada(peta, guru, tanggal)
    if blok is None:
        return False
    if (guru, tanggal) in peta.izin:
        return False
    if aturan.luar_jam(blok, mulai_baku, menit):
        return False
    return not _sibuk(peta, guru, interval(mulai_baku, menit))


def guru_kosong(peta: Peta, mulai_baku: str, menit: int) -> FrozenSet[str]:
    return frozenset(g for g in peta.blok if kosong(peta, g, mulai_baku, menit))


def guru_kosong_semua(peta: Peta, rencana: Sequence[str], menit: int) -> FrozenSet[str]:
    """Guru yang kosong di SEMUA waktu rencana (mis. delapan pertemuan Private)."""
    if not rencana:
        return frozenset()
    return frozenset(g for g in peta.blok if all(kosong(peta, g, w, menit) for w in rencana))


def senin_dari(tanggal: date) -> date:
    return tanggal - timedelta(days=tanggal.weekday())


def _irisan_menit(a: _Interval, b: _Interval) -> int:
    awal, akhir = max(a[0], b[0]), min(a[1], b[1])
    return max(0, int((akhir - awal).total_seconds() // 60))


def _blok_tanggal(peta: Peta, guru: str, senin: date) -> List[Tuple[date, _Interval]]:
    hasil = []
    for tambah in range(HARI_PEKAN):
        tanggal = senin + timedelta(days=tambah)
        for hari, mulai, selesai in blok_pada(peta, guru, tanggal) or ():
            if hari == tanggal.isoweekday():
                hasil.append((tanggal, (_wib_ke_utc(tanggal, mulai), _wib_ke_utc(tanggal, selesai))))
    return hasil


def menit_pekan(peta: Peta, guru: str, senin: date) -> Tuple[int, int]:
    """(menit blok, menit terisi) guru pada pekan yang dimulai `senin`. Hari izin dihitung terisi seluruhnya."""
    total = terisi = 0
    for tanggal, rentang in _blok_tanggal(peta, guru, senin):
        panjang = _irisan_menit(rentang, rentang)
        total += panjang
        if (guru, tanggal) in peta.izin:
            terisi += panjang
            continue
        terisi += min(panjang, sum(_irisan_menit(rentang, s) for s in peta.sesi.get(guru, ())))
    return total, terisi


def sisa_menit_pekan(peta: Peta, guru: str, senin: date) -> int:
    """Menit kosong guru pada pekan yang dimulai `senin` (blok - terisi)."""
    total, terisi = menit_pekan(peta, guru, senin)
    return total - terisi


def urut_jam_kosong(peta: Peta, guru_ids: Iterable[str], senin: date) -> Tuple[str, ...]:
    """Guru urut jam kosong pekan `senin` TERSEDIKIT dulu; seri dipecah id guru supaya deterministik."""
    return tuple(sorted(guru_ids, key=lambda g: (sisa_menit_pekan(peta, g, senin), g)))


def urut_jam_kosong_terbanyak(peta: Peta, guru_ids: Iterable[str], senin: date) -> Tuple[str, ...]:
    """Guru urut jam kosong pekan `senin` TERBANYAK dulu (daftar calon manual admin); seri dipecah id guru."""
    return tuple(sorted(guru_ids, key=lambda g: (-sisa_menit_pekan(peta, g, senin), g)))


def pilih_guru(peta: Peta, rencana: Sequence[str], menit: int) -> Optional[str]:
    """Guru kosong di semua waktu rencana dengan jam kosong TERSEDIKIT pada pekan pertemuan pertama (isi yang padat
    dulu, keputusan mockup); seri dipecah id guru supaya deterministik. None bila tidak ada."""
    calon = guru_kosong_semua(peta, rencana, menit)
    if not calon:
        return None
    return urut_jam_kosong(peta, calon, senin_dari(jd.tanggal_wib(rencana[0])))[0]


def ruas_hari(peta: Peta, guru: str, tanggal: date) -> List[Tuple[int, int, str]]:
    """Ruas menit WIB satu guru pada satu tanggal: (mulai, selesai, status) dengan status 'terisi', 'kosong', 'izin',
    atau 'luar' (sesi di luar jadwal tetap). Untuk tampilan minggu guru; urut menurut mulai."""
    hari = tanggal.isoweekday()
    nol = _wib_ke_utc(tanggal, 0)
    sesi_hari = []
    for awal, akhir in peta.sesi.get(guru, ()):
        m0 = int((awal - nol).total_seconds() // 60)
        m1 = int((akhir - nol).total_seconds() // 60)
        if m1 > 0 and m0 < aturan.MENIT_SEHARI:
            sesi_hari.append((max(0, m0), min(aturan.MENIT_SEHARI, m1)))
    blok_hari = [(m, s) for h, m, s in blok_pada(peta, guru, tanggal) or () if h == hari]
    izin = (guru, tanggal) in peta.izin
    hasil: List[Tuple[int, int, str]] = []
    for m, s in blok_hari:
        if izin:
            hasil.append((m, s, "izin"))
            continue
        titik = m
        for a, b in sorted(sesi_hari):
            if b <= m or a >= s:
                continue
            if a > titik:
                hasil.append((titik, a, "kosong"))
            hasil.append((max(a, m), min(b, s), "terisi"))
            titik = max(titik, min(b, s))
        if titik < s:
            hasil.append((titik, s, "kosong"))
    for a, b in sesi_hari:
        if not any(m <= a and b <= s for m, s in blok_hari):
            hasil.append((a, b, "luar"))
    return sorted(hasil)


def awal_sel(peta: Peta, menit: int = MENIT_SESI_BAWAAN) -> Tuple[int, ...]:
    """Menit mulai (WIB, kelipatan 30) yang muat sesi `menit` di dalam setidaknya satu blok guru mana pun."""
    hasil = set()
    semua = list(peta.blok.values()) + [b for lini in peta.versi.values() for _m, b in lini]
    for blok in semua:
        for _hari, mulai, selesai in blok:
            hasil.update(range(mulai, selesai - menit + 1, LANGKAH_MENIT))
    return tuple(sorted(hasil))


def _blok_mencakup(blok: tuple, hari: int, mulai: int, menit: int) -> bool:
    return any(h == hari and m <= mulai and mulai + menit <= s for h, m, s in blok)


def sel(peta: Peta, tanggal: date, mulai_menit: int, menit: int = MENIT_SESI_BAWAAN) -> Sel:
    hari = tanggal.isoweekday()
    baku = ke_baku_wib(tanggal, mulai_menit)
    kosong_, terisi = [], []
    for guru in sorted(peta.blok):
        if not _blok_mencakup(blok_pada(peta, guru, tanggal) or (), hari, mulai_menit, menit):
            continue
        (kosong_ if kosong(peta, guru, baku, menit) else terisi).append(guru)
    return Sel(tuple(kosong_), tuple(terisi))


def peta_pekan(peta: Peta, senin: date, menit: int = MENIT_SESI_BAWAAN) -> Dict[Tuple[int, int], Sel]:
    """(hari ISO, menit mulai WIB) -> Sel untuk pekan `senin`. Sel tanpa guru berjadwal tidak dimasukkan."""
    hasil = {}
    for mulai in awal_sel(peta, menit):
        for tambah in range(HARI_PEKAN):
            tanggal = senin + timedelta(days=tambah)
            isi = sel(peta, tanggal, mulai, menit)
            if isi.kosong or isi.terisi:
                hasil[(tanggal.isoweekday(), mulai)] = isi
    return hasil

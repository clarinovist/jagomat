"""Ringkasan belajar satu anak untuk tab "Belajar" Detail anak admin (P9-4, KP-44): Peta, Kehadiran les, Tugas guru, Latihan Harian.

Hanya membaca lewat pembaca yang sudah ada (`peta_laporan_store.ambil`, `guru_pertemuan_ortu.perjalanan_untuk_anak`,
`tugas_anak_baca.tugas_anak`, `harian_latihan_store.ringkasan_harian`); tidak menulis apa pun dan tidak membuat berkas.
Keluaran hanya agregat dan tanggal: tanpa jawaban, kunci, malrule, kode diagnosis, isi laporan, atau catatan guru. Tiap sumber
berdiri sendiri: gagal baca = nilainya `None` (renderer menulis "tidak terbaca"), bukan diam-diam dianggap kosong.
"""
from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Tuple

import admin_store
import guru_pertemuan_ortu as ortu
import harian_latihan_store
import peta_laporan_store
import tugas_anak_baca

_log = logging.getLogger(__name__)
_GALAT = (admin_store.StoreBelumSiap, sqlite3.Error, OSError, ValueError, RuntimeError, LookupError)
PETA_BELUM, PETA_DRAF, PETA_TERBIT = "belum", "draf", "terbit"
STATUS_HADIR = "hadir"


@dataclass(frozen=True)
class PetaRingkas:
    status: str                      # PETA_BELUM / PETA_DRAF / PETA_TERBIT
    waktu: Optional[str]             # diterbitkan (terbit) atau dibuat (draf), WIB naif; None bila belum ada


@dataclass(frozen=True)
class HadirRingkas:
    hadir: int
    total: int                       # pertemuan yang sudah mulai dan sudah tercatat kehadirannya


@dataclass(frozen=True)
class TugasRingkas:
    terkirim: int
    total: int
    tenggat_terdekat: Optional[str]  # YYYY-MM-DD dari tugas yang belum terkirim, paling awal


@dataclass(frozen=True)
class HarianRingkas:
    hari: Tuple[Tuple[str, bool], ...]  # (tanggal WIB, ada latihan), terlama dulu
    soal_dikerjakan: int
    soal_benar: int


@dataclass(frozen=True)
class RingkasanBelajar:
    peta: Optional[PetaRingkas]
    hadir: Optional[HadirRingkas]
    tugas: Optional[TugasRingkas]
    harian: Optional[HarianRingkas]


def _gagal(nama: str, galat: BaseException) -> None:
    _log.warning("admin anak: %s tidak terbaca: %s", nama, type(galat).__name__)


def _peta(kon, siswa_id: int) -> Optional[PetaRingkas]:
    try:
        laporan = peta_laporan_store.ambil(kon, siswa_id)
    except _GALAT as galat:
        _gagal("Peta", galat)
        return None
    if laporan is None:
        return PetaRingkas(PETA_BELUM, None)
    if laporan["diterbitkan"] is not None:
        return PetaRingkas(PETA_TERBIT, laporan["diterbitkan"])
    return PetaRingkas(PETA_DRAF, laporan["dibuat"])


def _hadir(kon_admin, akun_pembeli: Optional[str], siswa_id: int, kini: str) -> Optional[HadirRingkas]:
    if kon_admin is None:
        return None
    if not akun_pembeli:
        return HadirRingkas(0, 0)
    try:
        titik = ortu.perjalanan_untuk_anak(kon_admin, akun_pembeli, siswa_id, kini)
    except Exception as galat:  # noqa: BLE001 - galat DB jadwal/jurnal (GalatCatatan, dst.): hanya kartu ini yang hilang
        _gagal("kehadiran les", galat)
        return None
    tercatat = [t["hadir"] for t in titik if t["sudah_mulai"] and t["hadir"] is not None]
    return HadirRingkas(sum(1 for s in tercatat if s == STATUS_HADIR), len(tercatat))


def _tugas(kon, siswa_id: int) -> Optional[TugasRingkas]:
    try:
        daftar = tugas_anak_baca.tugas_anak(kon, siswa_id)
    except Exception as galat:  # noqa: BLE001 - GalatTugas/GalatCatatan: hanya kartu ini yang hilang
        _gagal("tugas guru", galat)
        return None
    belum = [t for t in daftar if not t["selesai"]]
    tenggat = sorted(t["tenggat_tanggal"] for t in belum if t.get("tenggat_tanggal"))
    return TugasRingkas(len(daftar) - len(belum), len(daftar), tenggat[0] if tenggat else None)


def _harian(kon, siswa_id: int, kini: str) -> Optional[HarianRingkas]:
    epoch = int(datetime.strptime(kini, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    try:
        ringkas = harian_latihan_store.ringkasan_harian(kon, siswa_id, epoch)
    except _GALAT as galat:
        _gagal("Latihan Harian", galat)
        return None
    return HarianRingkas(ringkas.hari, ringkas.soal_dikerjakan, ringkas.soal_benar)


def baca(kon, kon_admin, akun_pembeli: Optional[str], siswa_id: int, kini: str) -> RingkasanBelajar:
    """`kon` = DB belajar (baca), `kon_admin` = ledger/jadwal admin atau None bila tidak terbaca, `kini` = waktu baku UTC."""
    return RingkasanBelajar(_peta(kon, siswa_id), _hadir(kon_admin, akun_pembeli, siswa_id, kini),
                            _tugas(kon, siswa_id), _harian(kon, siswa_id, kini))

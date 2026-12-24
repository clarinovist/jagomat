"""Ringkasan pekan ini di detail guru: pertemuan minggu ini, laporan sesi selesai yang belum terkirim, dan izin
disetujui yang belum punya pengganti. Baca-saja; galat baca = None supaya tampil "belum terbaca", bukan nol."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import AbstractSet, Dict, FrozenSet, Iterable, List, Mapping, Optional, Set, Tuple

import admin_store
import admin_store_core
import guru_catatan_aturan as catatan_aturan
import guru_catatan_dasar as catatan_dasar
import guru_izin
import guru_kalender_baca as kalender
import guru_pertemuan_aturan as aturan
import jadwal_private_dasar as dsr
import jadwal_store as js
import pengganti_cek

JENDELA_LAPORAN_HARI = 14
JENDELA_IZIN_HARI = 28
STATUS_SELESAI = "selesai"
STATUS_DIBATALKAN = "dibatalkan"
_GALAT_BACA = (
    admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError,
    catatan_dasar.GalatCatatanSesi, dsr.GalatJadwalPrivate,
)
_SQL_TERKIRIM_TERBARU = (
    "SELECT DISTINCT c.pertemuan_ref, c.mulai FROM catatan_sesi c "
    "WHERE c.status = ? AND c.mulai >= ? AND c.id = ("
    "SELECT MAX(x.id) FROM catatan_sesi x WHERE x.pertemuan_ref = c.pertemuan_ref "
    "AND x.mulai = c.mulai AND x.siswa_id = c.siswa_id)"
)


@dataclass(frozen=True)
class PertemuanPekan:
    """Satu baris tabel "Pertemuan pekan ini": waktu WIB, judul (Private/Mini), status, dan tanda izin."""
    wib: datetime
    judul: str
    status: str
    izin: bool
    butuh_pengganti: bool


@dataclass(frozen=True)
class RingkasPekan:
    pertemuan_pekan_ini: int
    laporan_belum_dikirim: int
    izin_tanpa_pengganti: int
    pertemuan: Tuple[PertemuanPekan, ...] = ()
    izin_pekan_ini: int = 0


def baca(guru_id: str, kini: str) -> Optional[RingkasPekan]:
    """Ringkasan pekan ini untuk `guru_id` pada waktu baku UTC `kini`; galat baca = None."""
    try:
        return _baca(guru_id, kini)
    except _GALAT_BACA:
        return None


def hitung_pertemuan_pekan(sesi: Iterable[dict], awal: str, akhir: str) -> int:
    return sum(1 for s in sesi if awal <= s["mulai"] < akhir and s["status"] != STATUS_DIBATALKAN)


def hitung_laporan_belum(sesi: Iterable[dict], awal: str, terkirim: Set[Tuple[str, str]]) -> int:
    return sum(1 for s in sesi if _laporan_belum(s, awal, terkirim))


def hitung_izin_tanpa_pengganti(sesi: Iterable[dict], izin_setuju: Mapping[str, object],
                                penanganan: Mapping[int, dict], dipegang: AbstractSet[int] = frozenset()) -> int:
    """`dipegang` = id pertemuan yang dipegang guru ini lewat ganti guru (bukan pengganti satu sesi)."""
    return sum(1 for s in sesi if _butuh_pengganti(s, izin_setuju, penanganan, dipegang))


def _baca(guru_id: str, kini: str) -> RingkasPekan:
    wib = kalender.ke_wib(kini)
    hari = wib.date()
    senin = hari - timedelta(days=wib.weekday())
    awal_pekan, akhir_pekan = kalender.rentang_minggu(senin)
    awal_lapor = _awal_hari_baku(hari - timedelta(days=JENDELA_LAPORAN_HARI))
    akhir_izin = _awal_hari_baku(hari + timedelta(days=JENDELA_IZIN_HARI))
    sesi = _ambil_sesi(guru_id, awal_lapor, akhir_izin, kini)
    izin_pekan = _izin_setuju_sejak(guru_id, senin)
    izin_mendatang = {tgl: i for tgl, i in izin_pekan.items() if tgl >= hari.isoformat()}
    penanganan = guru_izin.penanganan()
    dipegang = _dipegang_lewat_ganti(guru_id)
    pekan = _pertemuan_pekan(sesi, awal_pekan, akhir_pekan, izin_pekan, penanganan, dipegang)
    return RingkasPekan(
        pertemuan_pekan_ini=hitung_pertemuan_pekan(sesi, awal_pekan, akhir_pekan),
        laporan_belum_dikirim=hitung_laporan_belum(sesi, awal_lapor, _pertemuan_terkirim(awal_lapor)),
        izin_tanpa_pengganti=hitung_izin_tanpa_pengganti(sesi, izin_mendatang, penanganan, dipegang),
        pertemuan=pekan,
        izin_pekan_ini=sum(1 for p in pekan if p.izin),
    )


def _dipegang_lewat_ganti(guru_id: str) -> FrozenSet[int]:
    """Pertemuan yang pemegangnya guru ini karena ganti guru (kalender menandainya `pengganti`)."""
    return frozenset(pid for pid, (_, guru) in guru_izin.ganti_guru_terbaru().items() if guru == guru_id)


def _pertemuan_pekan(sesi: List[dict], awal: str, akhir: str, izin_setuju: Mapping[str, object],
                     penanganan: Mapping[int, dict], dipegang: AbstractSet[int]) -> Tuple[PertemuanPekan, ...]:
    """Pertemuan minggu berjalan (WIB) untuk tabel detail guru; urutan waktu dari pembaca kalender."""
    return tuple(
        PertemuanPekan(
            wib=kalender.ke_wib(s["mulai"]),
            judul=s["judul"],
            status=s["status"],
            izin=kalender.ke_wib(s["mulai"]).date().isoformat() in izin_setuju,
            butuh_pengganti=_butuh_pengganti(s, izin_setuju, penanganan, dipegang),
        )
        for s in sesi if awal <= s["mulai"] < akhir
    )


def _ambil_sesi(guru_id: str, awal: str, akhir: str, kini: str) -> List[dict]:
    with js.buka(admin_store.BAWAAN) as kon:
        return kalender.daftar_sesi(kon, guru_id, awal, akhir, kini)


def _pertemuan_terkirim(awal: str) -> Set[Tuple[str, str]]:
    """(pertemuan_ref, mulai) yang versi terbarunya per siswa berstatus terkirim sejak `awal`."""
    return catatan_dasar.baca(
        lambda kon: {(ref, mulai) for ref, mulai in kon.execute(
            _SQL_TERKIRIM_TERBARU, (catatan_aturan.STATUS_TERKIRIM, awal))},
        set(),
    )


def _izin_setuju_sejak(guru_id: str, awal: date) -> Dict[str, guru_izin.Izin]:
    """{tanggal: izin} untuk izin DISETUJUI pada `awal` atau sesudahnya (termasuk hari minggu ini yang sudah lewat)."""
    mulai = awal.isoformat()
    return {i.tanggal: i for i in guru_izin.izin_guru(guru_id)
            if i.status == guru_izin.PUTUSAN_SETUJU and i.tanggal >= mulai}


def _laporan_belum(s: dict, awal: str, terkirim: Set[Tuple[str, str]]) -> bool:
    if s["status"] != STATUS_SELESAI or s["mulai"] < awal:
        return False
    kunci = _kunci_pertemuan(s)
    return kunci is not None and (kunci, s["mulai"]) not in terkirim


def _butuh_pengganti(s: dict, izin_setuju: Mapping[str, object], penanganan: Mapping[int, dict],
                     dipegang: AbstractSet[int]) -> bool:
    if s["status"] == STATUS_DIBATALKAN or (s["pengganti"] and s["id"] not in dipegang):
        return False
    izin = izin_setuju.get(kalender.ke_wib(s["mulai"]).date().isoformat())
    return izin is not None and pengganti_cek.perlu_penanganan(penanganan.get(s["id"]), izin)


def _kunci_pertemuan(s: dict) -> Optional[str]:
    """Kunci laporan sesi. Id atau nomor yang tidak sah tidak bisa dicocokkan, jadi sesi itu tidak dihitung."""
    id_awal = s["kelompok_id"] or s["order_id"]
    if not id_awal:
        return None
    try:
        return aturan.kunci_pertemuan(id_awal, int(s["ke"]))
    except ValueError:
        return None


def _awal_hari_baku(hari: date) -> str:
    """Awal hari WIB `hari` sebagai waktu baku UTC."""
    return (datetime.combine(hari, time.min) - kalender.JAM_WIB).strftime(kalender.FORMAT_BAKU)

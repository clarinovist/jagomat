"""Tambahan profil murid Panel Guru sesuai mockup 28 Nov: jadwal ringkas, Masuk kelas, pola salah, status periksa.

Dipanggil `guru_murid_http` SESUDAH `guru_murid_baca.murid_milik` membuktikan order ini murid guru dari sesi; modul ini
tidak memeriksa kepemilikan sendiri. Hanya SELECT / baca ro. Pola salah = label awam `peta_jenis_kesalahan` dari Peta
v4 yang SUDAH terbit (sama dengan yang dilihat orang tua), bukan kode malrule. Galat baca = bagian kosong.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional

from peta_jenis_kesalahan import LABEL_JENIS_KESALAHAN

_log = logging.getLogger(__name__)
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
MAKS_POLA = 2


def _wib(baku: str) -> datetime:
    return datetime.strptime(baku, FORMAT_BAKU) + timedelta(hours=7)


def jadwal_ringkas(titik: List[dict]) -> str:
    """'Selasa & Kamis 16.00' dari pola hari+jam pertemuan paket (WIB); '' bila tidak ada pertemuan."""
    pola = sorted({(_wib(t["mulai"]).weekday(), _wib(t["mulai"]).strftime("%H.%M")) for t in titik})
    if not pola:
        return ""
    jam = {j for _h, j in pola}
    hari = " & ".join(_HARI[h] for h, _j in pola)
    return "%s %s" % (hari, jam.pop()) if len(jam) == 1 else ", ".join("%s %s" % (_HARI[h], j) for h, j in pola)


def pola_salah(isi: Optional[dict]) -> List[str]:
    """Jenis kesalahan terbanyak dari Peta v4 terbit, mis. ['Belum paham konsep (3 soal)']; [] bila tak ada data."""
    if not isi or type(isi.get("kesalahan")) is not list:
        return []
    ada = sorted((k for k in isi["kesalahan"] if int(k.get("jumlah", 0)) > 0), key=lambda k: -int(k["jumlah"]))
    return ["%s (%d soal)" % (LABEL_JENIS_KESALAHAN.get(k["jenis"], k["jenis"]), int(k["jumlah"]))
            for k in ada[:MAKS_POLA]]


def _sesi_berikut(kon, murid: dict, kini: str) -> Optional[dict]:
    """Pertemuan paket murid ini yang belum selesai, terdekat (Mini lewat kelompok, Private lewat order)."""
    if murid.get("kelompok_id"):
        sql, nilai = "SELECT ke, mulai, menit FROM jadwal_pertemuan WHERE kelompok_id=? AND dibatalkan=0", murid["kelompok_id"]
    else:
        sql, nilai = "SELECT ke, mulai, menit FROM jadwal_pertemuan WHERE order_id=? AND dibatalkan=0", murid["order_id"]
    for b in kon.execute(sql + " ORDER BY mulai", (nilai,)).fetchall():
        selesai = (datetime.strptime(b["mulai"], FORMAT_BAKU) + timedelta(minutes=int(b["menit"]))).strftime(FORMAT_BAKU)
        if selesai > kini:
            return {"ke": int(b["ke"]), "mulai": b["mulai"], "menit": int(b["menit"])}
    return None


def masuk_kelas(kon, murid: dict, guru_id: str, kini: str) -> dict:
    """{'mulai', 'tautan' (None di luar jendela/tak sah), 'buka_pada'} untuk pertemuan berikut; {} bila tak ada."""
    import jadwal_tautan as jt
    import masuk_kelas as mk
    import ruang_guru
    sesi = _sesi_berikut(kon, murid, kini)
    if sesi is None:
        return {}
    keadaan = mk.keadaan(sesi["mulai"], sesi["menit"], kini, mk.menit_buka())
    tautan = None
    if keadaan.status == mk.STATUS_BUKA:
        try:
            if murid.get("kelompok_id"):
                baris = kon.execute("SELECT lokasi FROM jadwal_kelompok WHERE id=?", (murid["kelompok_id"],)).fetchone()
                lokasi = baris["lokasi"] if baris else None
            else:
                lokasi = ruang_guru.tautan_guru(guru_id)
        except Exception as galat:  # noqa: BLE001 - tanpa tautan saja
            _log.warning("profil murid: ruang kelas tidak terbaca: %s", type(galat).__name__)
            lokasi = None
        tautan = lokasi if lokasi and jt.tautan_meeting_sah(lokasi) else None
    return {"mulai": sesi["mulai"], "tautan": tautan, "buka_pada": keadaan.buka_pada}


def kelas_sekolah(kon_belajar, siswa_id: int) -> Optional[str]:
    from learning_profile import label_kelas_sekolah
    from teacher_workspace import _kelas_sekolah_profil
    try:
        baris = kon_belajar.execute("SELECT id, pemilik FROM siswa WHERE id=?", (siswa_id,)).fetchone()
        kelas = _kelas_sekolah_profil(kon_belajar, baris) if baris else None
    except (sqlite3.Error, ValueError, KeyError) as galat:
        _log.warning("profil murid: kelas tidak terbaca: %s", type(galat).__name__)
        return None
    return label_kelas_sekolah(kelas) if kelas is not None else None


def sudah_diperiksa(sesi_ids) -> set:
    import guru_periksa_dasar
    try:
        return guru_periksa_dasar.sudah_selesai_bulk(list(sesi_ids))
    except Exception as galat:  # noqa: BLE001 - status periksa hilang, tugas tetap tampil
        _log.warning("profil murid: status periksa tidak terbaca: %s", type(galat).__name__)
        return set()

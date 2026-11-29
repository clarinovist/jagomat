"""Tautan tugas guru ke pertemuan ke-N dan tenggat otomatis.

Tenggat otomatis = sehari sebelum pertemuan berikutnya pukul 15.00 WIB. Waktu di DB UTC naif; WIB = UTC+7 tanpa
perubahan musim. Pertemuan berikutnya = `ke` terkecil yang lebih besar dan belum dibatalkan. Pertemuan terakhir tanpa
tetangga tidak punya tenggat otomatis (None). Tenggat yang sudah lewat saat dihitung ditolak (ValueError).

Pembuatan tugas dari form pertemuan memakai `guru_tugas_buat` (guard kepemilikan tertaut, tingkat anak, batas aktif,
duplikat) lalu `tautkan` di sini; satu tugas per (pertemuan, anak).
"""

from __future__ import annotations

from datetime import datetime, time, timedelta
from typing import Optional

import guru_catatan_dasar as dasar
import guru_pertemuan_aturan as pertemuan

SELISIH_WIB = timedelta(hours=7)
JAM_TENGGAT_WIB = time(15, 0)
JENIS_KELOMPOK = "kelompok"
JENIS_PRIVAT = "privat"
SISWA_ID_MIN = 1

_SQL_BERIKUTNYA = {
    JENIS_KELOMPOK: ("SELECT mulai FROM jadwal_pertemuan WHERE kelompok_id = ? AND ke > ? AND dibatalkan = 0 "
                     "ORDER BY ke ASC LIMIT 1"),
    JENIS_PRIVAT: ("SELECT mulai FROM jadwal_pertemuan WHERE order_id = ? AND ke > ? AND dibatalkan = 0 "
                   "ORDER BY ke ASC LIMIT 1"),
}
_SQL_SISIPKAN_TAUTAN = ("INSERT INTO tugas_pertemuan (sesi_id, pertemuan_ref, mulai, pertemuan_ke, siswa_id, "
                        "tenggat, dibuat) VALUES (?, ?, ?, ?, ?, ?, ?)")
_SQL_BACA_TAUTAN = ("SELECT sesi_id, pertemuan_ke, tenggat, dibuat FROM tugas_pertemuan "
                    "WHERE pertemuan_ref = ? AND mulai = ? AND siswa_id = ? ORDER BY id DESC LIMIT 1")


# --- waktu dan tenggat (murni) ----------------------------------------------------------

def _ke_datetime(baku) -> datetime:
    if not pertemuan.waktu_sah(baku):
        raise ValueError("Waktu harus format baku UTC YYYY-MM-DDTHH:MM:SS.")
    return datetime.strptime(baku, pertemuan.FORMAT_WAKTU)


def tenggat_otomatis(mulai_berikutnya: str, kini: str) -> str:
    """Tenggat (waktu baku UTC) = 15.00 WIB sehari sebelum tanggal WIB pertemuan berikutnya. Harus setelah `kini`."""
    tanggal_wib = (_ke_datetime(mulai_berikutnya) + SELISIH_WIB).date()
    tenggat_wib = datetime.combine(tanggal_wib - timedelta(days=1), JAM_TENGGAT_WIB)
    tenggat_utc = tenggat_wib - SELISIH_WIB
    if tenggat_utc <= _ke_datetime(kini):
        raise ValueError("Tenggat otomatis sudah lewat.")
    return tenggat_utc.strftime(pertemuan.FORMAT_WAKTU)


def tanggal_tenggat_wib(tenggat: str) -> str:
    """Tanggal kalender WIB `YYYY-MM-DD` dari tenggat baku UTC; untuk kolom `tugas_guru.tenggat`."""
    return (_ke_datetime(tenggat) + SELISIH_WIB).date().isoformat()


# --- pertemuan berikutnya dari jadwal (SELECT saja) -------------------------------------

def _periksa_jenis(jenis: str) -> None:
    if jenis not in _SQL_BERIKUTNYA:
        raise ValueError("Jenis pertemuan tidak dikenal.")


def mulai_berikutnya(kon, jenis: str, id_awal: str, ke: int) -> Optional[str]:
    """Waktu mulai pertemuan berikutnya yang belum dibatalkan, atau None bila tidak ada. Tidak menulis."""
    _periksa_jenis(jenis)
    if type(ke) is not int or not pertemuan.PERTEMUAN_KE_MIN <= ke <= pertemuan.PERTEMUAN_KE_MAKS:
        raise ValueError("Nomor pertemuan harus 1 sampai 8.")
    baris = kon.execute(_SQL_BERIKUTNYA[jenis], (id_awal, ke)).fetchone()
    return None if baris is None else baris[0]


def tenggat_pertemuan(kon, jenis: str, id_awal: str, ke: int, kini: str) -> Optional[str]:
    """Tenggat otomatis untuk pertemuan `ke`, atau None bila pertemuan itu yang terakhir."""
    berikutnya = mulai_berikutnya(kon, jenis, id_awal, ke)
    return None if berikutnya is None else tenggat_otomatis(berikutnya, kini)


# --- tautan tugas (tulis append-only, baca tanpa membuat berkas) ------------------------

def _periksa_tautan(sesi_id, pertemuan_ref, mulai, pertemuan_ke, siswa_id, tenggat, dibuat) -> None:
    if type(sesi_id) is not int or sesi_id < 1:
        raise ValueError("ID sesi tidak sah.")
    if not pertemuan.kunci_sah(pertemuan_ref) or not pertemuan.waktu_sah(mulai):
        raise ValueError("Kunci atau waktu pertemuan tidak sah.")
    if type(pertemuan_ke) is not int or not pertemuan_ref.endswith(f":{pertemuan_ke}"):
        raise ValueError("Nomor pertemuan tidak cocok dengan kunci.")
    if type(siswa_id) is not int or siswa_id < SISWA_ID_MIN:
        raise ValueError("ID siswa tidak sah.")
    if tenggat is not None and not pertemuan.waktu_sah(tenggat):
        raise ValueError("Tenggat tugas tidak sah.")
    if not pertemuan.waktu_sah(dibuat):
        raise ValueError("Waktu pembuatan tautan tidak sah.")


def tautkan(*, sesi_id: int, pertemuan_ref: str, mulai: str, pertemuan_ke: int, siswa_id: int,
            tenggat: Optional[str], dibuat: str, path=None) -> int:
    """Tautkan sesi tugas (yang sudah dibuat di `tugas_guru`) ke pertemuan. Satu tugas per (pertemuan, anak)."""
    _periksa_tautan(sesi_id, pertemuan_ref, mulai, pertemuan_ke, siswa_id, tenggat, dibuat)
    return dasar.tulis(
        lambda kon: kon.execute(_SQL_SISIPKAN_TAUTAN, (sesi_id, pertemuan_ref, mulai, pertemuan_ke, siswa_id,
                                                       tenggat, dibuat)).lastrowid,
        path=path,
    )


def _baca_tautan(kon, pertemuan_ref: str, mulai: str, siswa_id: int) -> Optional[dict]:
    baris = kon.execute(_SQL_BACA_TAUTAN, (pertemuan_ref, mulai, siswa_id)).fetchone()
    if baris is None:
        return None
    sesi_id, pertemuan_ke, tenggat, dibuat = baris
    return {"sesi_id": sesi_id, "pertemuan_ke": pertemuan_ke, "tenggat": tenggat, "dibuat": dibuat}


_SQL_PERTEMUAN_SESI = ("SELECT sesi_id, pertemuan_ke, tenggat, pertemuan_ref FROM tugas_pertemuan "
                       "WHERE siswa_id = ? AND sesi_id IN ({tanda})")
PANJANG_POTONGAN_SESI = 500


def _pertemuan_sesi(kon, siswa_id: int, sesi_ids: list) -> dict:
    hasil = {}
    for awal in range(0, len(sesi_ids), PANJANG_POTONGAN_SESI):
        potongan = sesi_ids[awal:awal + PANJANG_POTONGAN_SESI]
        sql = _SQL_PERTEMUAN_SESI.format(tanda=", ".join("?" * len(potongan)))
        for sesi_id, pertemuan_ke, tenggat, ref in kon.execute(sql, (siswa_id, *potongan)).fetchall():
            hasil[int(sesi_id)] = {"pertemuan_ke": int(pertemuan_ke), "tenggat": tenggat, "pertemuan_ref": ref}
    return hasil


def pertemuan_untuk_sesi(siswa_id: int, sesi_ids, *, path=None) -> dict:
    """`{sesi_id: {"pertemuan_ke", "tenggat", "pertemuan_ref"}}` untuk sesi tugas anak ini yang tertaut ke pertemuan. Tidak membuat berkas.

    Disaring `siswa_id` di SQL: tautan anak lain tidak pernah keluar walau id sesinya diminta.
    """
    if type(siswa_id) is not int or siswa_id < SISWA_ID_MIN:
        raise ValueError("ID siswa tidak sah.")
    daftar = sorted({int(s) for s in sesi_ids})
    if not daftar:
        return {}
    return dasar.baca(lambda kon: _pertemuan_sesi(kon, siswa_id, daftar), {}, path=path)


def tugas_untuk_pertemuan(pertemuan_ref: str, mulai: str, siswa_id: int, *, path=None) -> Optional[dict]:
    """Tautan tugas untuk (pertemuan, anak), atau None. Tidak membuat berkas."""
    if not pertemuan.kunci_sah(pertemuan_ref) or not pertemuan.waktu_sah(mulai):
        raise ValueError("Kunci atau waktu pertemuan tidak sah.")
    if type(siswa_id) is not int or siswa_id < SISWA_ID_MIN:
        raise ValueError("ID siswa tidak sah.")
    return dasar.baca(lambda kon: _baca_tautan(kon, pertemuan_ref, mulai, siswa_id), None, path=path)

"""Cocok kelas: rentang kelas yang diajar tiap guru, dipakai menyaring guru pengganti, penempatan Private otomatis,
dan ganti guru (30 Nov 2026, menutup item plan sisa mockup).

Tabel aditif append-only `guru_kelas` di jadwal-private.db (`DDL_TAMBAHAN`); baris terbaru per guru berlaku. Guru
TANPA baris = bisa semua kelas (perilaku sebelum fitur ini tidak berubah sampai admin mengisi). Anak tanpa kelas di
profil = tidak disaring. Kelas anak dibaca dari `profil_belajar.kelas_sekolah` (latihan.db, ro). Bukan berkas *store*.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Dict, Iterable, Optional, Tuple

import auth
import jadwal_dasar as jd
import jadwal_private_dasar as dsr

TABEL = "guru_kelas"
KELAS_MIN, KELAS_MAKS = 1, 9


def _periksa(kelas_min, kelas_maks) -> Tuple[int, int]:
    if type(kelas_min) is not int or type(kelas_maks) is not int or not KELAS_MIN <= kelas_min <= kelas_maks <= KELAS_MAKS:
        raise jd.JadwalTidakSah("rentang kelas tidak sah")
    return kelas_min, kelas_maks


def simpan(guru_id: str, kelas_min, kelas_maks, *, oleh: str, kini: str, path=None) -> None:
    if not auth.id_akun_sah(guru_id):
        raise jd.JadwalTidakSah("guru tidak sah")
    a, b = _periksa(kelas_min, kelas_maks)
    if type(oleh) is not str or not 1 <= len(oleh) <= 64:
        raise jd.JadwalTidakSah("pelaku tidak sah")
    with dsr.dengan_tulis(path, buat=True) as kon:
        kon.execute("INSERT INTO guru_kelas (guru_id, kelas_min, kelas_maks, oleh, dibuat) VALUES (?,?,?,?,?)",
                    (guru_id, a, b, oleh, kini))


def rentang_semua(*, path=None) -> Dict[str, Tuple[int, int]]:
    def _f(kon):
        if not dsr.ada_tabel(kon, TABEL):
            return {}
        return {b["guru_id"]: (int(b["kelas_min"]), int(b["kelas_maks"])) for b in kon.execute(
            "SELECT g.guru_id, g.kelas_min, g.kelas_maks FROM guru_kelas g JOIN (SELECT guru_id, MAX(id) AS id "
            "FROM guru_kelas GROUP BY guru_id) t ON t.id = g.id")}
    try:
        return dsr.dengan_baca(path, _f, {})
    except dsr.GalatJadwalPrivate:
        return {}


def cocok(rentang: Dict[str, Tuple[int, int]], guru_id: str, kelas: Iterable[Optional[int]]) -> bool:
    """True bila guru boleh mengajar SEMUA kelas yang diberikan (None dilewati; guru tanpa rentang = semua)."""
    r = rentang.get(guru_id)
    if r is None:
        return True
    return all(k is None or r[0] <= k <= r[1] for k in kelas)


def kelas_siswa(siswa_ids) -> Dict[int, Optional[int]]:
    """{siswa_id: kelas_sekolah atau None} dari latihan.db (ro). Berkas/tabel tidak ada = semua None."""
    import database
    ids = sorted({int(i) for i in siswa_ids})
    path = Path(database.BAWAAN)
    if not ids or not path.exists():
        return {i: None for i in ids}
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as kon:
            kon.execute("PRAGMA query_only = ON")
            hasil = {int(a): b for a, b in kon.execute(
                "SELECT siswa_id, kelas_sekolah FROM profil_belajar WHERE siswa_id IN (%s)" % ",".join("?" * len(ids)), ids)}
    except sqlite3.Error:
        hasil = {}
    return {i: hasil.get(i) for i in ids}


def kelas_order(kon_admin, order_id: str) -> Tuple[Optional[int], ...]:
    """Kelas anak order Private ini (satu unsur), atau anggota kelompok Mini bila order Mini."""
    b = kon_admin.execute("SELECT siswa_id FROM kelas_order WHERE id=?", (order_id,)).fetchone()
    return () if b is None else tuple(kelas_siswa([int(b[0])]).values())


def kelas_pertemuan(kon_admin, pertemuan_id: int) -> Tuple[Optional[int], ...]:
    """Kelas semua anak di satu pertemuan (Private: anak order; Mini: semua anggota kelompok)."""
    ids = [int(r[0]) for r in kon_admin.execute(
        "SELECT o.siswa_id FROM jadwal_pertemuan s JOIN kelas_order o ON o.id = s.order_id WHERE s.id = ? "
        "UNION SELECT o.siswa_id FROM jadwal_pertemuan s JOIN jadwal_penempatan p ON p.kelompok_id = s.kelompok_id "
        "JOIN kelas_order o ON o.id = p.order_id WHERE s.id = ?", (pertemuan_id, pertemuan_id))]
    return tuple(kelas_siswa(ids).values())


def saring_blok(blok: Dict[str, tuple], kelas: Iterable[Optional[int]], rentang=None) -> Dict[str, tuple]:
    """Blok kapasitas hanya untuk guru yang cocok dengan semua kelas ini."""
    rentang = rentang_semua() if rentang is None else rentang
    kelas = tuple(kelas)
    return {g: b for g, b in blok.items() if cocok(rentang, g, kelas)}

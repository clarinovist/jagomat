"""Pembaca kartu pantauan `/admin/laporan` (baca-saja): corong per keluarga dan hasil Cek per materi.

Keluarga = satu akun orang tua (`ortu_login`); kohort = tanggal daftar WIB. Anak dihitung hanya lewat sambungan
`wali_anak` yang aktif: `cek_gratis.id_akun` dari mode anak adalah akun anak, jadi tidak dipakai sebagai kunci.
Bentuk waktu: `ortu_login.dibuat` UTC naif, `sesi.mulai` WIB naif, latihan harian dan lomba epoch.
"""
from __future__ import annotations

import logging
import sqlite3
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Optional, Tuple

import admin_pembayaran_semua as bayar
import admin_pemasukan as pemasukan
import database
import pantauan_dasar
from cek_gratis_skor import FORMAT_WAKTU, waktu_baku

_log = logging.getLogger(__name__)

HARI_CORONG = (7, 30)
HARI_RINCIAN = 30
BATAS_ORDER = pemasukan.BATAS_PEMASUKAN
PESAN_GALAT = "Data pantauan sedang tidak terbaca. Coba muat ulang sebentar lagi."
_GALAT = (pantauan_dasar.GalatPantauan, sqlite3.Error, OSError, ValueError)
# Kolom hitungan kunjungan di `BarisSumber` -> nilai `kunjungan.halaman`.
KOLOM_KUNJUNGAN = (("landing", "landing"), ("daftar_halaman", "daftar"), ("tka", "tka"),
                   ("tryout_mulai", "tka_tryout"), ("tryout_selesai", "tka_selesai"))
# Hanya anak yang pernah tersambung; sambungan aktifnya disaring di `_wali`.
_ANAK_ORTU = "siswa_id IN (SELECT siswa_id FROM wali_anak)"
_SQL_WALI = "SELECT siswa_id, id_akun FROM wali_anak WHERE dicabut IS NULL"
_SQL_CEK = "SELECT siswa_id, selesai_pada FROM cek_gratis WHERE " + _ANAK_ORTU
_SQL_SESI = "SELECT siswa_id, mulai FROM sesi WHERE mulai IS NOT NULL AND " + _ANAK_ORTU
_SQL_EPOCH = ("SELECT siswa_id, mulai_epoch FROM harian_sesi WHERE " + _ANAK_ORTU
              + " UNION ALL SELECT siswa_id, mulai_epoch FROM lomba_sesi WHERE " + _ANAK_ORTU)


@dataclass(frozen=True)
class Angka:
    """Banyak keluarga per tahap; `bayar` None = sumber pembayaran tidak terbaca utuh."""

    daftar: int
    mulai: int
    selesai: int
    kembali: int
    bayar: Optional[int]


@dataclass(frozen=True)
class Keluarga:
    tanggal: date
    sumber: Optional[str]
    tujuan: Optional[str]
    mulai: bool
    selesai: bool
    kembali: bool
    bayar: Optional[bool]


@dataclass(frozen=True)
class BarisSumber:
    """`kunci` None = keluarga tanpa catatan sumber; hitungan kunjungannya tidak berlaku (None)."""

    kunci: Optional[str]
    landing: Optional[int]
    daftar_halaman: Optional[int]
    tka: Optional[int]
    tryout_mulai: Optional[int]
    tryout_selesai: Optional[int]
    angka: Angka


@dataclass(frozen=True)
class BarisTujuan:
    kunci: Optional[str]
    angka: Angka


@dataclass(frozen=True)
class Corong:
    per_hari: tuple
    per_sumber: Tuple[BarisSumber, ...]
    per_tujuan: Tuple[BarisTujuan, ...]
    kosong: bool


@dataclass(frozen=True)
class BarisMateri:
    bulan: str
    kelas: int
    materi: str
    anak: int
    benar: int
    total: int


@dataclass(frozen=True)
class Kartu:
    """Isi satu kartu; `galat` terisi bila sumbernya tidak terbaca."""

    isi: object = None
    galat: str = ""


def _tanggal_wib_utc(teks: str) -> date:
    return (waktu_baku(teks) + pantauan_dasar.SELISIH_WIB).date()


def _tanggal_wib_epoch(epoch: float) -> date:
    return _tanggal_wib_utc(datetime.fromtimestamp(epoch, timezone.utc).strftime(FORMAT_WAKTU))


def _wali(kon) -> dict:
    return {siswa_id: id_akun for siswa_id, id_akun in kon.execute(_SQL_WALI)}


def _cek(kon, wali: dict) -> tuple:
    """(id akun yang anaknya punya baris cek, yang cek anaknya selesai)."""
    baris = [(wali[siswa], selesai) for siswa, selesai in kon.execute(_SQL_CEK) if siswa in wali]
    return {akun for akun, _ in baris}, {akun for akun, selesai in baris if selesai is not None}


def _kembali(kon, wali: dict, tanggal_daftar: dict) -> set:
    """Akun yang anaknya berkegiatan pada tanggal WIB sesudah tanggal daftar."""
    kegiatan = [(siswa, waktu_baku(mulai).date()) for siswa, mulai in kon.execute(_SQL_SESI)]
    kegiatan += [(siswa, _tanggal_wib_epoch(epoch)) for siswa, epoch in kon.execute(_SQL_EPOCH)]
    return {wali[siswa] for siswa, hari in kegiatan
            if siswa in wali and wali[siswa] in tanggal_daftar and hari > tanggal_daftar[wali[siswa]]}


def _lunas(path_admin, sekarang: float, wali: dict) -> Optional[set]:
    """Akun yang anaknya punya order lunas; None bila ada jenis yang gagal atau terpotong batas."""
    iso = datetime.fromtimestamp(sekarang, timezone.utc).strftime(FORMAT_WAKTU)
    baris, gagal = bayar.baca(path_admin, iso, batas=BATAS_ORDER)
    if gagal or any(n >= BATAS_ORDER for n in Counter(b.jenis for b in baris).values()):
        return None
    return {wali[b.siswa_id] for b in baris if b.status == bayar.S_LUNAS and b.siswa_id in wali}


def _baca_pantauan(mulai_tanggal: date, akhir: date) -> tuple:
    """(asal per akun, akun bertanda mulai cek, kunjungan per (halaman, sumber)); DB belum ada = semua kosong."""
    with pantauan_dasar.buka_baca() as kon:
        if kon is None:
            return {}, set(), {}
        asal = {b[0]: (b[1], b[2]) for b in kon.execute("SELECT id_akun, sumber, tujuan FROM asal_daftar")}
        mulai = {b[0] for b in kon.execute("SELECT id_akun FROM mulai_cek")}
        kunjungan = {(b[0], b[1]): b[2] for b in kon.execute(
            "SELECT halaman, sumber, SUM(jumlah) FROM kunjungan WHERE tanggal BETWEEN ? AND ? "
            "GROUP BY halaman, sumber", (mulai_tanggal.isoformat(), akhir.isoformat()))}
    return asal, mulai, kunjungan


def _keluarga(path_admin, sekarang: float, asal: dict, penanda_mulai: set) -> tuple:
    """(semua keluarga beserta tahap yang sudah dicapai, apakah pembayaran terbaca utuh)."""
    with database.buka() as kon:
        tanggal = {b[0]: _tanggal_wib_utc(b[1]) for b in kon.execute("SELECT id_akun, dibuat FROM ortu_login")}
        wali = _wali(kon)
        mulai, selesai = _cek(kon, wali)
        kembali = _kembali(kon, wali, tanggal)
    lunas = _lunas(path_admin, sekarang, wali)
    keluarga = [Keluarga(
        hari, *asal.get(akun, (None, None)), akun in mulai or akun in penanda_mulai, akun in selesai,
        akun in kembali, None if lunas is None else akun in lunas) for akun, hari in tanggal.items()]
    return keluarga, lunas is not None


def _angka(keluarga: list, bayar_terbaca: bool) -> Angka:
    return Angka(len(keluarga), sum(k.mulai for k in keluarga), sum(k.selesai for k in keluarga),
                 sum(k.kembali for k in keluarga), sum(k.bayar for k in keluarga) if bayar_terbaca else None)


def _dalam(keluarga: list, hari_ini: date, jumlah_hari: int) -> list:
    awal = hari_ini - timedelta(days=jumlah_hari - 1)
    return [k for k in keluarga if awal <= k.tanggal <= hari_ini]


def _per_sumber(rinci: list, kunjungan: dict, terbaca: bool) -> Tuple[BarisSumber, ...]:
    hasil = []
    for kunci in pantauan_dasar.SUMBER_SAH + (None,):
        anggota = [k for k in rinci if k.sumber == kunci]
        hitung = {kolom: None if kunci is None else kunjungan.get((halaman, kunci), 0)
                  for kolom, halaman in KOLOM_KUNJUNGAN}
        if anggota or any(hitung.values()):
            hasil.append(BarisSumber(kunci=kunci, angka=_angka(anggota, terbaca), **hitung))
    return tuple(hasil)


def baca_corong(path_admin, sekarang: float) -> Corong:
    """Corong 7 dan 30 hari serta rincian 30 hari per sumber dan tujuan. Galat baca diteruskan."""
    hari_ini = _tanggal_wib_epoch(sekarang)
    awal = hari_ini - timedelta(days=HARI_RINCIAN - 1)
    asal, penanda_mulai, kunjungan = _baca_pantauan(awal, hari_ini)
    keluarga, terbaca = _keluarga(path_admin, sekarang, asal, penanda_mulai)
    rinci = _dalam(keluarga, hari_ini, HARI_RINCIAN)
    return Corong(
        per_hari=tuple((n, _angka(_dalam(keluarga, hari_ini, n), terbaca)) for n in HARI_CORONG),
        per_sumber=_per_sumber(rinci, kunjungan, terbaca),
        per_tujuan=tuple(BarisTujuan(kunci, _angka([k for k in rinci if k.tujuan == kunci], terbaca))
                         for kunci in pantauan_dasar.TUJUAN_SAH + (None,)),
        kosong=not rinci and not kunjungan)


def baca_materi(sekarang: float) -> Tuple[BarisMateri, ...]:
    """Hasil Cek per kelas dan materi untuk bulan WIB ini dan bulan lalu, bulan terbaru dulu."""
    bulan = tuple("%04d-%02d" % butir for butir in pemasukan.bulan_mundur(sekarang, 2))
    with pantauan_dasar.buka_baca() as kon:
        if kon is None:
            return ()
        baris = kon.execute(
            "SELECT bulan, kelas, materi, anak, benar, total FROM materi_cek WHERE bulan IN (?, ?) "
            "ORDER BY bulan DESC, kelas, materi", bulan).fetchall()
    return tuple(BarisMateri(*b) for b in baris)


def _kartu(baca) -> Kartu:
    try:
        return Kartu(isi=baca())
    except _GALAT as galat:
        _log.warning("kartu pantauan tidak terbaca: %s", type(galat).__name__)
        return Kartu(galat=PESAN_GALAT)


def kartu_corong(path_admin, sekarang: float) -> Kartu:
    return _kartu(lambda: baca_corong(path_admin, sekarang))


def kartu_materi(sekarang: float) -> Kartu:
    return _kartu(lambda: baca_materi(sekarang))

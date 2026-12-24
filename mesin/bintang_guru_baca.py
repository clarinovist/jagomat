"""Pembaca metrik Bintang guru (KP-32): BACA-SAJA, per bulan WIB berjalan, tanpa skema dan tanpa tulisan.

Hanya hal yang sungguh punya sumber data yang diisi (keputusan Pemilik lewat orkestrator 2 Des 2026):

- izin dan ganti jadwal: `guru_izin` (izin DISETUJUI bertanggal dalam bulan) dan `sesi_pengganti` (izin yang penanganan
  terbarunya "jadwal ulang"). Hanya bila fitur izin guru hidup; mati = tidak tersedia (bukan "tak pernah izin").
- mau jadi pengganti: `pengganti_tawaran` (diterima / ditanggapi). Hanya bila sakelar kelas pengganti hidup.
- murid lanjut paket: anak yang paket Private/Mini-nya berakhir dalam bulan dan SUDAH bisa dinilai (sudah punya akses
  paket sejenis berikutnya yang mulai paling lambat 7 hari setelah berakhir, atau jendela 7 hari itu sudah lewat), dibagi
  menurut pemegang anak itu SAAT INI (guru penempatan, atau hasil ganti guru untuk Private; penempatan order lama dihapus
  saat perpanjangan, jadi guru lama yang sudah diganti tidak lagi tercatat; keterbatasan yang diterima).
- hadir, laporan tepat waktu, keluhan: sumbernya belum ada (hadir sesi mencatat kehadiran ANAK; laporan sesi tanpa waktu
  kirim; keluhan tanpa penyimpanan), jadi TIDAK diisi tebakan.

Sumber yang gagal dibaca menjadi None (tidak tersedia) dan namanya dicatat di `HasilBaca.gagal`, bukan nol.
"""
from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Dict, Iterable, Mapping, Tuple

import admin_store_core
import bintang_guru as B
import guru_izin
import guru_izin_aturan
import guru_murid_baca
import guru_pengganti_tawar as tawar
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import kelas_store

_log = logging.getLogger(__name__)
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
HARI_JENDELA_LANJUT = 7
SUMBER_IZIN, SUMBER_PENGGANTI, SUMBER_LANJUT = "izin", "pengganti", "lanjut"
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
         "November", "Desember")
_GALAT_KELAS = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError)
_GALAT_IZIN = (dsr.GalatJadwalPrivate, sqlite3.Error, OSError, ValueError)
_GALAT_TAWAR = (tawar.GalatTawaran, OSError, ValueError)

_SQL_IZIN = (
    "SELECT i.guru_id, COUNT(*) FROM guru_izin i JOIN guru_izin_putusan p ON p.izin_id = i.id "
    "WHERE p.putusan = 'disetujui' AND i.tanggal BETWEEN ? AND ? GROUP BY i.guru_id"
)
# Izin disetujui bulan ini yang penanganan TERBARU pertemuan terdampaknya jadwal ulang; satu izin dihitung sekali.
_SQL_UBAH = (
    "SELECT i.guru_id, COUNT(DISTINCT s.izin_id) FROM sesi_pengganti s "
    "JOIN (SELECT pertemuan_id, MAX(id) AS id FROM sesi_pengganti GROUP BY pertemuan_id) t ON t.id = s.id "
    "JOIN guru_izin i ON i.id = s.izin_id "
    "JOIN guru_izin_putusan p ON p.izin_id = i.id AND p.putusan = 'disetujui' "
    "WHERE s.cara = 'jadwal_ulang' AND i.tanggal BETWEEN ? AND ? GROUP BY i.guru_id"
)
# Akses yang berakhir dalam jendela; `lanjut` = ada akses lain paket sama milik anak yang sama, berakhir lebih akhir dan
# mulai paling lambat HARI_JENDELA_LANJUT hari setelah akses ini berakhir. Guru = guru kelompok (Mini) atau guru penempatan
# ANAK itu saat ini: satu anak hanya punya satu penempatan, dan penempatan order lama DIHAPUS saat perpanjangan ditempatkan
# (`jadwal_store._pensiunkan_penempatan_lama`), jadi penempatan per order tidak bisa dipakai. Untuk Private, `order_id` dan
# `kelompok_id` penempatan dipakai pemanggil untuk menimpa guru dengan hasil ganti guru order itu.
_SQL_LANJUT = (
    "SELECT COALESCE(k.guru_id, p.guru_id) AS guru_id, p.order_id AS order_id, p.kelompok_id AS kelompok_id, "
    "a.berakhir AS berakhir, EXISTS("
    "SELECT 1 FROM kelas_akses b JOIN kelas_order ob ON ob.id = b.order_id WHERE b.siswa_id = a.siswa_id "
    "AND b.order_id <> a.order_id AND ob.paket = oa.paket AND b.berakhir > a.berakhir "
    "AND b.mulai <= strftime('%Y-%m-%dT%H:%M:%S', a.berakhir, '+" + str(HARI_JENDELA_LANJUT) + " days')) AS lanjut "
    "FROM kelas_akses a JOIN kelas_order oa ON oa.id = a.order_id JOIN kelas_order os ON os.siswa_id = a.siswa_id "
    "JOIN jadwal_penempatan p ON p.order_id = os.id "
    "LEFT JOIN jadwal_kelompok k ON k.id = p.kelompok_id "
    "WHERE a.berakhir >= ? AND a.berakhir <= ? AND COALESCE(k.guru_id, p.guru_id) IS NOT NULL"
)


@dataclass(frozen=True)
class Bulan:
    """Bulan kalender WIB berjalan: label tampil, rentang tanggal WIB inklusif, dan rentang baku UTC [awal, akhir)."""

    label: str
    awal_wib: str
    akhir_wib: str
    awal_utc: str
    akhir_utc: str


@dataclass(frozen=True)
class HasilBaca:
    metrik: Mapping[str, B.Metrik]
    bulan: Bulan
    gagal: Tuple[str, ...] = ()


def _baku(waktu: datetime) -> str:
    return waktu.astimezone(timezone.utc).strftime(FORMAT_BAKU)


def bulan_dari(kini: str) -> Bulan:
    """Bulan WIB yang memuat `kini` (baku UTC naif `YYYY-MM-DDTHH:MM:SS`); isian tak sah = ValueError."""
    sekarang = datetime.strptime(kini[:19], FORMAT_BAKU).replace(tzinfo=timezone.utc).astimezone(jd.WIB)
    awal = datetime(sekarang.year, sekarang.month, 1, tzinfo=jd.WIB)
    depan = datetime(sekarang.year + (sekarang.month == 12), sekarang.month % 12 + 1, 1, tzinfo=jd.WIB)
    return Bulan("%s %d" % (BULAN[awal.month - 1], awal.year), awal.date().isoformat(),
                 (depan.date() - timedelta(days=1)).isoformat(), _baku(awal), _baku(depan))


def _baca_izin(bulan: Bulan) -> Tuple[Dict[str, int], Dict[str, int]]:
    def _f(kon):
        izin = {g: int(n) for g, n in kon.execute(_SQL_IZIN, (bulan.awal_wib, bulan.akhir_wib))} \
            if dsr.ada_tabel(kon, guru_izin.TABEL_IZIN) and dsr.ada_tabel(kon, guru_izin.TABEL_PUTUSAN) else {}
        ubah = {g: int(n) for g, n in kon.execute(_SQL_UBAH, (bulan.awal_wib, bulan.akhir_wib))} \
            if izin and dsr.ada_tabel(kon, guru_izin.TABEL_PENGGANTI) else {}
        return izin, ubah
    return dsr.dengan_baca(None, _f, ({}, {}))


def _pemegang_order(kon) -> Dict[str, str]:
    """{order_id: guru hasil ganti guru}; riwayat tak terbaca = ValueError (metrik lanjut tidak tersedia)."""
    ganti = guru_murid_baca.guru_ganti_per_order(kon)
    if ganti is None:
        raise ValueError("riwayat ganti guru tidak terbaca")
    return ganti


def _baca_lanjut(bulan: Bulan, kini: str, path_admin) -> Dict[str, Tuple[int, int]]:
    """{id guru: (lanjut, bisa dinilai)}; anak yang belum lanjut tapi jendelanya belum lewat belum dinilai."""
    batas = _baku(datetime.strptime(kini[:19], FORMAT_BAKU).replace(tzinfo=timezone.utc)
                  - timedelta(days=HARI_JENDELA_LANJUT))
    hasil: Dict[str, Tuple[int, int]] = {}
    with kelas_store.buka(path_admin) as kon:
        pemegang = _pemegang_order(kon)
        for guru_id, order_id, kelompok_id, berakhir, lanjut in kon.execute(_SQL_LANJUT, (bulan.awal_utc, kini[:19])):
            if kelompok_id is None:
                guru_id = pemegang.get(order_id, guru_id)
            if not lanjut and berakhir > batas:
                continue
            ya, total = hasil.get(guru_id, (0, 0))
            hasil[guru_id] = (ya + (1 if lanjut else 0), total + 1)
    return hasil


def _coba(nama: str, galat, fungsi, gagal: list):
    try:
        return fungsi()
    except galat as sebab:
        _log.warning("sumber bintang guru tidak terbaca: %s (%s)", nama, type(sebab).__name__)
        gagal.append(nama)
        return None


def baca(guru_ids: Iterable[str], kini: str, *, path_admin) -> HasilBaca:
    """Metrik tiap id akun guru untuk bulan WIB yang memuat `kini`; sumber mati/gagal = hal itu tidak tersedia."""
    bulan = bulan_dari(kini)
    gagal: list = []
    izin = _coba(SUMBER_IZIN, _GALAT_IZIN, lambda: _baca_izin(bulan), gagal) if guru_izin_aturan.aktif() else None
    pengganti = (_coba(SUMBER_PENGGANTI, _GALAT_TAWAR, lambda: tawar.rekap_tanggapan(bulan.awal_utc, bulan.akhir_utc), gagal)
                 if tawar.aktif() else None)
    lanjut = _coba(SUMBER_LANJUT, _GALAT_KELAS, lambda: _baca_lanjut(bulan, kini, path_admin), gagal)
    metrik = {}
    for guru in guru_ids:
        metrik[guru] = B.Metrik(
            izin=None if izin is None else izin[0].get(guru, 0),
            ubah=None if izin is None else izin[1].get(guru, 0),
            pengganti=None if pengganti is None else pengganti.get(guru, (0, 0)),
            lanjut=None if lanjut is None else lanjut.get(guru, (0, 0)),
        )
    return HasilBaca(metrik, bulan, tuple(gagal))

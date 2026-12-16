"""Butir antrean Hari ini untuk grup Guru: izin menunggu, izin tanpa pengganti, tawaran belum dijawab.

Baca-saja tanpa skema baru: hanya fungsi baca yang sudah ada (`guru_izin`, `kapasitas_baca`,
`guru_pengganti_tawar`). Tiap sumber dibaca sendiri dan dijaga gerbangnya; galat baca satu sumber berarti
hitungannya 0 (butir itu tidak tampil) dan jenis galatnya dicatat. Keluaran hanya angka, tanpa nama guru atau anak.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Optional, Tuple

import guru_izin
import guru_izin_aturan
import guru_jadwal_tetap_aturan
import guru_jadwal_tetap_dasar as tetap
import guru_pengganti_tawar as gpt
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import kapasitas_baca as kb
import pengganti_cek
from admin_antrean_pages import ItemAntrean

_log = logging.getLogger(__name__)
WIB = timezone(timedelta(hours=7))
GALAT_BACA = (dsr.GalatJadwalPrivate, tetap.GalatTetap, gpt.GalatTawaran,  # turunan langsung Exception
              sqlite3.Error, ValueError, OSError, RuntimeError, KeyError, TypeError)
JALUR_KAPASITAS = "/admin/jadwal/kapasitas"
JALUR_PERLU_KEPUTUSAN = JALUR_KAPASITAS + "#h-pengajuan"  # kartu "Perlu keputusan" di peta kapasitas
JALUR_PENGGANTI = "/admin/jadwal/pengganti"


def _aman(sumber: str, hitung: Callable[[], int]) -> int:
    """Hitungan satu sumber; galat baca = 0 dan jenis galat dicatat (tanpa isi data)."""
    try:
        return hitung()
    except GALAT_BACA as galat:
        _log.warning("Antrean Guru: %s tidak terbaca (%s); butir dilewati", sumber, type(galat).__name__)
        return 0


def _hitung_izin_menunggu() -> int:
    if not guru_izin_aturan.aktif():
        return 0
    aktif = kb.guru_aktif()
    return sum(1 for izin in guru_izin.izin_menunggu() if izin.guru_id in aktif)


def _hitung_izin_tanpa_pengganti(sekarang: float) -> int:
    if not guru_izin_aturan.aktif():
        return 0
    hari = datetime.fromtimestamp(sekarang, WIB).date()
    disetujui = guru_izin.izin_disetujui_sejak(hari.isoformat())
    if not disetujui:
        return 0
    akhir = max(date.fromisoformat(izin.tanggal) for izin in disetujui) + timedelta(days=1)
    _peta, _guru_map, sesi = kb.baca(hari, akhir)
    ditangani = guru_izin.penanganan()
    pasangan = {(izin.guru_id, izin.tanggal) for izin in disetujui}
    return sum(
        1 for s in sesi
        if (s["guru_asal"], jd.tanggal_wib(s["mulai"]).isoformat()) in pasangan and s["id"] not in ditangani
    )


def _tawaran_menunggu() -> list:
    if not gpt.aktif():
        return []
    return [t for t in gpt.semua_tawaran() if t.get("status") == gpt.STATUS_DITAWARKAN]


def _hitung_tawaran_belum_dijawab() -> int:
    return len(_tawaran_menunggu())


def _hitung_tawaran_lewat_ingat(sekarang: float) -> int:
    """Tawaran belum dijawab selama batas menjawab (Aturan les) atau lebih (P9-3); waktu tawaran = waktu baku UTC naif."""
    kini = datetime.fromtimestamp(sekarang, timezone.utc).strftime(pengganti_cek.FORMAT_BAKU)
    menit_ingat = pengganti_cek.menit_ingat()
    return sum(1 for t in _tawaran_menunggu()
               if pengganti_cek.menit_sejak(t["ditawarkan_pada"], kini) >= menit_ingat)


def jumlah_izin_menunggu() -> int:
    return _aman("izin menunggu", _hitung_izin_menunggu)


def jumlah_izin_tanpa_pengganti(sekarang: float) -> int:
    return _aman("izin tanpa pengganti", lambda: _hitung_izin_tanpa_pengganti(sekarang))


def jumlah_tawaran_belum_dijawab() -> int:
    return _aman("tawaran pengganti", _hitung_tawaran_belum_dijawab)


def jumlah_tawaran_lewat_ingat(sekarang: float) -> int:
    return _aman("tawaran pengganti lewat batas ingat", lambda: _hitung_tawaran_lewat_ingat(sekarang))


def jumlah_perubahan() -> int:
    """Hanya usulan guru aktif yang bisa diputus di halaman kapasitas."""
    if not guru_jadwal_tetap_aturan.guru_jadwal_tetap_aktif():
        return 0
    return _aman("perubahan jadwal", lambda: len(set(tetap.menunggu_semua()).intersection(kb.guru_aktif())))


def butir_guru(sekarang: float, menunggu: Optional[int] = None, *, perubahan=0, tanpa=None) -> Tuple[ItemAntrean, ...]:
    """Baris agregat grup Guru (urutan: izin menunggu, izin tanpa pengganti, tawaran); kosong bila tidak ada."""
    hasil = []
    menunggu = jumlah_izin_menunggu() if menunggu is None else menunggu
    if menunggu:
        hasil.append(ItemAntrean(
            "penting", "%d izin guru menunggu keputusan" % menunggu,
            "Setujui atau tolak izin guru di peta kapasitas. Sesi yang terdampak disusun setelah izin disetujui.",
            JALUR_PERLU_KEPUTUSAN, "Tinjau", utama=True))
    if perubahan:
        hasil.append(ItemAntrean(
            "penting", "%d perubahan jadwal tetap menunggu keputusan" % perubahan,
            "Periksa perubahan jam mengajar dan pertemuan yang terdampak.",
            JALUR_PERLU_KEPUTUSAN, "Tinjau", utama=True))
    tanpa = jumlah_izin_tanpa_pengganti(sekarang) if tanpa is None else tanpa
    if tanpa:
        hasil.append(ItemAntrean(
            "penting", "%d sesi terdampak izin belum ada pengganti" % tanpa,
            "Izin sudah disetujui tetapi sesi di tanggal itu belum ditangani: pilih guru pengganti atau jadwal "
            "ulang bersama orang tua.",
            JALUR_PERLU_KEPUTUSAN, "Cari pengganti", utama=True))
    belum = jumlah_tawaran_belum_dijawab()
    lewat = min(belum, jumlah_tawaran_lewat_ingat(sekarang))
    if lewat:
        hasil.append(ItemAntrean(
            "penting", "%d tawaran guru pengganti belum dijawab lebih dari %d jam" % (lewat, pengganti_cek.jam_ingat()),
            "Tawarkan ke guru lain atau batalkan tawaran itu di kartu Perlu keputusan.",
            JALUR_PERLU_KEPUTUSAN, "Cari pengganti"))
    sisa = belum - lewat
    if sisa:
        hasil.append(ItemAntrean(
            "tinjau", "%d tawaran guru pengganti belum dijawab" % sisa,
            "Guru yang ditawari sesi pengganti belum menjawab. Pantau di halaman pengganti.",
            JALUR_PENGGANTI, "Lihat"))
    return tuple(hasil)

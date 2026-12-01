"""Data tambahan Laporan Perkembangan lengkap (Fase 7 sisa mockup, K-F/K-F2): riwayat skor semua cek, aspek berpikir,
perilaku belajar, dan catatan guru akhir paket. Hanya SELECT di latihan.db (+ guru-catatan.db untuk catatan).

- Riwayat skor: cek gratis pertama + SETIAP cek ulang berskor (K-F2), urut waktu.
- Aspek berpikir: hanya bila cek pertama DAN cek ulang terakhir sama-sama 20 soal (blueprint) dan butirnya bertingkat;
  dihitung ulang dari butir soal lewat pembaca proses yang sudah dipakai Peta (`cek_ringkasan_proses`, hanya dipanggil).
- Perilaku belajar: soal dilewati, rata-rata detik per soal dijawab, jumlah jawaban terburu-buru (jenis "cepat"),
  jumlah jawaban diganti (dan maksimum per soal), serta total waktu sesi (selesai - mulai).
Tanpa kunci, jawaban benar, malrule, atau kode diagnosis di hasil. Galat baca bagian tertentu = bagian itu None.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import List, Optional

import catatan_akhir_paket
import cek_ulang
import guru_catatan_dasar

_log = logging.getLogger(__name__)
JUMLAH_BLUEPRINT = 20


def riwayat_skor(kon, siswa_id: int) -> List[dict]:
    hasil = []
    awal = kon.execute("SELECT skor, selesai_pada FROM cek_gratis WHERE siswa_id=? AND skor IS NOT NULL",
                       (siswa_id,)).fetchone()
    if awal is not None:
        hasil.append({"label": "Cek pertama", "skor": int(awal[0]), "waktu": awal[1]})
    if cek_ulang.ada(kon):
        for nomor, b in enumerate(kon.execute("SELECT skor, selesai_pada FROM cek_ulang WHERE siswa_id=? AND skor IS NOT "
                                              "NULL ORDER BY id", (siswa_id,)).fetchall(), start=1):
            hasil.append({"label": "Cek ulang %d" % nomor, "skor": int(b[0]), "waktu": b[1]})
    return hasil


def _sesi_dua(kon, siswa_id: int):
    awal = kon.execute("SELECT sesi_id FROM cek_gratis WHERE siswa_id=?", (siswa_id,)).fetchone()
    akhir = kon.execute("SELECT sesi_id, order_id FROM cek_ulang WHERE siswa_id=? AND skor IS NOT NULL ORDER BY id DESC "
                        "LIMIT 1", (siswa_id,)).fetchone() if cek_ulang.ada(kon) else None
    if awal is None or akhir is None or awal[0] is None or akhir[0] is None:
        return None
    return int(awal[0]), int(akhir[0]), akhir[1]


def _soal(kon, sesi_id: int) -> list:
    import cek_ringkasan_proses
    return cek_ringkasan_proses._soal(kon, sesi_id)


def _aspek(soal: list) -> Optional[list]:
    from peta_laporan_snapshot_v4 import hitung_aspek
    if len(soal) != JUMLAH_BLUEPRINT or any(b["tingkat"] is None for b in soal):
        return None
    return hitung_aspek(soal)


def _perilaku(soal: list, durasi_detik: Optional[int] = None) -> dict:
    dijawab = [b for b in soal if b["dijawab"]]
    detik = [b["detik"] for b in dijawab if b["detik"] is not None]
    ganti = [int(b.get("ganti") or 0) for b in soal]
    return {"dilewati": sum(1 for b in soal if not b["dijawab"]), "jumlah": len(soal),
            "rata_detik": round(sum(detik) / len(detik)) if detik else None,
            "cepat": sum(1 for b in soal if b.get("jenis") == "cepat"),
            "ganti": sum(ganti), "maks_ganti": max(ganti, default=0),
            "durasi_detik": durasi_detik}


def _durasi(kon, sesi_id: int) -> Optional[int]:
    """Total detik sesi (selesai - mulai), atau None bila waktu kosong/tak terbaca."""
    import cek_ringkasan_proses
    baris = kon.execute("SELECT mulai, selesai FROM sesi WHERE id=?", (sesi_id,)).fetchone()
    if baris is None:
        return None
    return cek_ringkasan_proses._durasi_detik(baris["mulai"], baris["selesai"])


def _order_cek_ulang(kon, siswa_id: int) -> Optional[str]:
    if not cek_ulang.ada(kon):
        return None
    b = kon.execute("SELECT order_id FROM cek_ulang WHERE siswa_id=? AND skor IS NOT NULL ORDER BY id DESC LIMIT 1",
                    (siswa_id,)).fetchone()
    return None if b is None else b[0]


def _banding(kon, siswa_id: int):
    """(aspek, perilaku) kedua cek, masing-masing None bila belum bisa dibandingkan."""
    dua = _sesi_dua(kon, siswa_id)
    if dua is None:
        return None, None
    try:
        soal_awal, soal_akhir = _soal(kon, dua[0]), _soal(kon, dua[1])
    except (sqlite3.Error, ValueError, KeyError) as galat:
        _log.warning("proses cek laporan perkembangan tidak terbaca: %s", type(galat).__name__)
        return None, None
    if not soal_awal or not soal_akhir:
        return None, None
    a, b = _aspek(soal_awal), _aspek(soal_akhir)
    perilaku = (_perilaku(soal_awal, _durasi(kon, dua[0])), _perilaku(soal_akhir, _durasi(kon, dua[1])))
    return ((a, b) if a is not None and b is not None else None), perilaku


def lengkap(kon, siswa_id: int) -> dict:
    """{riwayat, aspek: (awal, akhir) atau None, perilaku: (awal, akhir) atau None, catatan: dict atau None}."""
    aspek, perilaku = _banding(kon, siswa_id)
    order_id = _order_cek_ulang(kon, siswa_id)
    catatan = None
    try:
        catatan = catatan_akhir_paket.terbaru(order_id) if order_id else None
    except guru_catatan_dasar.GalatCatatanSesi as galat:
        _log.warning("catatan akhir paket tidak terbaca: %s", type(galat).__name__)
    return {"riwayat": riwayat_skor(kon, siswa_id), "aspek": aspek, "perilaku": perilaku, "catatan": catatan}

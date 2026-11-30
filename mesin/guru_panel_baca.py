"""Data Panel Guru (beranda mockup 28 Nov): jadwal hari ini, angka Minggu ini, dan daftar Perlu kamu kerjakan.

Hanya SELECT / baca mode ro. Guru selalu dari sesi (disuntik pemanggil). Kepemilikan memakai pembaca yang sudah ada
(`guru_pengganti` untuk jadwal + pengganti, `guru_periksa_baca.antrean`, `guru_catatan_akhir_http.perlu_diisi`).
Tiap sumber gagal baca = bagiannya kosong, beranda tetap tampil. Keluaran tanpa kontak, kunci, malrule, atau kode
diagnosis; siswa_id/order_id hanya dipakai untuk href milik guru ini (profil murid) dan tidak dirender sebagai teks.

Rumus Minggu ini (Senin 00.00 s.d. Minggu 24.00 WIB), hanya pertemuan guru ini sendiri (bukan pengganti):
- sesi mengajar = pertemuan tak dibatalkan di minggu ini;
- kehadiran = jumlah status "hadir" / semua status tercatat di jurnal pertemuan minggu ini yang sudah mulai;
- tugas tepat waktu = tugas guru bertenggat minggu ini s.d. hari ini yang dikirim anak paling lambat hari tenggat
  (WIB) / semua tugas itu. Tanpa data = None (tampil "–").
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, List, Optional, Tuple

import admin_store
import admin_store_core
import guru_jadwal_baca as jb
import guru_pengganti
import guru_pertemuan_aturan as aturan_pertemuan
import guru_pertemuan_dasar as catatan
import jadwal_store as js

_log = logging.getLogger(__name__)
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
JAM_WIB = timedelta(hours=7)
_GALAT_JADWAL = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)
_SQL_MINGGU = (
    "SELECT s.id, s.ke, s.mulai, k.id AS id_awal FROM jadwal_pertemuan s JOIN jadwal_kelompok k ON k.id=s.kelompok_id "
    "WHERE k.guru_id=? AND s.dibatalkan=0 AND s.mulai>=? AND s.mulai<? "
    "UNION SELECT s.id, s.ke, s.mulai, s.order_id AS id_awal FROM jadwal_pertemuan s "
    "JOIN jadwal_penempatan p ON p.order_id=s.order_id "
    "WHERE p.guru_id=? AND p.kelompok_id IS NULL AND s.kelompok_id IS NULL AND s.dibatalkan=0 "
    "AND s.mulai>=? AND s.mulai<?"
)


def ke_wib(baku: str) -> datetime:
    return datetime.strptime(baku, FORMAT_BAKU) + JAM_WIB


def _baku(wib: datetime) -> str:
    return (wib - JAM_WIB).strftime(FORMAT_BAKU)


def batas_hari(kini: str) -> Tuple[str, str]:
    """(awal, akhir) hari WIB yang memuat `kini`, dalam waktu baku UTC."""
    awal = datetime.combine(ke_wib(kini).date(), datetime.min.time())
    return _baku(awal), _baku(awal + timedelta(days=1))


def batas_minggu(kini: str) -> Tuple[str, str]:
    """(Senin 00.00, Senin berikut 00.00) WIB minggu yang memuat `kini`, dalam waktu baku UTC."""
    hari = ke_wib(kini).date()
    senin = datetime.combine(hari - timedelta(days=hari.weekday()), datetime.min.time())
    return _baku(senin), _baku(senin + timedelta(days=7))


def _baca_jadwal(fungsi, bawaan):
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            return fungsi(kon)
    except _GALAT_JADWAL as galat:
        _log.warning("panel guru: jadwal tidak terbaca: %s", type(galat).__name__)
        return bawaan


def _total_pertemuan(kon, p: dict) -> Optional[int]:
    if p.get("kelompok_id"):
        baris = kon.execute("SELECT COUNT(*) FROM jadwal_pertemuan WHERE kelompok_id=?", (p["kelompok_id"],)).fetchone()
    else:
        baris = kon.execute("SELECT COUNT(*) FROM jadwal_pertemuan WHERE order_id=(SELECT order_id FROM "
                            "jadwal_pertemuan WHERE id=?)", (p["id"],)).fetchone()
    return int(baris[0]) if baris and baris[0] else None


def _lengkapi(kon, p: dict) -> dict:
    """Tambah `order_id` (Private), `lokasi` (Mini), `kelompok_id`, dan total pertemuan paket."""
    baris = kon.execute("SELECT s.order_id, s.kelompok_id, k.lokasi FROM jadwal_pertemuan s "
                        "LEFT JOIN jadwal_kelompok k ON k.id=s.kelompok_id WHERE s.id=?", (p["id"],)).fetchone()
    tambahan = {"order_id": baris["order_id"], "kelompok_id": baris["kelompok_id"], "lokasi": baris["lokasi"]} \
        if baris else {"order_id": None, "kelompok_id": p.get("kelompok_id"), "lokasi": None}
    hasil = {**p, **tambahan}
    return {**hasil, "total": _total_pertemuan(kon, hasil)}


def jadwal_hari_ini(guru_id: str, kini: str) -> List[dict]:
    """Pertemuan guru ini (termasuk sebagai pengganti) yang mulai hari ini WIB dan belum selesai, urut waktu."""
    awal, akhir = batas_hari(kini)

    def _muat(kon) -> List[dict]:
        calon = {p["id"]: p for p in guru_pengganti.pertemuan_dalam_jendela(kon, guru_id, kini)}
        calon.update({p["id"]: p for p in guru_pengganti.pertemuan_mendatang(kon, guru_id, kini)})
        hasil = []
        for p in calon.values():
            selesai = _baku(ke_wib(p["mulai"]) + timedelta(minutes=int(p["menit"])))
            if awal <= p["mulai"] < akhir and selesai > kini and not p.get("dibatalkan"):
                hasil.append(_lengkapi(kon, p))
        return sorted(hasil, key=lambda p: (p["mulai"], p["id"]))
    return _baca_jadwal(_muat, [])


def _pertemuan_minggu(guru_id: str, kini: str) -> List[dict]:
    awal, akhir = batas_minggu(kini)
    return _baca_jadwal(lambda kon: [dict(b) for b in kon.execute(
        _SQL_MINGGU, (guru_id, awal, akhir, guru_id, awal, akhir)).fetchall()], [])


def _persen(bagian: int, total: int) -> Optional[int]:
    return round(100 * bagian / total) if total else None


def _kehadiran(pertemuan: Iterable[dict], kini: str) -> Optional[int]:
    hadir = semua = 0
    for p in pertemuan:
        if p["mulai"] > kini:
            continue
        try:
            status = catatan.terkini(aturan_pertemuan.kunci_pertemuan(p["id_awal"], int(p["ke"])), p["mulai"])["hadir"]
        except (catatan.GalatCatatan, ValueError, OSError, sqlite3.Error):
            continue
        semua += len(status)
        hadir += sum(1 for s in status.values() if s == "hadir")
    return _persen(hadir, semua)


def _tugas_tepat(guru_id: str, kini: str) -> Optional[int]:
    import guru_periksa_baca as periksa
    import guru_tugas_buat as gtb
    awal = ke_wib(batas_minggu(kini)[0]).date()
    hari_ini = ke_wib(kini).date()
    try:
        tugas = [t for t in periksa._tugas_guru_tertaut(guru_id, kini)
                 if t.get("tenggat") and awal <= date.fromisoformat(t["tenggat"]) <= hari_ini]
        if not tugas:
            return None
        skor = gtb.skor_sesi(tugas)
        waktu = periksa._waktu_selesai([t["sesi_id"] for t in tugas])
    except Exception as galat:  # noqa: BLE001 - angka hilang, beranda tetap tampil
        _log.warning("panel guru: tugas tidak terbaca: %s", type(galat).__name__)
        return None
    tepat = sum(1 for t in tugas if skor.get(t["sesi_id"], {}).get("selesai") and waktu.get(t["sesi_id"])
                and ke_wib(waktu[t["sesi_id"]]).date() <= date.fromisoformat(t["tenggat"]))
    return _persen(tepat, len(tugas))


def minggu_ini(guru_id: str, kini: str, *, tugas_aktif: bool) -> Dict[str, Optional[int]]:
    pertemuan = _pertemuan_minggu(guru_id, kini)
    return {"sesi": len(pertemuan), "hadir": _kehadiran(pertemuan, kini),
            "tugas": _tugas_tepat(guru_id, kini) if tugas_aktif else None}


def catatan_belum_diisi(guru_id: str, kini: str) -> List[dict]:
    """Pertemuan dalam jendela catat (sudah mulai) yang belum punya jurnal, terbaru dulu."""
    berlangsung = _baca_jadwal(lambda kon: guru_pengganti.pertemuan_dalam_jendela(kon, guru_id, kini), [])
    if not berlangsung:
        return []
    try:
        sudah = catatan.punya_jurnal([(p["kunci"], p["mulai"]) for p in berlangsung])
    except (catatan.GalatCatatan, OSError, sqlite3.Error) as galat:
        _log.warning("panel guru: jurnal tidak terbaca: %s", type(galat).__name__)
        return []
    return [p for p in berlangsung if (p["kunci"], p["mulai"]) not in sudah]


def antrean_periksa(guru_id: str, kini: str) -> List[dict]:
    import guru_periksa_baca as periksa
    try:
        return periksa.antrean(guru_id, kini)
    except Exception as galat:  # noqa: BLE001 - antrean hilang, beranda tetap tampil
        _log.warning("panel guru: antrean periksa tidak terbaca: %s", type(galat).__name__)
        return []


def catatan_akhir(guru_id: str, kini: str) -> List[dict]:
    import guru_catatan_akhir_http as akhir
    if not akhir.aktif():
        return []
    try:
        return akhir.perlu_diisi(guru_id, kini)
    except Exception as galat:  # noqa: BLE001
        _log.warning("panel guru: catatan akhir tidak terbaca: %s", type(galat).__name__)
        return []


def nama_anak(ids) -> Dict[int, str]:
    import guru_jadwal_http
    return guru_jadwal_http._nama_anak(ids)


__all__ = ["jadwal_hari_ini", "minggu_ini", "catatan_belum_diisi", "antrean_periksa", "catatan_akhir", "nama_anak",
           "batas_hari", "batas_minggu", "ke_wib", "jb"]

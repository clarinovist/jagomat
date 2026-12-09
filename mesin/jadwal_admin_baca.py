"""Baca saja untuk layar admin Mini (mockup L.mini dan L.miniD). Tanpa tulis dan tanpa nama anak.

Dipanggil handler admin dengan koneksi yang sudah dibuka. Waktu "sekarang" sudah dalam bentuk baku
(`kelas_dasar.ke_baku`), sama dengan pembanding `jadwal_pertemuan.mulai`.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import database
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as jurnal
import guru_tugas_baca as tugas_baca
import guru_tugas_dasar as tugas_dasar
import guru_tugas_pertemuan as gtp

STATUS_HADIR = "hadir"
_GALAT_BACA = (jurnal.GalatCatatan, tugas_dasar.GalatTugas, ValueError, OSError, sqlite3.Error)
_log = logging.getLogger(__name__)


def pertemuan_berikut(kon, kini: str) -> Dict[str, int]:
    """{kelompok_id: ke} untuk pertemuan aktif pertama yang belum mulai; kelompok tanpa sisa pertemuan tidak ada."""
    baris = kon.execute(
        "SELECT kelompok_id, ke FROM jadwal_pertemuan WHERE kelompok_id IS NOT NULL AND dibatalkan=0 AND mulai>=? "
        "ORDER BY kelompok_id, mulai, ke", (kini,)).fetchall()
    hasil: Dict[str, int] = {}
    for b in baris:
        hasil.setdefault(b["kelompok_id"], int(b["ke"]))
    return hasil


def siswa_per_kelompok(kon, kelompok_ids: Sequence[str]) -> Dict[str, List[int]]:
    """{kelompok_id: [siswa_id anggota]} untuk kelompok yang diminta, satu kueri batch (tanpa N+1).

    Order tanpa siswa dilewati; daftar id kosong tidak menyentuh DB (`IN ()` tidak sah di SQLite).
    """
    ids = tuple(sorted(set(kelompok_ids)))
    if not ids:
        return {}
    baris = kon.execute(
        "SELECT p.kelompok_id, o.siswa_id FROM jadwal_penempatan p JOIN kelas_order o ON o.id=p.order_id "
        "WHERE p.kelompok_id IN (%s)" % ",".join("?" * len(ids)), ids).fetchall()
    hasil: Dict[str, List[int]] = {}
    for b in baris:
        if b["siswa_id"] is not None:
            hasil.setdefault(b["kelompok_id"], []).append(int(b["siswa_id"]))
    return hasil


def _jurnal_pertemuan(kelompok_id: str, sesi: Mapping) -> Optional[Mapping[str, str]]:
    """{order_id: status} jurnal satu pertemuan; galat baca = None (kolom hadir tampil strip, tidak mengarang)."""
    try:
        return jurnal.terkini(aturan.kunci_pertemuan(kelompok_id, sesi["ke"]), sesi["mulai"])["hadir"]
    except _GALAT_BACA as galat:
        _log.warning("jurnal anggota tidak terbaca: %s", type(galat).__name__)
        return None


def _hadir_anggota(order_id: str, jalan: Sequence[Mapping], jurnal_per_sesi: Mapping[int, Optional[Mapping]]) -> dict:
    """Hadir x dari y pertemuan yang sudah mulai; x None bila ada jurnal yang tidak terbaca."""
    if any(jurnal_per_sesi.get(s["ke"]) is None for s in jalan):
        return {"hadir": None, "jumlah": len(jalan)}
    hadir = sum(1 for s in jalan if jurnal_per_sesi[s["ke"]].get(order_id) == STATUS_HADIR)
    return {"hadir": hadir, "jumlah": len(jalan)}


def _tugas_pasangan(kelompok_id: str, jalan: Sequence[Mapping], siswa_ids: Sequence[int]) -> List[Tuple[int, int]]:
    """Pasangan (siswa_id, sesi_id) untuk tugas yang sudah dibuat pada pertemuan kelompok ini (baca saja)."""
    pasangan = []
    for s in jalan:
        kunci = aturan.kunci_pertemuan(kelompok_id, s["ke"])
        for siswa in siswa_ids:
            tautan = gtp.tugas_untuk_pertemuan(kunci, s["mulai"], siswa)
            if tautan:
                pasangan.append((siswa, int(tautan["sesi_id"])))
    return pasangan


def _tugas_anggota(kelompok_id: str, jalan: Sequence[Mapping], siswa_ids: Sequence[int]) -> Optional[dict]:
    """{siswa_id: {"tugas": n, "belum": m}}: n tugas yang punya skor, m yang belum dikirim (tidak selesai)."""
    try:
        pasangan = _tugas_pasangan(kelompok_id, jalan, siswa_ids)
        with database.buka() as kon:
            skor = tugas_baca.skor_ringkas(kon, [(sesi_id, siswa) for siswa, sesi_id in pasangan])
    except _GALAT_BACA as galat:
        _log.warning("tugas anggota tidak terbaca: %s", type(galat).__name__)
        return None
    hasil = {siswa: {"tugas": 0, "belum": 0} for siswa in siswa_ids}
    for siswa, sesi_id in pasangan:
        if sesi_id in skor:
            hasil[siswa]["tugas"] += 1
            hasil[siswa]["belum"] += 0 if skor[sesi_id]["selesai"] else 1
    return hasil


def _ringkas_tugas(tugas: Optional[Mapping], siswa_id: int) -> dict:
    """Tugas satu anak; `None` bila pembacaan tugas gagal (tidak diisi angka karangan)."""
    if tugas is None:
        return {"tugas": None, "belum": None}
    return {"tugas": tugas[siswa_id]["tugas"], "belum": tugas[siswa_id]["belum"]}


def status_anggota(kelompok_id: str, sesi: Sequence[Mapping], anggota: Sequence[Mapping], kini: str) -> Dict[str, dict]:
    """{order_id: {"hadir", "jumlah", "tugas", "belum"}} per anggota (baca saja, untuk tab Anggota L.miniD).

    `jumlah` = pertemuan aktif yang sudah mulai; `hadir` dari jurnal pertemuan itu. `tugas` = tugas pertemuan yang
    punya skor di latihan; `belum` = yang belum dikirim. Bagian yang galat dibaca = None, tidak diisi angka karangan.
    """
    jalan = [s for s in sesi if not s["dibatalkan"] and s["mulai"] <= kini]
    jurnal_per_sesi = {s["ke"]: _jurnal_pertemuan(kelompok_id, s) for s in jalan}
    siswa_ids = [a["siswa_id"] for a in anggota]
    tugas = _tugas_anggota(kelompok_id, jalan, siswa_ids)
    hasil = {}
    for a in anggota:
        data = _hadir_anggota(a["order_id"], jalan, jurnal_per_sesi)
        hasil[a["order_id"]] = {**data, **_ringkas_tugas(tugas, a["siswa_id"])}
    return hasil

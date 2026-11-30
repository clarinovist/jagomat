"""Penanganan izin guru yang sudah disetujui, untuk "Pengajuan saya" di layar Ketersediaan guru. Baca saja.

Per izin: kalimat per pertemuan yang sudah ditangani admin, misalnya "Kelompok Campuran (Sabtu 10.00) diajar Kak Sari."
atau "Sesi Private Selasa 16.00 dijadwal ulang dengan orang tua." Private TANPA nama anak; Mini memakai nama kelompok.
Nama pengganti dari peta guru aktif (orang dewasa). Hanya pertemuan yang tercatat untuk izin milik guru ini.
"""
from __future__ import annotations

from typing import Dict, Iterable, List

import admin_store
import guru_izin
import guru_jadwal_tetap_selisih as selisih
import jadwal_store as js
import kapasitas_baca as kb

BATAS_ID = 200


def _label(mulai: str, nama_kelompok) -> str:
    waktu = selisih.hari_jam_wib(mulai)
    return f"{nama_kelompok} ({waktu})" if nama_kelompok else f"Sesi Private {waktu}"


def _kalimat(label: str, tangan: dict, nama_guru: Dict[str, str]) -> str:
    if tangan["cara"] == guru_izin.CARA_JADWAL_ULANG:
        return f"{label} dijadwal ulang dengan orang tua."
    return f"{label} diajar {nama_guru.get(tangan['guru_id'], 'guru pengganti')}."


def teks_per_izin(izin_ids: Iterable[int]) -> Dict[int, List[str]]:
    """{izin_id: [kalimat]} untuk izin yang diminta; izin tanpa penanganan tidak muncul."""
    diminta = set(izin_ids)
    if not diminta:
        return {}
    tangan = {pid: v for pid, v in guru_izin.penanganan().items() if v.get("izin_id") in diminta}
    if not tangan:
        return {}
    ids = sorted(tangan)[:BATAS_ID]
    tanda = ",".join("?" * len(ids))
    with js.buka(admin_store.BAWAAN) as kon:
        baris = kon.execute(
            "SELECT s.id AS id, s.mulai AS mulai, k.nama AS nama FROM jadwal_pertemuan s "
            f"LEFT JOIN jadwal_kelompok k ON k.id = s.kelompok_id WHERE s.id IN ({tanda}) ORDER BY s.mulai, s.id",
            ids).fetchall()
    nama_guru = kb.guru_aktif()
    hasil: Dict[int, List[str]] = {}
    for b in baris:
        t = tangan[int(b["id"])]
        hasil.setdefault(t["izin_id"], []).append(_kalimat(_label(b["mulai"], b["nama"]), t, nama_guru))
    return hasil

"""Jam sibuk guru untuk pratinjau "Buat kelompok Mini" (mockup L.miniBaru): sesi aktif kelompok dan Private per guru.

Baca saja. Hanya waktu mulai, lama sesi, dan id guru yang dibaca; tanpa nama anak, order, atau kontak.
Guru sesi = guru efektif (`kapasitas_baca`: pengganti izin dan ganti guru diterapkan).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Dict, Iterable, List

import paket_belajar_katalog as katalog
import jadwal_dasar as jd
import kapasitas_baca as kb
import schema_jadwal

JENDELA_HARI = 400  # tanggal mulai pratinjau maksimal 366 hari ke depan, ditambah 8 pertemuan


def menit_mini() -> int:
    """Lama satu pertemuan Mini (katalog paket), sama dengan yang dipakai POST buat kelompok."""
    return katalog.ambil(schema_jadwal.KODE_PAKET_MINI).menit


def _jendela(kini_baku: str) -> tuple:
    dari = datetime.strptime(kini_baku, jd.FORMAT_BAKU)
    return kini_baku, (dari + timedelta(days=JENDELA_HARI)).strftime(jd.FORMAT_BAKU)


def sesi_guru(kon, guru_ids: Iterable[str], kini_baku: str) -> Dict[str, List[List[str]]]:
    """{guru_id: [[mulai, selesai], ...]} (UTC naif, format baku) untuk sesi aktif guru yang diminta dalam jendela."""
    dipilih = frozenset(guru_ids)
    hasil: Dict[str, List[List[str]]] = {}
    for baris in kb.sesi_dari_kon(kon, *_jendela(kini_baku)):
        if baris["guru"] not in dipilih:
            continue
        mulai = datetime.strptime(baris["mulai"], jd.FORMAT_BAKU)
        selesai = mulai + timedelta(minutes=baris["menit"])
        hasil.setdefault(baris["guru"], []).append([baris["mulai"], selesai.strftime(jd.FORMAT_BAKU)])
    return hasil


def json_sibuk(peta: Dict[str, List[List[str]]]) -> str:
    return json.dumps(peta, separators=(",", ":"), sort_keys=True)

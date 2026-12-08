"""Jam sibuk guru untuk pratinjau "Buat kelompok Mini" (mockup L.miniBaru): sesi aktif kelompok dan Private per guru.

Baca saja. Hanya waktu mulai, lama sesi, dan id guru yang dibaca; tanpa nama anak, order, atau kontak.
Guru sesi kelompok = guru kelompok; guru sesi Private = guru penempatannya (sama dengan `jadwal_store`).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Dict, Iterable, List

import paket_belajar_katalog as katalog
import jadwal_dasar as jd
import schema_jadwal

JENDELA_HARI = 400  # tanggal mulai pratinjau maksimal 366 hari ke depan, ditambah 8 pertemuan
SQL_SESI_GURU = """SELECT COALESCE(k.guru_id, p.guru_id) AS guru, s.mulai AS mulai, s.menit AS menit
     FROM jadwal_pertemuan s
     LEFT JOIN jadwal_kelompok k ON k.id=s.kelompok_id
     LEFT JOIN jadwal_penempatan p ON p.order_id=s.order_id
    WHERE s.dibatalkan=0 AND COALESCE(k.guru_id, p.guru_id) IS NOT NULL
      AND s.mulai>=? AND s.mulai<?
    ORDER BY guru, s.mulai"""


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
    for baris in kon.execute(SQL_SESI_GURU, _jendela(kini_baku)):
        if baris["guru"] not in dipilih:
            continue
        mulai = datetime.strptime(baris["mulai"], jd.FORMAT_BAKU)
        selesai = mulai + timedelta(minutes=baris["menit"])
        hasil.setdefault(baris["guru"], []).append([baris["mulai"], selesai.strftime(jd.FORMAT_BAKU)])
    return hasil


def json_sibuk(peta: Dict[str, List[List[str]]]) -> str:
    return json.dumps(peta, separators=(",", ":"), sort_keys=True)

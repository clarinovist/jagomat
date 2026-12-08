"""Ringkasan Bintang guru untuk halaman admin "Guru" (KP-32): menggabungkan pembaca metrik, bobot Aturan les, dan reducer.

BACA-SAJA dan hanya untuk admin. Guru nonaktif tidak dinilai dan tidak bisa menjadi Guru terbaik. Bobot berasal dari
pengaturan_les (gagal baca = bobot bawaan mockup). Semua kegagalan sumber ditangani di bintang_guru_baca.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Mapping, Sequence, Tuple

import bintang_guru as B
import bintang_guru_baca as R
import pengaturan_les


@dataclass(frozen=True)
class RingkasBintang:
    hasil: Mapping[str, B.Hasil]
    terbaik: Tuple[str, ...]
    nama: Mapping[str, str]
    bulan: str
    belum: Tuple[str, ...]
    gagal: Tuple[str, ...]
    bobot: Mapping[str, int]
    metrik: Mapping[str, B.Metrik] = field(default_factory=dict)


def _bobot(kon) -> Mapping[str, int]:
    try:
        return pengaturan_les.bobot_bintang(pengaturan_les.semua(kon))
    except sqlite3.Error:
        return dict(B.BOBOT_BAWAAN)


def ringkas(kon, guru: Sequence[Tuple[str, str, bool]], kini: str, *, path_admin) -> RingkasBintang:
    """guru = (id akun, nama, nonaktif); kini = waktu baku UTC naif. Hanya guru aktif yang dinilai."""
    aktif = [(i, n) for i, n, nonaktif in guru if not nonaktif]
    bobot = _bobot(kon)
    baca = R.baca([i for i, _ in aktif], kini, path_admin=path_admin)
    hasil = {i: B.hitung(baca.metrik[i], bobot) for i, _ in aktif}
    nama = {i: n for i, n in aktif}
    # Hal yang tidak punya data pada SATU PUN guru aktif = "belum dihitung" (hadir, keluhan, laporan selalu begini).
    belum = tuple(k for k in B.KOMPONEN if all(k in h.belum for h in hasil.values()))
    return RingkasBintang(hasil, tuple(B.peringkat(hasil, nama)), nama, baca.bulan.label, belum, baca.gagal, bobot,
                          baca.metrik)

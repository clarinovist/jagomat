"""Chip daftar Murid Panel Guru v2 (P6e, KP-11): Semua / Private / Mini Class / Anak saya / Perlu ditinjau.

Penyaringan per guru (Kritis): baris yang bisa tampil SELALU berasal dari daftar milik guru sesi (tabel Private dan Mini Class
dari `murid_saya`, anak dari `siswa.pemilik`); sumber "perlu ditinjau" hanya mempersempit, lalu dipotong ke id anak yang
sudah milik guru ini. Turunan data yang ada, tanpa kolom baru. Galat baca satu sumber = sumber itu kosong.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from typing import Iterable, Mapping, Set

_log = logging.getLogger(__name__)
JENIS = (("", "Semua"), ("private", "Private"), ("mini", "Mini Class"), ("anak", "Anak saya"),
         ("tinjau", "Perlu ditinjau"))
_KODE = {kode for kode, _ in JENIS}
_POTONG_IN = 500  # di bawah batas variabel SQLite lama (999)


def jenis_sah(teks: str) -> str:
    """Nilai chip dari query; asing = Semua (sama dengan filter kelas/status yang longgar)."""
    return teks if teks in _KODE else ""


def _siswa_antrean_periksa(guru_id: str, kini: str) -> Set[int]:
    import guru_murid_baca
    import guru_panel_baca as baca
    sesi_ids = [int(a["sesi_id"]) for a in baca.antrean_periksa(guru_id, kini)]
    hasil: Set[int] = set()
    with closing(guru_murid_baca._belajar_ro()) as kon:
        for awal in range(0, len(sesi_ids), _POTONG_IN):
            potong = sesi_ids[awal:awal + _POTONG_IN]
            baris = kon.execute("SELECT DISTINCT siswa_id FROM sesi WHERE id IN (%s)" % ",".join("?" * len(potong)),
                                potong).fetchall()
            hasil |= {int(b[0]) for b in baris}
    return hasil


def _siswa_laporan_belum(guru_id: str, kini: str) -> Set[int]:
    import guru_panel_baca as baca
    return {int(p["siswa_id"]) for p in baca.catatan_belum_diisi(guru_id, kini) if p.get("siswa_id") is not None}


def _siswa_catatan_akhir(guru_id: str, kini: str, order_ke_siswa: Mapping[str, int]) -> Set[int]:
    import guru_panel_baca as baca
    return {order_ke_siswa[m["order_id"]] for m in baca.catatan_akhir(guru_id, kini) if m["order_id"] in order_ke_siswa}


def _siswa_diagnosis_perlu(siswa_ids: Iterable[int]) -> Set[int]:
    import guru_diagnosis_baca as diag
    import guru_murid_baca
    hasil = set()
    with closing(guru_murid_baca._belajar_ro()) as kon:
        for sid in siswa_ids:
            if diag.jumlah_perlu_tinjauan(kon, int(sid)) > 0:
                hasil.add(int(sid))
    return hasil


def perlu_ditinjau(guru_id: str, kini: str, siswa_milik: Iterable[int], order_ke_siswa: Mapping[str, int]) -> Set[int]:
    """Id anak milik guru ini yang punya tugas menunggu periksa, laporan sesi belum dikirim, catatan akhir belum
    ditulis, atau sesi perlu ditinjau. Hasil selalu subset `siswa_milik`."""
    milik = {int(i) for i in siswa_milik}
    sumber = (
        lambda: _siswa_antrean_periksa(guru_id, kini),
        lambda: _siswa_laporan_belum(guru_id, kini),
        lambda: _siswa_catatan_akhir(guru_id, kini, order_ke_siswa),
        lambda: _siswa_diagnosis_perlu(milik),
    )
    hasil: Set[int] = set()
    for baca_sumber in sumber:
        try:
            hasil |= baca_sumber()
        except (sqlite3.Error, OSError, ValueError, KeyError) as galat:
            _log.warning("chip perlu ditinjau: satu sumber tidak terbaca: %s", type(galat).__name__)
    return hasil & milik

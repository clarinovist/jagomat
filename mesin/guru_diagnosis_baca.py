"""Baca-saja data tab "Latihan & Diagnosis" Panel Guru v2 untuk satu anak (P3 tahap 3c). Tanpa tulis.

Sesi memakai `profile_history.halaman_riwayat` (satu sumber status), fokus memakai `learning_cycle.rencana_berikutnya`,
dan kode bulan ini memakai `diagnosis_bulanan`. Pemanggil wajib sudah mengotorisasi anak lewat `guru_akses`.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import date

import database
import diagnosis_bulanan
import learning_cycle
import profile_history

_log = logging.getLogger(__name__)
MAKS_FOKUS = 2
_GALAT = (sqlite3.Error, ValueError, OSError)


def jumlah_perlu_tinjauan(kon, siswa_id: int) -> int:
    """Jumlah sesi berstatus perlu ditinjau; galat baca dicatat dan dihitung 0 agar tab lain tetap tampil."""
    try:
        _baris, total, _filter = profile_history.halaman_riwayat(
            kon, siswa_id, profile_history.FilterProfil(tinjauan="perlu_tinjauan"))
    except _GALAT as galat:
        _log.warning("jumlah sesi perlu ditinjau tidak terbaca: %s", type(galat).__name__)
        return 0
    return int(total)


def _boleh_hapus(baris) -> bool:
    """Syarat sama dengan halaman sesi lama (teacher_session_pages): tidak dibatalkan, bukan sesi terpandu,
    dan belum pernah dikonfirmasi. `fingerprint_terakhir` NULL hanya bila tidak ada konfirmasi (kolom NOT NULL)."""
    terpandu = baris["putaran_id"] is not None and baris["tujuan"] != "bebas"
    return baris["dibatalkan"] is None and not terpandu and baris["fingerprint_terakhir"] is None


def sesi_terbaru(kon, siswa_id: int) -> tuple:
    """Halaman pertama riwayat sesi (terbaru dulu), tiap baris diberi `boleh_hapus`, dan total seluruhnya."""
    baris, total, _filter = profile_history.halaman_riwayat(kon, siswa_id, profile_history.FilterProfil())
    return [{**dict(b), "boleh_hapus": _boleh_hapus(b)} for b in baris], int(total)


def fokus_putaran(kon, siswa_id: int) -> tuple:
    """Hingga MAKS_FOKUS fokus putaran aktif dan bendera terbaca; bukti siklus tak terbaca -> ([], False)."""
    try:
        bukti = database.muat_bukti_siklus(kon, siswa_id)
        rencana = learning_cycle.rencana_berikutnya(bukti, siswa_id)
    except _GALAT as galat:
        _log.warning("fokus putaran tidak terbaca: %s", type(galat).__name__)
        return [], False
    if rencana.putaran is None:
        return [], True
    fokus = [{"kunci": status.kunci, "sesi": status.jumlah_sesi} for status in rencana.putaran.fokus]
    return fokus[:MAKS_FOKUS], True


def tingkat_anak(kon, siswa_id: int) -> str:
    """Tingkat anak (P1..P6) untuk pilihan level form; kosong bila anak tidak ada."""
    baris = kon.execute("SELECT tingkat FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    return baris["tingkat"] if baris else ""


def data_tab(kon, siswa_id: int, kini) -> dict:
    """Seluruh data tab: sesi terbaru, jumlah perlu ditinjau, fokus, dan kode bulan ini (bulan dari jam jadwal)."""
    sesi, total = sesi_terbaru(kon, siswa_id)
    fokus, fokus_terbaca = fokus_putaran(kon, siswa_id)
    kini_wib = date.fromisoformat(str(kini)[:10])
    return {
        "sesi": sesi,
        "total": total,
        "perlu_tinjauan": jumlah_perlu_tinjauan(kon, siswa_id),
        "fokus": fokus,
        "fokus_terbaca": fokus_terbaca,
        "kode_bulan": diagnosis_bulanan.kode_bulan_ini(kon, siswa_id, kini_wib),
        "bulan": kini_wib,
        "tingkat": tingkat_anak(kon, siswa_id),
    }

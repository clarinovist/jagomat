"""Tombol "Masuk kelas" anak (Ruang Anak les 1b): jendela waktu dan tujuan tautan, diputuskan di server.

Jendela: mulai - 10 menit sampai pertemuan selesai (mulai + menit). Di luar jendela tidak ada tautan sama sekali. Tujuan:
Mini = tautan kelompok (`jadwal_kelompok.lokasi`), Private = ruang tetap guru (`ruang_guru`, keputusan Pemilik O2).
Tautan selalu divalidasi ulang `jadwal_tautan` dan TIDAK pernah dirender ke HTML anak: anak hanya melihat tautan ke
rute server `/murid/kelas/masuk`, yang menjawab 303 ke tautan itu bila semua syarat terpenuhi.

Pertemuan dipilih sama dengan kartu "Les berikutnya" (`jadwal_anak_baca.sesi_berikutnya_murid`): order AKTIF terbaru
milik (akun, anak) dari sesi murid. Hanya SELECT pada DB jadwal.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import jadwal_anak_baca as baca
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_tautan as jt
import ruang_guru

MENIT_BUKA_SEBELUM = 10
STATUS_BELUM = "belum"
STATUS_BUKA = "buka"


@dataclass(frozen=True)
class KeadaanMasuk:
    status: str                 # STATUS_BELUM atau STATUS_BUKA (pertemuan yang sudah selesai tidak pernah terpilih)
    buka_pada: str              # waktu baku UTC tombol mulai bisa ditekan
    mulai: str
    menit_lagi: Optional[int]   # menit sampai mulai bila jendela sudah buka dan kelas belum mulai


def _waktu(baku: str) -> datetime:
    return datetime.strptime(baku, jd.FORMAT_BAKU)


def menit_buka() -> int:
    """Menit sebelum mulai tombol aktif, dari Pengaturan les admin (bawaan MENIT_BUKA_SEBELUM)."""
    import pengaturan_les
    return int(pengaturan_les.nilai("menit_buka_kelas"))


def keadaan(mulai: str, menit: int, kini: str, buka_sebelum: int = MENIT_BUKA_SEBELUM) -> KeadaanMasuk:
    """Keadaan tombol untuk satu pertemuan yang belum selesai. Murni (tanpa DB/jam); `buka_sebelum` dari pemanggil."""
    t_mulai, t_kini = _waktu(mulai), _waktu(kini)
    buka = t_mulai - timedelta(minutes=int(buka_sebelum))
    selesai = t_mulai + timedelta(minutes=int(menit))
    buka_baku = buka.strftime(jd.FORMAT_BAKU)
    if t_kini < buka or t_kini >= selesai:
        return KeadaanMasuk(STATUS_BELUM, buka_baku, mulai, None)
    sisa = None
    if t_kini < t_mulai:
        sisa = max(1, -(-int((t_mulai - t_kini).total_seconds()) // 60))
    return KeadaanMasuk(STATUS_BUKA, buka_baku, mulai, sisa)


def _lokasi_kelompok(kon, kelompok_id: str) -> Optional[str]:
    baris = kon.execute("SELECT lokasi FROM jadwal_kelompok WHERE id=?", (kelompok_id,)).fetchone()
    return None if baris is None else baris["lokasi"]


def _ruang_private(guru_id: Optional[str]) -> Optional[str]:
    """Ruang tetap guru; berkas private rusak/tak terbaca = None (tanpa tautan, bukan galat halaman)."""
    if not guru_id:
        return None
    try:
        return ruang_guru.tautan_guru(guru_id)
    except (dsr.GalatJadwalPrivate, ValueError):
        return None


def _guru_private(kon, penempatan: dict, ke: int) -> Optional[str]:
    """Guru Private sesi ini: guru pengganti bila admin menetapkannya (izin guru, Fase 2), selain itu guru penempatan."""
    import guru_pengganti
    baris = kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=? AND ke=?",
                        (penempatan.get("order_id"), ke)).fetchone()
    if baris is None:
        return penempatan["guru_id"]
    return guru_pengganti.peta().get(int(baris[0]), penempatan["guru_id"])


def _tautan_tujuan(kon, penempatan: dict, ke: int) -> Optional[str]:
    if penempatan["kelompok_id"] is not None:
        lokasi = _lokasi_kelompok(kon, penempatan["kelompok_id"])
    else:
        lokasi = _ruang_private(_guru_private(kon, penempatan, ke))
    return lokasi if lokasi is not None and jt.tautan_meeting_sah(lokasi) else None


def tujuan(kon_jadwal, akun_id: str, siswa_id: int, kini: str) -> Optional[str]:
    """Tautan meeting bila anak ini punya pertemuan yang jendelanya sedang buka dan tautannya sah; selain itu None."""
    sesi = baca.sesi_berikutnya_murid(kon_jadwal, akun_id, siswa_id, kini)
    if sesi is None or keadaan(sesi["mulai"], sesi["menit"], kini, menit_buka()).status != STATUS_BUKA:
        return None
    penempatan = baca.penempatan_terbaru(kon_jadwal, akun_id, siswa_id, kini)
    return None if penempatan is None else _tautan_tujuan(kon_jadwal, penempatan, sesi["ke"])

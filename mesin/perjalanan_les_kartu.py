"""Kartu "Perjalanan les" di beranda anak: satu titik per pertemuan paket aktif (hadir / tidak hadir / izin / belum).

Hanya status kehadiran ANAK SENDIRI (`guru_pertemuan_ortu.perjalanan_untuk_anak`), ringkasan "Hadir x dari y · Tugas
selesai a dari b", dan ajakan bila pertemuan terakhir yang terlewat punya jurnal materi. Gerbang: tugas guru
(`GURU_TUGAS_AKTIF`) DAN sakelar paket belajar. Galat baca = tanpa kartu (beranda tidak pernah rusak).
"""
from __future__ import annotations

import html
import logging
import sqlite3
from typing import Dict, List, Optional

import admin_store
import admin_store_core
import guru_pertemuan_aturan as pertemuan
import guru_pertemuan_dasar as catatan
import guru_pertemuan_ortu as ortu
import guru_tugas_aturan as aturan
import jadwal_store
import les_anak_style
import les_anak_teks as teks
import paket_belajar_gate
import pesanan_alur

_log = logging.getLogger(__name__)
GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, catatan.GalatCatatan, ValueError, OSError)
ID_JUDUL = "judul-perjalanan-les"
JUDUL = "Perjalanan lesmu"
HADIR = "hadir"
TIDAK_HADIR = "tidak_hadir"
IZIN = "izin"
_KELAS_TITIK = {HADIR: ("hadir", "✓", "hadir"), TIDAK_HADIR: ("tidak", "✗", "tidak hadir"),
                IZIN: ("izin", "i", "izin")}


def _titik_html(titik: dict) -> str:
    ke = titik["ke"]
    if not titik["sudah_mulai"]:
        return (f'<li class="la-titik"><b aria-hidden="true">{ke}</b>'
                f'<span class="la-sr">Pertemuan {ke}: belum</span></li>')
    kelas, simbol, label = _KELAS_TITIK.get(titik["hadir"], ("", "•", "belum dicatat"))
    return (f'<li class="la-titik {kelas}"><b aria-hidden="true">{simbol}</b>'
            f'<span aria-hidden="true">{ke}</span><span class="la-sr">Pertemuan {ke}: {label}</span></li>')


def _ringkas(perjalanan: List[dict], tugas_per_ke: Dict[int, dict]) -> str:
    berlalu = [t for t in perjalanan if t["sudah_mulai"]]
    hadir = sum(1 for t in berlalu if t["hadir"] == HADIR)
    tugas = list(tugas_per_ke.values())
    selesai = sum(1 for t in tugas if t["selesai"])
    bagian = [f"<span>Hadir {hadir} dari {len(berlalu)}</span>"]
    if tugas:
        bagian.append(f"<span>Tugas selesai {selesai} dari {len(tugas)}</span>")
    return f'<p class="la-ringkas">{"".join(bagian)}</p>'


def _ajakan(perjalanan: List[dict]) -> str:
    """Pertemuan terakhir yang terlewat (tidak hadir): sebut tanggal dan materinya bila ada jurnal."""
    terlewat = [t for t in perjalanan if t["sudah_mulai"] and t["hadir"] == TIDAK_HADIR]
    if not terlewat:
        return ""
    akhir = terlewat[-1]
    kalimat = (f"Kamu tidak ikut pertemuan {akhir['ke']} ({html.escape(teks.hari_tanggal_wib(akhir['mulai']))}).")
    if akhir["topik"]:
        kalimat += f" Materinya: <b>{html.escape(akhir['topik'])}</b>. Tanyakan ke gurumu di les berikutnya, ya."
    return f'<p class="la-ajak">{kalimat}</p>'


def kartu_html(perjalanan: List[dict], tugas_per_ke: Dict[int, dict], *, gaya: bool = True) -> str:
    """`gaya` False bila kartu lain di beranda sudah menyisipkan `GAYA_KARTU` yang sama."""
    if not perjalanan:
        return ""
    titik = "".join(_titik_html(t) for t in perjalanan[:pertemuan.PERTEMUAN_KE_MAKS])
    sisip = f'<style>{les_anak_style.GAYA_KARTU}</style>' if gaya else ""
    return (sisip +
            f'<section class="murid-latihan-lain-st" aria-labelledby="{ID_JUDUL}" style="margin-block-end: 1rem">'
            f'<div class="murid-kepala-bagian-st"><h2 id="{ID_JUDUL}">{JUDUL}</h2></div>'
            f'<div class="st-kartu la-kartu"><ol class="la-titik-baris">{titik}</ol>'
            f'{_ringkas(perjalanan, tugas_per_ke)}{_ajakan(perjalanan)}</div></section>')


def _perjalanan(akun_id: str, siswa_id: int, kini: str) -> List[dict]:
    with jadwal_store.buka(admin_store.BAWAAN) as kon:
        return ortu.perjalanan_untuk_anak(kon, akun_id, siswa_id, kini)


def kartu_beranda_untuk(akun_id: Optional[str], siswa_id: int, tugas_per_ke: Dict[int, dict], *,
                        sekarang: Optional[str] = None, gaya: bool = True) -> str:
    """Kartu perjalanan; "" bila gerbang mati, akun warisan tanpa id, tanpa penempatan aktif, atau galat baca."""
    if akun_id is None or not aturan.guru_tugas_aktif() or not paket_belajar_gate.aktif():
        return ""
    kini = pesanan_alur.waktu_sekarang() if sekarang is None else sekarang
    try:
        return kartu_html(_perjalanan(akun_id, siswa_id, kini), tugas_per_ke, gaya=gaya)
    except GALAT_BACA as galat:
        _log.warning("kartu perjalanan les dilewati: %s", type(galat).__name__)
        return ""

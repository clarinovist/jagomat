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
import lencana_anak
import lencana_les
import les_anak_style
import les_anak_teks as teks
import paket_belajar_gate
import pesanan_alur
import tugas_anak_baca as tab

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


def _kalimat_terlewat(titik: dict) -> str:
    tanggal = html.escape(teks.hari_tanggal_wib(titik["mulai"]))
    kalimat = (f"Kamu izin di pertemuan {titik['ke']} ({tanggal})." if titik["hadir"] == IZIN
               else f"Kamu tidak ikut pertemuan {titik['ke']} ({tanggal}).")
    if titik["topik"]:
        kalimat += f" Yang dibahas: <b>{html.escape(titik['topik'])}</b>. Tanyakan ke gurumu di les berikutnya, ya."
    return f'<p class="la-ajak">{kalimat}</p>'


def _ajakan(perjalanan: List[dict]) -> str:
    """Tiap pertemuan yang terlewat (tidak hadir atau izin, B1 30 Nov 2026): tanggal dan materi jurnal bila ada."""
    return "".join(_kalimat_terlewat(t) for t in perjalanan if t["sudah_mulai"] and t["hadir"] in (TIDAK_HADIR, IZIN))


RUTE_PAKET_SELESAI = "/murid/paket-selesai"
LENCANA_SIMBOL = "🏅"


def lencana_html(koleksi: Dict[str, int], nilai: Optional[dict], beruntun: int) -> str:
    """Lencana permanen + progres "Tinggal N lagi" + beruntun tepat waktu + tautan Paket selesai. "" bila tak ada isi."""
    chip = "".join(
        f'<li class="la-lencana-chip"><span aria-hidden="true">{LENCANA_SIMBOL}</span> '
        f'{html.escape(lencana_les.nama(kode))}{" ×" + str(koleksi[kode]) if koleksi[kode] > 1 else ""}</li>'
        for kode in lencana_anak.KODE_SAH if koleksi.get(kode))
    baris = [f'<ul class="la-lencana-baris" aria-label="Lencanamu">{chip}</ul>'] if chip else []
    if nilai is not None and nilai["rajin_mungkin"] and nilai["sisa_rajin"]:
        baris.append(f'<p class="la-redup">Tinggal {int(nilai["sisa_rajin"])} pertemuan lagi untuk lencana '
                     f'<b>{html.escape(lencana_les.nama(lencana_anak.RAJIN))}</b>.</p>')
    if beruntun >= 2:
        baris.append(f'<p class="la-redup">Tepat waktu {int(beruntun)} kali berturut-turut. Pertahankan!</p>')
    if nilai is not None and nilai["selesai"]:
        baris.append(f'<p><a class="la-tombol" href="{RUTE_PAKET_SELESAI}">Paket selesai! Lihat hasilmu</a></p>')
    return f'<div class="la-lencana">{"".join(baris)}</div>' if baris else ""


def kartu_html(perjalanan: List[dict], tugas_per_ke: Dict[int, dict], *, gaya: bool = True,
               tambahan: str = "") -> str:
    """`gaya` False bila kartu lain di beranda sudah menyisipkan `GAYA_KARTU` yang sama."""
    if not perjalanan:
        return ""
    titik = "".join(_titik_html(t) for t in perjalanan[:pertemuan.PERTEMUAN_KE_MAKS])
    sisip = f'<style>{les_anak_style.GAYA_KARTU}</style>' if gaya else ""
    return (sisip +
            f'<section class="murid-latihan-lain-st" aria-labelledby="{ID_JUDUL}" style="margin-block-end: 1rem">'
            f'<div class="murid-kepala-bagian-st"><h2 id="{ID_JUDUL}">{JUDUL}</h2></div>'
            f'<div class="st-kartu la-kartu"><ol class="la-titik-baris">{titik}</ol>'
            f'{_ringkas(perjalanan, tugas_per_ke)}{_ajakan(perjalanan)}{tambahan}</div></section>')


def paket_anak(akun_id: str, siswa_id: int, kini: str) -> Optional[dict]:
    """Paket aktif terbaru anak (titik + id internal) dari DB jadwal, atau None."""
    with jadwal_store.buka(admin_store.BAWAAN) as kon:
        return ortu.paket_untuk_anak(kon, akun_id, siswa_id, kini)


def nilai_dan_beri(kon_belajar, siswa_id: int, paket: dict, daftar: List[dict], kini: str) -> dict:
    """Nilai paket + catat lencana yang pantas (hanya bila paket selesai dan ada lencana). Galat tulis = dilewati."""
    nilai = lencana_les.nilai_paket(paket["titik"], lencana_les.tugas_paket(daftar, paket["id_awal"]), kini)
    if nilai["lencana"]:
        try:
            lencana_les.beri_lencana(kon_belajar, siswa_id, paket["order_id"], nilai)
        except sqlite3.Error as galat:
            _log.warning("lencana belum tercatat: %s", type(galat).__name__)
    return nilai


def _kartu_dari_db(kon_belajar, akun_id: str, siswa_id: int, daftar: List[dict], kini: str, gaya: bool) -> str:
    paket = paket_anak(akun_id, siswa_id, kini)
    if paket is None or not paket["titik"]:
        return ""
    nilai = nilai_dan_beri(kon_belajar, siswa_id, paket, daftar, kini)
    tambahan = lencana_html(lencana_les.koleksi(kon_belajar, siswa_id), nilai, lencana_les.beruntun_tepat(daftar))
    per_ke = tab.ringkas_per_pertemuan(daftar, paket["id_awal"])
    return kartu_html(paket["titik"], per_ke, gaya=gaya, tambahan=tambahan)


def kartu_beranda_untuk(akun_id: Optional[str], siswa_id: int, daftar: List[dict], kon_belajar, *,
                        sekarang: Optional[str] = None, gaya: bool = True) -> str:
    """Kartu perjalanan + lencana; "" bila gerbang mati, akun warisan tanpa id, tanpa penempatan aktif, atau galat.

    `daftar` = `tugas_anak_baca.tugas_anak` anak ini; `kon_belajar` = koneksi DB belajar rute `/murid` (lencana
    dicatat di transaksinya). Gerbang mati = tidak membaca dan tidak menulis apa pun.
    """
    if akun_id is None or not aturan.guru_tugas_aktif() or not paket_belajar_gate.aktif():
        return ""
    kini = pesanan_alur.waktu_sekarang() if sekarang is None else sekarang
    try:
        return _kartu_dari_db(kon_belajar, akun_id, siswa_id, daftar, kini, gaya)
    except GALAT_BACA as galat:
        _log.warning("kartu perjalanan les dilewati: %s", type(galat).__name__)
        return ""

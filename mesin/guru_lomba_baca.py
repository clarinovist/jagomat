"""Baca Lomba untuk Panel Guru v2 (7d): menu, anak yang bisa diatur Guru, penugasan aktif, kelas, dan ringkasan.

Anak yang bisa diatur = pemilik keluarga (`siswa.pemilik`) ATAU murid penugasan (`guru_murid_baca.murid_saya`). Setiap
id disaring lagi lewat `guru_akses.boleh_siswa` (satu sumber kepemilikan). Anak "ditugaskan" = penugasan aktif ke event
yang berstatus aktif (`contest_event.aktif`). Kelas dibaca dari `profil_belajar.kelas_sekolah` (kelas sekolah 1-6);
`siswa.tingkat` berisi level P3-P6 dan tidak dipakai. Kelas belum diisi = tidak dibatasi (KP-17).

Ringkasan memakai helper kartu orang tua (`orang_tua_kartu_lomba`): "x/y latihan minggu ini" dan "N anak belum latihan 3
hari" (tanpa sesi sah yang dimulai dalam `HARI_BELUM_LATIHAN` hari WIB terakhir, termasuk hari ini).
`contest_anak.sesi_sah` menutup sesi yang batasnya lewat (UPDATE), jadi pemanggil memakai koneksi tulis seperti halaman
Lomba per anak.
"""
from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import admin_store
import admin_store_core
import contest_anak
import contest_assignment_store as AS
import contest_event as CE
import contest_gate
import contest_paket as PK
import contest_results as R
import database
import guru_akses
import guru_murid_baca
import guru_lomba_tugas as tugas
import jadwal_store as js
import kelas_dasar
import lomba_hasil_resmi as hasil_resmi
import orang_tua_kartu_lomba as kartu
import pesanan_alur

_log = logging.getLogger(__name__)
HARI_BELUM_LATIHAN = 3
_GALAT_JADWAL = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)
_TANPA_TABEL = "no such table"


@dataclass(frozen=True)
class AnakKandidat:
    siswa_id: int
    nama: str
    kelas: Optional[int]


@dataclass(frozen=True)
class AnakLomba(AnakKandidat):
    sesi_minggu_ini: int
    target_minggu_ini: Optional[int]     # None bila target harian anak 0
    belum_latihan: bool
    hasil: Optional[hasil_resmi.HasilResmi] = None   # hasil resmi event ini; None bila belum dicatat


@dataclass(frozen=True)
class HalamanLomba:
    paket: PK.PaketLomba
    event_id: str
    rentang_kelas: Optional[Tuple[int, int]]
    hari_lagi: Optional[int]             # None bila event tanpa tanggal
    ditugaskan: Tuple[AnakLomba, ...]
    kandidat: Tuple[AnakKandidat, ...]   # sudah disaring kelas peserta
    sesi_minggu_ini: int
    target_minggu_ini: Optional[int]     # jumlah target semua anak; None bila tak ada anak yang punya target
    belum_latihan: int


def _tanda(ids: Sequence[int]) -> str:
    return ",".join("?" * len(ids))


def belum_latihan(sesi: Sequence[R.RingkasSesi], epoch: int) -> bool:
    """True bila tak ada sesi sah yang dimulai sejak awal hari WIB ke-`HARI_BELUM_LATIHAN` terakhir (termasuk hari ini)."""
    awal = PK.awal_hari_wib(epoch) - (HARI_BELUM_LATIHAN - 1) * PK.DETIK_PER_HARI
    return not any(s.mulai_epoch >= awal for s in sesi)


def _kandidat_ids(kon, principal, baku: str) -> List[int]:
    """Id pemilik keluarga dan murid penugasan; belum disaring `guru_akses`."""
    pemilik = kon.execute("SELECT id FROM siswa WHERE pemilik = ?", (principal.pengguna,)).fetchall()
    ids = {int(baris["id"]) for baris in pemilik}
    ids.update(_murid_penugasan(principal.id_akun, baku))
    return sorted(ids)


def _murid_penugasan(guru_id: str, baku: str) -> set:
    try:
        with js.buka(admin_store.BAWAAN) as kon_jadwal:
            murid = guru_murid_baca.murid_saya(kon_jadwal, guru_id, baku)
    except _GALAT_JADWAL as galat:
        _log.warning("lomba guru: jadwal tidak terbaca: %s", type(galat).__name__)
        return set()
    return {int(m["siswa_id"]) for m in murid if m.get("siswa_id") is not None}


def anak_guru(kon, principal, baku: str) -> List[int]:
    """Id anak yang lolos `guru_akses.boleh_siswa` untuk guru ini (satu-satunya sumber kepemilikan)."""
    return [sid for sid in _kandidat_ids(kon, principal, baku) if guru_akses.boleh_siswa(kon, principal, sid)]


def ditugaskan_aktif(kon, siswa_id: int) -> Optional[AS.Penugasan]:
    """Penugasan anak bila aktif DAN event-nya berstatus aktif; None bila tidak."""
    penugasan = AS.ambil(kon, siswa_id)
    if penugasan is None or not penugasan.aktif or not CE.aktif(kon, penugasan.paket_id):
        return None
    return penugasan


def _id_penugasan_aktif(kon, ids: Sequence[int]) -> List[int]:
    """Prasaring murah: id yang punya baris penugasan aktif (belum dicek status event atau guard)."""
    if not ids:
        return []
    try:
        baris = kon.execute(
            f"SELECT siswa_id FROM lomba_penugasan WHERE aktif = 1 AND siswa_id IN ({_tanda(ids)})", list(ids)).fetchall()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        return []
    return [int(b["siswa_id"]) for b in baris]


def ada_anak_ditugaskan(kon, principal, baku: str) -> bool:
    """KP-26: guru punya >=1 anak yang lolos guard DAN penugasannya aktif ke event aktif."""
    kandidat = _kandidat_ids(kon, principal, baku)
    return any(ditugaskan_aktif(kon, sid) is not None and guru_akses.boleh_siswa(kon, principal, sid)
               for sid in _id_penugasan_aktif(kon, kandidat))


def tampil_menu(principal) -> bool:
    """Menu "Lomba" tampil: sakelar OSN_LOMBA hidup dan `ada_anak_ditugaskan`. Galat baca = tidak tampil (fail-closed)."""
    if principal is None or getattr(principal, "peran", None) != "guru" or not contest_gate.aktif():
        return False
    baku = kelas_dasar.ke_baku(pesanan_alur.waktu_sekarang())
    try:
        with database.buka() as kon:
            return ada_anak_ditugaskan(kon, principal, baku)
    except sqlite3.Error as galat:
        _log.warning("menu lomba guru tidak terbaca: %s", type(galat).__name__)
        return False


def rentang_kelas(kon, event_id: str) -> Optional[Tuple[int, int]]:
    """Kelas peserta event (`lomba_event.kelas_min..kelas_maks`); None bila tabel/baris tak ada (tanpa batas)."""
    try:
        baris = kon.execute("SELECT kelas_min, kelas_maks FROM lomba_event WHERE id = ?", (event_id,)).fetchone()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        return None
    return None if baris is None else (int(baris["kelas_min"]), int(baris["kelas_maks"]))


def kelas_anak(kon, ids: Sequence[int]) -> Dict[int, int]:
    """`kelas_sekolah` per anak dari profil_belajar; baris/tabel tak ada = tidak ada di dict (kelas belum diisi)."""
    if not ids:
        return {}
    try:
        baris = kon.execute(
            f"SELECT siswa_id, kelas_sekolah FROM profil_belajar WHERE siswa_id IN ({_tanda(ids)})", list(ids)).fetchall()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        return {}
    return {int(b["siswa_id"]): int(b["kelas_sekolah"]) for b in baris if b["kelas_sekolah"] is not None}


def _nama(kon, ids: Sequence[int]) -> Dict[int, str]:
    if not ids:
        return {}
    baris = kon.execute(f"SELECT id, nama FROM siswa WHERE id IN ({_tanda(ids)})", list(ids)).fetchall()
    return {int(b["id"]): b["nama"] for b in baris}


def _anak_ditugaskan(kon, siswa_id: int, nama: str, kelas: Optional[int], epoch: int,
                     hasil: Optional[hasil_resmi.HasilResmi] = None) -> AnakLomba:
    sesi = contest_anak.sesi_sah(kon, siswa_id, epoch)
    paket = contest_anak.paket_untuk_anak(kon, siswa_id)
    return AnakLomba(
        siswa_id=siswa_id, nama=nama, kelas=kelas,
        sesi_minggu_ini=kartu.sesi_sah_minggu_ini(sesi, epoch),
        target_minggu_ini=None if paket is None else kartu.target_minggu_ini(paket.target_harian, epoch),
        belum_latihan=belum_latihan(sesi, epoch), hasil=hasil)


def _jumlah_target(anak: Sequence[AnakLomba]) -> Optional[int]:
    target = [a.target_minggu_ini for a in anak if a.target_minggu_ini is not None]
    return sum(target) if target else None


def muat_halaman(kon, principal, epoch: int, baku: str) -> Optional[HalamanLomba]:
    """Data halaman Lomba guru; None bila event bawaan tidak aktif atau tak ada anak ditugaskan (dijawab 404)."""
    event_id = CE.id_bawaan(kon)
    paket = CE.muat(kon, event_id)
    if paket is None or not CE.aktif(kon, event_id):
        return None
    ids = anak_guru(kon, principal, baku)
    nama, kelas = _nama(kon, ids), kelas_anak(kon, ids)
    rentang = rentang_kelas(kon, event_id)
    hasil = hasil_resmi.untuk_event(kon, event_id)
    ditugaskan, kandidat = [], []
    for sid in ids:
        if ditugaskan_aktif(kon, sid) is not None:
            ditugaskan.append(_anak_ditugaskan(kon, sid, nama.get(sid, ""), kelas.get(sid), epoch, hasil.get(sid)))
        else:
            kandidat.append(AnakKandidat(sid, nama.get(sid, ""), kelas.get(sid)))
    if not ditugaskan:
        return None
    anak = tuple(ditugaskan)
    return HalamanLomba(
        paket=paket, event_id=event_id, rentang_kelas=rentang, hari_lagi=PK.hari_menuju_lomba(paket, epoch),
        ditugaskan=anak,
        kandidat=tuple(k for k in kandidat if not tugas.di_luar_rentang(k.kelas, rentang)),
        sesi_minggu_ini=sum(a.sesi_minggu_ini for a in anak),
        target_minggu_ini=_jumlah_target(anak),
        belum_latihan=sum(1 for a in anak if a.belum_latihan))

"""Baca Lomba untuk Panel Guru v2 (7d, 7f): menu, pilihan event, anak yang bisa diatur Guru, penugasan, dan ringkasan.

Anak yang bisa diatur = pemilik keluarga (`siswa.pemilik`) ATAU murid penugasan (`guru_murid_baca.murid_saya`). Setiap
id disaring lagi lewat `guru_akses.boleh_siswa` (satu sumber kepemilikan). Kelas dibaca dari `profil_belajar.kelas_sekolah`
(kelas sekolah 1-6); `siswa.tingkat` berisi level P3-P6 dan tidak dipakai. Kelas belum diisi = tidak dibatasi (KP-17).

Pilihan event (T4b-B): event berstatus aktif ATAU arsip yang punya penugasan aktif milik anak guru ini; draf tidak pernah.
Anak "ditugaskan" ke sebuah event = penugasan aktif dengan `paket_id` event itu. Tugaskan dan Atur hanya untuk event
aktif (diurus `guru_lomba_http`); event arsip tetap bisa dibaca dan dicatat hasilnya.

Ringkasan memakai helper kartu orang tua (`orang_tua_kartu_lomba`): "x/y latihan minggu ini" dan "N anak belum latihan 3
hari" (tanpa sesi sah yang dimulai dalam `HARI_BELUM_LATIHAN` hari WIB terakhir, termasuk hari ini).
`contest_anak.sesi_sah` menutup sesi yang batasnya lewat (UPDATE), jadi pemanggil memakai koneksi tulis seperti halaman
Lomba per anak.
"""
from __future__ import annotations

import datetime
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
STATUS_PILIHAN = (CE.STATUS_AKTIF, CE.STATUS_ARSIP)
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
    terbaik: Optional[int] = None                    # nilai terbaik Latihan sah (dari 10); None bila belum ada
    simulasi_minggu_ini: int = 0                     # Simulasi sah minggu ini (bukan asal kumpul)


@dataclass(frozen=True)
class PilihanEvent:
    paket: PK.PaketLomba
    status: str                          # CE.STATUS_AKTIF atau CE.STATUS_ARSIP

    @property
    def aktif(self) -> bool:
        return self.status == CE.STATUS_AKTIF


@dataclass(frozen=True)
class HalamanLomba:
    paket: PK.PaketLomba
    event_id: str
    pilihan: Tuple[PilihanEvent, ...]    # event yang bisa dipilih guru ini (aktif dulu, lalu arsip)
    aktif: bool                          # event yang dibuka berstatus aktif (Tugaskan dan Atur tampil)
    bisa_catat: bool                     # tanggal lomba sudah tiba (atau tanpa tanggal); form Catat hasil tampil
    rentang_kelas: Optional[Tuple[int, int]]
    hari_lagi: Optional[int]             # None bila event tanpa tanggal
    ditugaskan: Tuple[AnakLomba, ...]
    kandidat: Tuple[AnakKandidat, ...]   # sudah disaring kelas peserta; kosong untuk event arsip
    sesi_minggu_ini: int
    target_minggu_ini: Optional[int]     # jumlah target semua anak; None bila tak ada anak yang punya target
    belum_latihan: int
    simulasi_minggu_ini: int = 0         # Simulasi sah minggu ini, dijumlah semua anak yang ditugaskan


def _tanda(ids: Sequence[int]) -> str:
    return ",".join("?" * len(ids))


def belum_latihan(sesi: Sequence[R.RingkasSesi], epoch: int) -> bool:
    """True bila tak ada sesi sah yang dimulai sejak awal hari WIB ke-`HARI_BELUM_LATIHAN` terakhir (termasuk hari ini)."""
    awal = PK.awal_hari_wib(epoch) - (HARI_BELUM_LATIHAN - 1) * PK.DETIK_PER_HARI
    return not any(s.mulai_epoch >= awal for s in sesi)


def hasil_boleh_dicatat(paket: PK.PaketLomba, epoch: int) -> bool:
    """Catat hasil dibuka mulai hari lomba (kalender WIB); event tanpa tanggal tidak bisa ditahan."""
    hari = PK.hari_menuju_lomba(paket, epoch)
    return hari is None or hari <= 0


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


def ditugaskan_ke(kon, siswa_id: int, event_id: str) -> Optional[AS.Penugasan]:
    """Penugasan AKTIF anak ke event ini (baris per event, bukan penugasan terpilih); status event diurus pemanggil."""
    penugasan = AS.ambil_event(kon, siswa_id, event_id)
    if penugasan is None or not penugasan.aktif:
        return None
    return penugasan


def penugasan_guru_aktif(kon, ids: Sequence[int]) -> Tuple[Tuple[str, int], ...]:
    """Pasangan (event_id, siswa_id) penugasan aktif anak-anak ini; status event diurus `_pilihan_event`."""
    if not ids:
        return ()
    try:
        baris = kon.execute(
            f"SELECT paket_id, siswa_id FROM lomba_penugasan WHERE aktif = 1 AND siswa_id IN ({_tanda(ids)}) "
            "ORDER BY siswa_id", list(ids)).fetchall()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        return ()
    return tuple((str(b["paket_id"]), int(b["siswa_id"])) for b in baris)


def _urut_aktif(pilihan: PilihanEvent) -> tuple:
    """Event aktif: bertanggal paling awal dulu, tanpa tanggal di belakang (sama dengan `CE.id_bawaan`)."""
    tanggal = pilihan.paket.tanggal_lomba
    return (tanggal is None, tanggal or datetime.date.min, pilihan.paket.id)


def _urut_arsip(pilihan: PilihanEvent) -> tuple:
    """Event arsip (dipakai terbalik): tanggal terbaru dulu, yang tanpa tanggal di belakang."""
    tanggal = pilihan.paket.tanggal_lomba
    return (tanggal is not None, tanggal or datetime.date.min, pilihan.paket.id)


def _pilihan_dari_id(kon, event_id: str) -> Optional[PilihanEvent]:
    hasil = CE.baca(kon, event_id)
    if hasil is None or hasil.status not in STATUS_PILIHAN:
        return None
    return PilihanEvent(hasil.paket, hasil.status)


_SQL_AKTIF_IDS = "SELECT id FROM lomba_event WHERE status = 'aktif' ORDER BY tanggal IS NULL, tanggal, id"


def _event_aktif(kon) -> List[PilihanEvent]:
    """Semua event berstatus aktif (P2): guru bisa menugaskan ke event aktif walau belum ada anaknya di sana."""
    try:
        ids = [str(baris["id"]) for baris in kon.execute(_SQL_AKTIF_IDS).fetchall()]
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        ids = [PK.PAKET_AKTIF.id]
    calon = (_pilihan_dari_id(kon, eid) for eid in ids)
    return [p for p in calon if p is not None and p.aktif]


def _pilihan_event(kon, pasangan: Sequence[Tuple[str, int]]) -> Tuple[PilihanEvent, ...]:
    """Semua event aktif, lalu arsip yang punya penugasan anak guru ini; draf dan event tak terbaca tidak pernah masuk."""
    aktif = sorted(_event_aktif(kon), key=_urut_aktif)
    dari_anak = (_pilihan_dari_id(kon, eid) for eid in dict.fromkeys(e for e, _ in pasangan))
    arsip = sorted((p for p in dari_anak if p is not None and not p.aktif), key=_urut_arsip, reverse=True)
    return tuple(aktif + arsip)


def _menu_untuk_event(kon, pilihan: PilihanEvent, pasangan: Sequence[Tuple[str, int]]) -> bool:
    """Gerbang per event: aktif bila ada anak guru ditugaskan ke sana; arsip bila ada anak yang belum punya hasil resmi."""
    if pilihan.aktif:
        return any(eid == pilihan.paket.id for eid, _ in pasangan)
    sudah = hasil_resmi.untuk_event(kon, pilihan.paket.id)
    return any(sid not in sudah for eid, sid in pasangan if eid == pilihan.paket.id)


def _pilihan_bergerbang(kon, pasangan: Sequence[Tuple[str, int]]) -> Tuple[PilihanEvent, ...]:
    """Pilihan event hanya bila gerbang Lomba guru lolos (ada event yang lolos `_menu_untuk_event`); selain itu kosong."""
    pilihan = _pilihan_event(kon, pasangan)
    return pilihan if any(_menu_untuk_event(kon, p, pasangan) for p in pilihan) else ()


def pilihan_guru(kon, principal, baku: str) -> Tuple[PilihanEvent, ...]:
    """Daftar event yang bisa dipilih guru ini (aktif dulu, lalu arsip); kosong bila gerbang Lomba tidak lolos."""
    return _pilihan_bergerbang(kon, penugasan_guru_aktif(kon, anak_guru(kon, principal, baku)))


def pilih_event(pilihan: Sequence[PilihanEvent], diminta: str, bawaan: str) -> Optional[PilihanEvent]:
    """Event yang dibuka: `diminta` harus ada di pilihan (selain itu None = 404). Kosong = `bawaan` bila ada, lalu yang pertama."""
    if diminta:
        return next((p for p in pilihan if p.paket.id == diminta), None)
    cocok = next((p for p in pilihan if p.paket.id == bawaan), None)
    return cocok or (pilihan[0] if pilihan else None)


def _event_bawaan(kon, pilihan: Sequence[PilihanEvent], pasangan: Sequence[Tuple[str, int]]) -> str:
    """Event yang dibuka bila tanpa pilihan: bawaan (`CE.id_bawaan`) bila ada anak guru di sana, selain itu event pertama
    yang punya anak guru (aktif dulu, lalu arsip). Event aktif tanpa anak guru tidak dipilih otomatis."""
    ada_anak = set(eid for eid, _ in pasangan)
    bawaan = CE.id_bawaan(kon)
    if bawaan in ada_anak or not ada_anak:
        return bawaan
    return next((p.paket.id for p in pilihan if p.paket.id in ada_anak), bawaan)


def event_dipilih(kon, principal, baku: str, diminta: str) -> Optional[PilihanEvent]:
    """Event untuk POST guru (Tugaskan, Catat hasil); None bila tidak ada di daftar guru ini (404 di pemanggil)."""
    pasangan = penugasan_guru_aktif(kon, anak_guru(kon, principal, baku))
    pilihan = _pilihan_bergerbang(kon, pasangan)
    return pilih_event(pilihan, diminta, _event_bawaan(kon, pilihan, pasangan))


def ada_lomba_menu(kon, principal, baku: str) -> bool:
    """KP-26 diperluas: anak ditugaskan ke event aktif, atau event arsip dengan anak yang belum punya hasil resmi."""
    return bool(pilihan_guru(kon, principal, baku))


def tampil_menu(principal) -> bool:
    """Menu "Lomba" tampil: sakelar OSN_LOMBA hidup dan `ada_lomba_menu`. Galat baca = tidak tampil (fail-closed)."""
    if principal is None or getattr(principal, "peran", None) != "guru" or not contest_gate.aktif():
        return False
    baku = kelas_dasar.ke_baku(pesanan_alur.waktu_sekarang())
    try:
        with database.buka() as kon:
            return ada_lomba_menu(kon, principal, baku)
    except (sqlite3.Error, ValueError) as galat:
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


def simulasi_sah_minggu_ini(sesi: Sequence[R.RingkasSesi], epoch: int) -> int:
    """Banyak Simulasi sah (bukan asal kumpul) yang dimulai sejak Senin 00.00 WIB minggu ini."""
    awal = kartu.awal_minggu_wib(epoch)
    return sum(1 for s in sesi if not s.asal_kumpul and s.mode == PK.MODE_SIMULASI and s.mulai_epoch >= awal)


def _anak_ditugaskan(kon, siswa_id: int, nama: str, kelas: Optional[int], epoch: int, event_id: str,
                     hasil: Optional[hasil_resmi.HasilResmi] = None) -> AnakLomba:
    """Angka satu anak hanya dari event `event_id` (sesi, target, terbaik): Lomba guru per event."""
    sesi = contest_anak.sesi_sah(kon, siswa_id, epoch, paket_id=event_id)
    paket = contest_anak.paket_untuk_event(kon, siswa_id, event_id)
    return AnakLomba(
        siswa_id=siswa_id, nama=nama, kelas=kelas,
        sesi_minggu_ini=kartu.sesi_sah_minggu_ini(sesi, epoch),
        target_minggu_ini=None if paket is None else kartu.target_minggu_ini(paket.target_harian, epoch),
        belum_latihan=belum_latihan(sesi, epoch), hasil=hasil,
        terbaik=R.progres(kon, siswa_id, epoch, paket_id=event_id).terbaik,
        simulasi_minggu_ini=simulasi_sah_minggu_ini(sesi, epoch))


def _jumlah_target(anak: Sequence[AnakLomba]) -> Optional[int]:
    target = [a.target_minggu_ini for a in anak if a.target_minggu_ini is not None]
    return sum(target) if target else None


def _anak_di_event(kon, event_id: str, ids: Sequence[int], pasangan, epoch: int, nama, kelas,
                    hasil) -> Tuple[AnakLomba, ...]:
    milik_event = {sid for eid, sid in pasangan if eid == event_id}
    return tuple(_anak_ditugaskan(kon, sid, nama.get(sid, ""), kelas.get(sid), epoch, event_id, hasil.get(sid))
                 for sid in ids if sid in milik_event)


def _kandidat_event(ids: Sequence[int], pasangan, pilihan: Sequence[PilihanEvent], nama, kelas,
                    rentang: Optional[Tuple[int, int]]) -> Tuple[AnakKandidat, ...]:
    """Anak yang boleh ditugaskan ke event aktif: belum ditugaskan ke event aktif mana pun dan kelasnya di rentang."""
    aktif_ids = {p.paket.id for p in pilihan if p.aktif}
    terdaftar = {sid for eid, sid in pasangan if eid in aktif_ids}
    return tuple(AnakKandidat(sid, nama.get(sid, ""), kelas.get(sid)) for sid in ids
                 if sid not in terdaftar and not tugas.di_luar_rentang(kelas.get(sid), rentang))


def muat_halaman(kon, principal, epoch: int, baku: str, diminta: str = "") -> Optional[HalamanLomba]:
    """Data halaman Lomba guru untuk event `diminta` (kosong = bawaan). None bila gerbang Lomba tidak lolos atau event
    `diminta` tidak ada di pilihan guru ini; pemanggil menjawabnya 404 identik. Event aktif tanpa anak guru tetap tampil."""
    ids = anak_guru(kon, principal, baku)
    pasangan = penugasan_guru_aktif(kon, ids)
    pilihan = _pilihan_bergerbang(kon, pasangan)
    pilih = pilih_event(pilihan, diminta, _event_bawaan(kon, pilihan, pasangan))
    if pilih is None:
        return None
    event_id = pilih.paket.id
    nama, kelas = _nama(kon, ids), kelas_anak(kon, ids)
    rentang = rentang_kelas(kon, event_id)
    hasil = hasil_resmi.untuk_event(kon, event_id)
    ditugaskan = _anak_di_event(kon, event_id, ids, pasangan, epoch, nama, kelas, hasil)
    kandidat = _kandidat_event(ids, pasangan, pilihan, nama, kelas, rentang) if pilih.aktif else ()
    return HalamanLomba(
        paket=pilih.paket, event_id=event_id, pilihan=pilihan, aktif=pilih.aktif,
        bisa_catat=hasil_boleh_dicatat(pilih.paket, epoch), rentang_kelas=rentang,
        hari_lagi=PK.hari_menuju_lomba(pilih.paket, epoch), ditugaskan=ditugaskan, kandidat=kandidat,
        sesi_minggu_ini=sum(a.sesi_minggu_ini for a in ditugaskan),
        target_minggu_ini=_jumlah_target(ditugaskan),
        belum_latihan=sum(1 for a in ditugaskan if a.belum_latihan),
        simulasi_minggu_ini=sum(a.simulasi_minggu_ini for a in ditugaskan))

"""Pembuatan tugas guru untuk anak tertaut (D2a): satu jalur tanpa HTTP untuk rute tugas dan form Setelah sesi.

Fungsi di sini tidak menulis respons. Galat dilaporkan sebagai `GalatBuat` dengan `kode` tetap; pemanggil memetakan
kode itu ke status HTTP dan teksnya sendiri. Urutan tulis, tiap langkah yang gagal berhenti:
  1. baca saja: batas tugas aktif, dan duplikat 60 detik (rute lama saja);
  2. sesi latihan biasa lewat `teacher_pages.buat_sesi_seed_baru` (commit sendiri);
  3. baris tugas di guru-tugas.db;
  4. bila ada pertemuan: tautan di guru-catatan.db sebagai langkah TERAKHIR.
Gagal di langkah 3 atau 4 = sesi DIBATALKAN lewat `database.batalkan_sesi`, di luar blok yang di-commit normal
(rollback akan membatalkan pembatalan itu). Baris tugas yang tertinggal tetap ada (append-only) tetapi mengarah ke
sesi yang dibatalkan, sehingga pembaca mengabaikannya. Tautan (pertemuan, anak) yang sudah ada menghasilkan sesi
yang sama tanpa tulis baru; bila dua permintaan berlomba dan tautan terisi lebih dulu, sesi kita dibatalkan dan
sesi pemenang yang dikembalikan.
"""
from __future__ import annotations

import logging
import secrets
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple

import admin_store
import admin_store_core
import database
import guru_catatan_dasar as catatan
import guru_jadwal_http as jadwal_http
import guru_pertemuan_aturan as pertemuan
import guru_tautan_anak as tautan_anak
import guru_tugas_aturan as aturan
import guru_tugas_baca as tb
import guru_tugas_dasar as dasar
import guru_tugas_pertemuan as gtp
import jadwal_store as js
import teacher_pages
import tingkat_soal
import topics

_log = logging.getLogger(__name__)

KODE_BATAS = "batas"
KODE_DUPLIKAT = "duplikat"
KODE_BACA = "baca"
KODE_SIMPAN = "simpan"
KODE_TENGGAT = "tenggat"
ALASAN_BATAL_CATAT = "tugas guru tidak tercatat"
GALAT_BACA_TUGAS = (dasar.GalatTugas, sqlite3.Error, OSError)
GALAT_CATAT_SESI = (dasar.GalatTugas, catatan.GalatCatatanSesi, ValueError)
GALAT_SIMPAN = (dasar.GalatTugas, catatan.GalatCatatanSesi, sqlite3.Error, OSError, RuntimeError, ValueError)
GALAT_BACA_JADWAL = (admin_store_core.StoreBelumSiap, sqlite3.Error)
JENIS_PRIVAT = gtp.JENIS_PRIVAT
# Sama dengan `teacher_pages._kandidat_seed`. Tidak diambil dari guru_tugas_pratinjau karena modul itu mengimpor ini (siklus).
SEED_MAKS = 9_999_999
KALI_COBA_SEED = 500


class GalatBuat(Exception):
    """Tugas tidak bisa dibuat atau dibaca. `kode` salah satu KODE_*; pesan tanpa data privat dan tanpa path berkas."""

    def __init__(self, kode: str) -> None:
        super().__init__(kode)
        self.kode = kode


# --- tautan guru -> anak (invarian T3 dan F) ---------------------------------------------------

def akun_order(kon, order_id: str) -> Optional[str]:
    """Akun login anak pemilik order (`kelas_order.akun_id`). Hanya SELECT."""
    baris = kon.execute("SELECT akun_id FROM kelas_order WHERE id = ?", (order_id,)).fetchone()
    return baris["akun_id"] if baris else None


def anak_aktif(akun_id: Optional[str], siswa_id: int) -> bool:
    """Invarian F (3b): anak masih ada bila akun murid pemilik order aktif dan siswanya belum dianonimkan.
    Keluarga yang dihapus tidak menyentuh `kelas_order`, jadi tautan saja tidak cukup. Gagal tertutup."""
    return akun_id is not None and tautan_anak.anak_masih_ada(akun_id, siswa_id)


def _muat_tertaut(kon, guru_akun: str, order_id: str, kini: str) -> Optional[dict]:
    """`{siswa_id, akun_id}` bila order tertaut ke guru ini dan anaknya masih ada; None bila tidak."""
    siswa_id = tb.anak_tertaut(kon, guru_akun, order_id, kini)
    if siswa_id is None:
        return None
    akun_id = akun_order(kon, order_id)
    if not anak_aktif(akun_id, siswa_id):
        return None
    return {"siswa_id": siswa_id, "akun_id": akun_id}


def tertaut(guru_akun: str, order_id: str, kini: str) -> Optional[dict]:
    """Seperti `_muat_tertaut`, dengan galat baca DB admin dianggap tidak tertaut (fail-closed)."""
    return jadwal_http._baca_admin(lambda kon: _muat_tertaut(kon, guru_akun, order_id, kini), None)


def siswa_tertaut(guru_akun: str, kini: str) -> Set[int]:
    """`siswa_id` anak yang tertaut ke guru dan masih ada (invarian F). Galat baca = himpunan kosong."""
    def _muat(kon) -> Set[int]:
        hasil = set()
        for baris in tb.daftar_tertaut(kon, guru_akun, kini):
            if anak_aktif(akun_order(kon, baris["order_id"]), baris["siswa_id"]):
                hasil.add(baris["siswa_id"])
        return hasil
    return jadwal_http._baca_admin(_muat, set())


# --- tingkat dan topik -------------------------------------------------------------------------

def tingkat_anak(siswa_id: int) -> Optional[str]:
    """Level soal anak (`tingkat_soal`, ro). None bila anak tak ada, "" bila kelasnya belum diisi; galat baca melempar."""
    with jadwal_http._buka_belajar_baca() as kon:
        return tingkat_soal.efektif(kon, siswa_id)


def topik_untuk_tingkat(id_topik: str, tingkat: Optional[str]) -> bool:
    """Topik hanya boleh ditugaskan bila paketnya punya soal untuk tingkat anak (sama dengan palang buat_lembar)."""
    if tingkat is None:
        return False
    try:
        return tingkat in topics.ambil(id_topik).komposisi
    except (KeyError, ValueError):
        return False


def opsi_topik(tingkat: Optional[str]) -> Optional[list]:
    """Pilihan topik tugas untuk tingkat anak. None bila tingkat atau daftar topik tak terbaca."""
    if tingkat is None:
        return None
    try:
        return [(id_topik, label) for id_topik, label in aturan.daftar_topik_tugas()
                if topik_untuk_tingkat(id_topik, tingkat)]
    except ValueError:
        _log.warning("daftar topik tugas tidak terbaca")
        return None


# --- batas, duplikat, dan skor (baca saja) -----------------------------------------------------

def skor_sesi(tugas: List[dict]) -> Dict[int, dict]:
    """Skor ringkas sesi milik tugas-tugas itu, dibaca dari latihan.db mode ro. Galat baca melempar ke pemanggil."""
    pasangan = [(t["sesi_id"], t["siswa_id"]) for t in tugas]
    if not pasangan:
        return {}
    with jadwal_http._buka_belajar_baca() as kon:
        kon.row_factory = sqlite3.Row  # `skor_ringkas` membaca kolom bernama
        return tb.skor_ringkas(kon, pasangan)


def _detik_sejak(dibuat: str, kini: str) -> float:
    selisih = datetime.strptime(kini, pertemuan.FORMAT_WAKTU) - datetime.strptime(dibuat, pertemuan.FORMAT_WAKTU)
    return selisih.total_seconds()


def _duplikat(tugas: List[dict], topik: str, tenggat: Optional[str], kini: str) -> bool:
    """Tugas guru+anak+topik+tenggat yang sama dibuat kurang dari JENDELA_DUPLIKAT_DETIK yang lalu."""
    return any(
        t["topik"] == topik and t["tenggat"] == tenggat
        and 0 <= _detik_sejak(t["dibuat"], kini) < aturan.JENDELA_DUPLIKAT_DETIK
        for t in tugas
    )


def _aktif_belum_selesai(tugas: List[dict], skor: Dict[int, dict]) -> int:
    return sum(1 for t in tugas if t["sesi_id"] in skor and not skor[t["sesi_id"]]["selesai"])


def cek_batas(guru_akun: str, siswa_id: int, topik: str, tenggat: Optional[str], kini: str, *,
              cek_duplikat: bool) -> None:
    """Melempar GalatBuat bila tidak boleh dibuat. Batas dihitung dari tugas guru ini untuk anak ini saja.

    `cek_duplikat` hanya untuk rute tugas lama; form Setelah sesi memakai tautan sebagai kunci idempoten.
    """
    try:
        milik = [t for t in dasar.daftar_siswa(siswa_id) if t["guru_akun"] == guru_akun]
        skor = skor_sesi(milik)
    except GALAT_BACA_TUGAS as galat:
        _log.warning("tugas guru tidak terbaca saat cek batas: %s", type(galat).__name__)
        raise GalatBuat(KODE_BACA) from galat
    if _aktif_belum_selesai(milik, skor) >= aturan.BATAS_TUGAS_AKTIF:
        raise GalatBuat(KODE_BATAS)
    if cek_duplikat and _duplikat(milik, topik, tenggat, kini):
        raise GalatBuat(KODE_DUPLIKAT)


# --- tautan pertemuan dan tenggat --------------------------------------------------------------

def tautan_pertemuan(pertemuan_ref: str, mulai: str, siswa_id: int) -> Optional[dict]:
    """Tautan tugas untuk (pertemuan, anak), atau None. Galat baca melempar GalatBuat(KODE_BACA)."""
    try:
        return gtp.tugas_untuk_pertemuan(pertemuan_ref, mulai, siswa_id)
    except (ValueError, catatan.GalatCatatanSesi) as galat:
        _log.warning("tautan tugas pertemuan tidak terbaca: %s", type(galat).__name__)
        raise GalatBuat(KODE_BACA) from galat


def _baca_jadwal(fungsi):
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            return fungsi(kon)
    except GALAT_BACA_JADWAL as galat:
        _log.warning("jadwal tidak terbaca untuk tugas: %s", type(galat).__name__)
        raise GalatBuat(KODE_BACA) from galat


def tenggat_pertemuan_privat(order_id: str, ke: int, kini: str) -> Optional[str]:
    """Tenggat otomatis (waktu baku UTC) untuk pertemuan Private ke-`ke`, atau None bila itu pertemuan terakhir.

    Tenggat yang sudah lewat, atau pertemuan berikutnya yang tak terbaca, dilaporkan sebagai GalatBuat.
    """
    return tenggat_pertemuan(JENIS_PRIVAT, order_id, ke, kini)


def tenggat_pertemuan(jenis: str, id_awal: str, ke: int, kini: str) -> Optional[str]:
    """Seperti `tenggat_pertemuan_privat` untuk Private (`id_awal` = order) atau Mini (`id_awal` = kelompok)."""
    mulai = _baca_jadwal(lambda kon: gtp.mulai_berikutnya(kon, jenis, id_awal, ke))
    if mulai is None:
        return None
    try:
        return gtp.tenggat_otomatis(mulai, kini)
    except ValueError as galat:
        raise GalatBuat(KODE_TENGGAT) from galat


# --- tulis -------------------------------------------------------------------------------------

def _tautkan(sesi_id: int, siswa_id: int, pertemuan_pilihan: dict, kini: str) -> None:
    gtp.tautkan(sesi_id=sesi_id, pertemuan_ref=pertemuan_pilihan["pertemuan_ref"], mulai=pertemuan_pilihan["mulai"],
                pertemuan_ke=pertemuan_pilihan["pertemuan_ke"], siswa_id=siswa_id,
                tenggat=pertemuan_pilihan["tenggat"], dibuat=kini)


def _seed_belum_dipakai(kon, siswa_id: int, seed: Optional[int]) -> int:
    """`seed` yang diberi (wajib belum dipakai anak ini), atau seed acak yang belum dipakai. Aturan sama dengan
    `teacher_pages.buat_sesi_seed_baru`, dibaca dari koneksi tulis yang sama."""
    dipakai = {int(r["seed"]) for r in kon.execute("SELECT seed FROM sesi WHERE siswa_id = ?", (siswa_id,)).fetchall()}
    if seed is not None:
        if seed in dipakai:
            raise ValueError("seed ini sudah dipakai siswa ini")
        return seed
    for _ in range(KALI_COBA_SEED):
        kandidat = secrets.randbelow(SEED_MAKS) + 1
        if kandidat not in dipakai:
            return kandidat
    raise RuntimeError("gagal menemukan seed baru")


def _buat_sesi_latihan(kon, siswa_id: int, topik: str, level: Optional[str], jumlah_soal: Optional[int],
                       seed: Optional[int], urutan: Optional[Tuple[str, ...]]) -> int:
    """Sesi latihan biasa (`urutan` None, jalur lama) atau sesi dengan urutan template tetap (kompetensi).

    `level` None diselesaikan di sini, sama dengan validasi dan pratinjau: `buat_sesi_seed_baru` hanya membaca
    `siswa.tingkat`, dan tingkat kosong akan jatuh diam-diam ke level pertama paket.
    """
    if level is None:
        level = tingkat_soal.efektif(kon, siswa_id)
    if urutan is None:
        return teacher_pages.buat_sesi_seed_baru(kon, siswa_id, level=level, topik=topik,
                                                 jumlah_soal=jumlah_soal, seed=seed)
    kandidat = _seed_belum_dipakai(kon, siswa_id, seed)
    return database.buat_sesi_dari_urutan(kon, siswa_id, kandidat, urutan, topik=topik, level=level)


def _sesi_dan_catatan(guru_akun: str, siswa_id: int, topik: str, tenggat, kini: str,
                      pertemuan_pilihan: Optional[dict], sumber: str,
                      jumlah_soal: Optional[int] = None, level: Optional[str] = None,
                      seed: Optional[int] = None, urutan: Optional[Tuple[str, ...]] = None) -> Optional[int]:
    """sesi_id bila semua baris tercatat; None bila gagal dan sesinya sudah dibatalkan (di luar blok commit).

    `level` None = level kelas anak (jalur lama); bila diisi, generator memakai level itu. `urutan` diisi = sesi
    dengan komposisi template itu (kompetensi); saat itu `level` harus level efektif, bukan None.
    """
    with database.buka() as kon:
        sesi_id = _buat_sesi_latihan(kon, siswa_id, topik, level, jumlah_soal, seed, urutan)
        try:
            dasar.catat(sesi_id, siswa_id, guru_akun, topik, tenggat, kini, sumber=sumber)
            if pertemuan_pilihan is not None:
                _tautkan(sesi_id, siswa_id, pertemuan_pilihan, kini)
        except GALAT_CATAT_SESI:
            database.batalkan_sesi(kon, sesi_id, ALASAN_BATAL_CATAT)
            return None
    return sesi_id


def buat_sesi_dan_catat(guru_akun: str, siswa_id: int, topik: str, tenggat: Optional[str], kini: str, *,
                        pertemuan: Optional[dict] = None, sumber: str = dasar.SUMBER_BANK,
                        jumlah_soal: Optional[int] = None, level: Optional[str] = None,
                        seed: Optional[int] = None, urutan: Optional[Tuple[str, ...]] = None) -> int:
    """Sesi latihan dan baris tugas (dan tautan bila `pertemuan` diberikan). Mengembalikan id sesi."""
    try:
        sesi_id = _sesi_dan_catatan(guru_akun, siswa_id, topik, tenggat, kini, pertemuan, sumber,
                                    jumlah_soal=jumlah_soal, level=level, seed=seed, urutan=urutan)
    except GALAT_SIMPAN as galat:
        _log.error("tugas guru gagal dibuat: %s", type(galat).__name__)
        raise GalatBuat(KODE_SIMPAN) from galat
    if sesi_id is None:
        raise GalatBuat(KODE_SIMPAN)
    return sesi_id


def buat_untuk_pertemuan(guru_akun: str, siswa_id: int, topik: str, pertemuan_pilihan: dict, kini: str, *,
                         sumber: str = dasar.SUMBER_BANK) -> int:
    """Tugas untuk satu (pertemuan, anak). `pertemuan_pilihan`: pertemuan_ref, mulai, pertemuan_ke, tenggat (UTC baku
    atau None). Tautan yang sudah ada menghasilkan sesinya tanpa tulis baru. Tenggat dihitung pemanggil."""
    sudah = tautan_pertemuan(pertemuan_pilihan["pertemuan_ref"], pertemuan_pilihan["mulai"], siswa_id)
    if sudah is not None:
        return sudah["sesi_id"]
    tenggat = None if pertemuan_pilihan["tenggat"] is None else gtp.tanggal_tenggat_wib(pertemuan_pilihan["tenggat"])
    cek_batas(guru_akun, siswa_id, topik, tenggat, kini, cek_duplikat=False)
    try:
        return buat_sesi_dan_catat(guru_akun, siswa_id, topik, tenggat, kini, pertemuan=pertemuan_pilihan,
                                   sumber=sumber)
    except GalatBuat as galat:
        if galat.kode != KODE_SIMPAN:
            raise
        sudah = tautan_pertemuan(pertemuan_pilihan["pertemuan_ref"], pertemuan_pilihan["mulai"], siswa_id)
        if sudah is None:
            raise
        return sudah["sesi_id"]

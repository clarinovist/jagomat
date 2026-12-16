"""Validasi dan tulis `lomba_event` untuk halaman admin Event Lomba (7c).

Validasi di server adalah sumber kebenaran; CHECK di DB hanya lapisan kedua. Isian soal (jumlah soal, isian latihan,
isian simulasi) tidak pernah datang dari form: saat membuat diisi dari konstanta `contest_paket`, saat mengubah tidak
disentuh sama sekali. Durasi diterima dalam menit dan disimpan dalam detik. Semua tulis memakai parameter SQL dan satu
koneksi `database.buka()` (transaksi otomatis, foreign key aktif).
"""
from __future__ import annotations

import datetime
import re
import sqlite3
from typing import Mapping, Optional

import contest_bank as BANK
import contest_paket as PK
import database

STATUS_DRAF, STATUS_AKTIF, STATUS_ARSIP = "draf", "aktif", "arsip"
STATUS_SAH = (STATUS_DRAF, STATUS_AKTIF, STATUS_ARSIP)
STATUS_SIMPAN_BARU = (STATUS_DRAF, STATUS_AKTIF)  # buat: draf, atau langsung aktif ("Simpan dan aktifkan")
STATUS_SIMPAN_UBAH = (None, STATUS_AKTIF)  # ubah: status tetap, atau langsung aktif
KELAS_TERENDAH, KELAS_TERTINGGI = 1, 9
TARGET_TERENDAH = 0
NAMA_MAKS, NAMA_PENDEK_MAKS = 80, 40
KETERANGAN_MAKS = 80
ID_MAKS = 64
ID_CADANGAN = frozenset({"baru", "contoh"})  # `/admin/lomba/baru` dan `/admin/lomba/contoh` adalah rute; id ini tidak boleh dipakai event
MAKS_PENCATAT = 64
KUNCI_ID = "id"
KUNCI_CENTANG = "tampil_hitung_mundur"
KUNCI_BANK = "bank"  # P7g-1: opsional; tidak dikirim = bank bawaan (NULL)
KUNCI_KETERANGAN = "keterangan"  # opsional; kosong atau tidak dikirim = NULL (tidak tampil ke anak)
KUNCI_ISIAN_LATIHAN = "jumlah_isian"  # isian per event; rentang PK.ISIAN_LATIHAN_RENTANG; berlaku untuk sesi baru
KUNCI_ISIAN_SIMULASI = "isian_simulasi"  # rentang PK.ISIAN_SIMULASI_RENTANG; berlaku untuk sesi baru
KUNCI_FORM_UBAH = frozenset((
    "nama", "nama_pendek", "tanggal", "kelas_min", "kelas_maks", "target_harian",
    "durasi_latihan_menit", "durasi_simulasi_menit", KUNCI_ISIAN_LATIHAN, KUNCI_ISIAN_SIMULASI,
))
POLA_ID = re.compile(r"[a-z0-9_]{3,%d}" % ID_MAKS)
POLA_ANGKA = re.compile(r"[0-9]{1,3}")
POLA_TANGGAL = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
KOLOM_BACA = (
    "id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, jumlah_isian, isian_simulasi, "
    "durasi_latihan_detik, durasi_simulasi_detik, target_harian, tampil_hitung_mundur, bank_id, diubah_epoch, "
    "diubah_oleh"
)
KOLOM_KETERANGAN = "keterangan"
KOLOM_KETERANGAN_BELUM = "NULL AS keterangan"  # DB yang belum punya kolom ini dibaca NULL (tanpa menulis)
SQL_DAFTAR = "SELECT {kolom} FROM lomba_event ORDER BY tanggal IS NULL, tanggal, id"
SQL_AMBIL = "SELECT {kolom} FROM lomba_event WHERE id = ?"
SQL_BUAT = (
    "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
    "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
    "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh, keterangan) "
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
SQL_UBAH = (
    "UPDATE lomba_event SET nama = ?, nama_pendek = ?, tanggal = ?, kelas_min = ?, kelas_maks = ?, "
    "target_harian = ?, durasi_latihan_detik = ?, durasi_simulasi_detik = ?, tampil_hitung_mundur = ?, "
    "bank_id = ?, jumlah_isian = ?, isian_simulasi = ?, diubah_epoch = ?, diubah_oleh = ?, keterangan = ?, "
    "status = COALESCE(?, status) WHERE id = ? AND status <> 'arsip'"   # arsip terkunci juga di tulis (TOCTOU)
)
SQL_STATUS = "UPDATE lomba_event SET status = ?, diubah_epoch = ?, diubah_oleh = ? WHERE id = ?"
SQL_JUMLAH_AKTIF = "SELECT paket_id, COUNT(*) AS jumlah FROM lomba_penugasan WHERE aktif = 1 GROUP BY paket_id"
COPY_ISIAN = "Isian form tidak sah."
COPY_ID = ("Id event hanya huruf kecil, angka, dan garis bawah (3 sampai %d karakter), dan tidak boleh \"baru\" atau \"contoh\"."
           % ID_MAKS)


class IsianTolak(ValueError):
    """Isian form ditolak; pesannya berbahasa Indonesia dan ditampilkan apa adanya (di-escape di halaman)."""


class IdSudahAda(Exception):
    """Id event sudah dipakai event lain; tidak ada yang ditulis."""


def _teks(nilai, label: str, maks: int) -> str:
    if type(nilai) is not str or not 1 <= len(nilai.strip()) <= maks or any(ord(c) < 32 for c in nilai):
        raise IsianTolak(f"{label} wajib diisi, paling banyak {maks} karakter, dan satu baris.")
    return nilai.strip()


def _bilangan(nilai, label: str, bawah: int, atas: int) -> int:
    if type(nilai) is not str or POLA_ANGKA.fullmatch(nilai) is None:
        raise IsianTolak(f"{label} harus angka bulat {bawah} sampai {atas}.")
    angka = int(nilai)
    if not bawah <= angka <= atas:
        raise IsianTolak(f"{label} harus angka bulat {bawah} sampai {atas}.")
    return angka


def _tanggal(nilai) -> Optional[str]:
    if nilai == "":
        return None
    if type(nilai) is not str or POLA_TANGGAL.fullmatch(nilai) is None:
        raise IsianTolak("Tanggal lomba harus YYYY-MM-DD yang valid, atau dikosongkan.")
    try:
        datetime.date.fromisoformat(nilai)
    except ValueError:
        raise IsianTolak("Tanggal lomba harus YYYY-MM-DD yang valid, atau dikosongkan.") from None
    return nilai


def _centang(nilai) -> int:
    if nilai is None:
        return 0
    if nilai != "1":
        raise IsianTolak("Pilihan hitung mundur tidak sah.")
    return 1


def _bank(nilai) -> Optional[str]:
    """Bank soal dari form: tidak dikirim = NULL (bank bawaan); selain itu harus bank sah (`contest_bank.bank_sah`, SASMO hanya bila sakelar hidup)."""
    if nilai is None:
        return None
    if not BANK.bank_sah(nilai):
        raise IsianTolak("Bank soal tidak dikenal. Pilih bank dari daftar.")
    return nilai


def _keterangan(nilai) -> Optional[str]:
    """Keterangan opsional: tidak dikirim atau kosong = NULL; selain itu satu baris, paling banyak KETERANGAN_MAKS."""
    if nilai is None:
        return None
    if type(nilai) is not str or len(nilai.strip()) > KETERANGAN_MAKS or any(ord(c) < 32 for c in nilai):
        raise IsianTolak(f"Keterangan paling banyak {KETERANGAN_MAKS} karakter dan satu baris.")
    return nilai.strip() or None


def _menit_ke_detik(nilai, label: str) -> int:
    menit = _bilangan(nilai, label, PK.DURASI_MIN_MENIT, PK.DURASI_MAKS_MENIT)
    return menit * PK.DETIK_PER_MENIT


def id_otomatis(nama: str) -> str:
    """Gunakan akhiran terkecil yang tersedia. INSERT tetap memeriksa keunikan."""
    dasar = re.sub("[^a-z0-9]+", "_", _teks(nama, "Nama event", NAMA_MAKS).lower()).strip("_")[:64]
    if len(dasar) < 3 or dasar in ID_CADANGAN:
        dasar = ("lomba_" + dasar).rstrip("_")
    terpakai = {baris["id"] for baris in daftar_event()}
    calon = dasar
    nomor = 1
    while calon in terpakai:
        nomor += 1
        akhir = "_" + str(nomor)
        calon = dasar[:64 - len(akhir)].rstrip("_") + akhir
    return calon


def periksa_id(nilai) -> str:
    """Id slug untuk event baru: huruf kecil, angka, garis bawah; 3 sampai 64 karakter; bukan id cadangan."""
    if type(nilai) is not str or POLA_ID.fullmatch(nilai) is None or nilai in ID_CADANGAN:
        raise IsianTolak(COPY_ID)
    return nilai


def periksa_isian(data: Mapping, *, dengan_id: bool) -> dict:
    """Isian form ubah (atau buat bila `dengan_id`) yang sudah divalidasi dan dinormalisasi.

    Field harus persis himpunan form (boleh ditambah centang hitung mundur). Field asing, termasuk isian soal,
    dan field yang hilang ditolak. Hasilnya siap dipakai `buat_event` / `ubah_event`.
    """
    harap = KUNCI_FORM_UBAH | ({KUNCI_ID} if dengan_id else frozenset())
    if not harap <= set(data) <= harap | {KUNCI_CENTANG, KUNCI_BANK, KUNCI_KETERANGAN}:
        raise IsianTolak(COPY_ISIAN)
    kelas_min = _bilangan(data["kelas_min"], "Kelas minimum", KELAS_TERENDAH, KELAS_TERTINGGI)
    kelas_maks = _bilangan(data["kelas_maks"], "Kelas maksimum", KELAS_TERENDAH, KELAS_TERTINGGI)
    if kelas_min > kelas_maks:
        raise IsianTolak("Kelas minimum tidak boleh lebih besar dari kelas maksimum.")
    isian = {
        "nama": _teks(data["nama"], "Nama event", NAMA_MAKS),
        "nama_pendek": _teks(data["nama_pendek"], "Nama pendek", NAMA_PENDEK_MAKS),
        "tanggal": _tanggal(data["tanggal"]),
        "kelas_min": kelas_min,
        "kelas_maks": kelas_maks,
        "target_harian": _bilangan(data["target_harian"], "Target harian", TARGET_TERENDAH, PK.MAKS_TARGET_HARIAN),
        "durasi_latihan_detik": _menit_ke_detik(data["durasi_latihan_menit"], "Durasi latihan (menit)"),
        "durasi_simulasi_detik": _menit_ke_detik(data["durasi_simulasi_menit"], "Durasi simulasi (menit)"),
        "jumlah_isian": _bilangan(data[KUNCI_ISIAN_LATIHAN], "Isian di Latihan", *PK.ISIAN_LATIHAN_RENTANG),
        "isian_simulasi": _bilangan(data[KUNCI_ISIAN_SIMULASI], "Isian di Simulasi", *PK.ISIAN_SIMULASI_RENTANG),
        "tampil_hitung_mundur": _centang(data.get(KUNCI_CENTANG)),
        "bank_id": _bank(data.get(KUNCI_BANK)),
        "keterangan": _keterangan(data.get(KUNCI_KETERANGAN)),
    }
    if dengan_id:
        isian[KUNCI_ID] = periksa_id(data[KUNCI_ID])
    return isian


def _pencatat(oleh: str) -> str:
    return str(oleh)[:MAKS_PENCATAT]


def _punya_keterangan(kon) -> bool:
    return any(baris[1] == KOLOM_KETERANGAN for baris in kon.execute("PRAGMA table_info(lomba_event)"))


def _kolom_baca(kon) -> str:
    """Kolom baca event; DB tanpa kolom keterangan dibaca sebagai NULL (tanpa menulis)."""
    return f"{KOLOM_BACA}, {KOLOM_KETERANGAN if _punya_keterangan(kon) else KOLOM_KETERANGAN_BELUM}"


def daftar_event() -> list:
    with database.buka() as kon:
        return [dict(baris) for baris in kon.execute(SQL_DAFTAR.format(kolom=_kolom_baca(kon))).fetchall()]


def ambil_event(id_event: str) -> Optional[dict]:
    with database.buka() as kon:
        baris = kon.execute(SQL_AMBIL.format(kolom=_kolom_baca(kon)), (id_event,)).fetchone()
    return None if baris is None else dict(baris)


def jumlah_penugasan_aktif() -> dict:
    """Jumlah penugasan aktif per event (`paket_id`) dalam satu kueri; event tanpa penugasan aktif tidak ada."""
    with database.buka() as kon:
        return {baris["paket_id"]: baris["jumlah"] for baris in kon.execute(SQL_JUMLAH_AKTIF).fetchall()}


def buat_event(isian: Mapping, oleh: str, sekarang: int, status: str = STATUS_DRAF) -> None:
    """Event baru berstatus draf, atau aktif bila `status` aktif. Jumlah soal tetap; isian dari form (rentang perakit)."""
    if status not in STATUS_SIMPAN_BARU:
        raise ValueError("status awal event tidak sah")
    try:
        with database.buka() as kon:
            kon.execute(SQL_BUAT, (
                isian[KUNCI_ID], isian["nama"], isian["nama_pendek"], isian["tanggal"], status,
                isian["kelas_min"], isian["kelas_maks"], PK.JUMLAH_SOAL_WAJIB, isian["jumlah_isian"],
                isian["isian_simulasi"], isian["durasi_latihan_detik"], isian["durasi_simulasi_detik"],
                isian["target_harian"], isian["tampil_hitung_mundur"], isian["bank_id"], sekarang, _pencatat(oleh),
                isian["keterangan"],
            ))
    except sqlite3.IntegrityError as galat:
        if "lomba_event.id" in str(galat):
            raise IdSudahAda() from None
        raise


def ubah_event(id_event: str, isian: Mapping, oleh: str, sekarang: int, status: Optional[str] = None) -> bool:
    """Ubah isian yang boleh diubah admin. `status` aktif ikut diubah dalam UPDATE yang sama (None = status tetap).

    False bila event tidak ada atau sudah diarsip (dicek di UPDATE yang sama, bukan hanya baca sebelumnya).
    """
    if status not in STATUS_SIMPAN_UBAH:
        raise ValueError("status ubah event tidak sah")
    with database.buka() as kon:
        cursor = kon.execute(SQL_UBAH, (
            isian["nama"], isian["nama_pendek"], isian["tanggal"], isian["kelas_min"], isian["kelas_maks"],
            isian["target_harian"], isian["durasi_latihan_detik"], isian["durasi_simulasi_detik"],
            isian["tampil_hitung_mundur"], isian["bank_id"], isian["jumlah_isian"], isian["isian_simulasi"],
            sekarang, _pencatat(oleh), isian["keterangan"], status, id_event,
        ))
    return cursor.rowcount == 1


def ubah_status(id_event: str, tujuan: str, oleh: str, sekarang: int) -> bool:
    """Ubah status draf/aktif/arsip. False bila event tidak ada. Sesi lama anak tidak dihapus."""
    if tujuan not in STATUS_SAH:
        raise IsianTolak("Status tujuan tidak dikenal.")
    with database.buka() as kon:
        cursor = kon.execute(SQL_STATUS, (tujuan, sekarang, _pencatat(oleh), id_event))
    return cursor.rowcount == 1

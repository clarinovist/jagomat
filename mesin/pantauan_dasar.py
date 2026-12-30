"""Penyimpanan pantauan perjalanan pengguna: DB SQLite terpisah (`pantauan.db`), skema dan buka berkas.

Isinya hitungan tanpa identitas anak: tidak ada nama, nomor, IP, user agent, jawaban, atau siswa_id. Semua nilai
kategori dijaga CHECK. Bukan append-only: hitungan memang di-UPSERT dan baris akun mati direkonsiliasi. Berkas
dibuat privat 0600 pada tulis pertama, tanpa WAL; baca tidak pernah membuat berkas.

Kolom `materi` menyimpan label awam yang tampil (label topik bisa diubah admin), jadi dijaga panjangnya saja,
bukan allowlist.
"""
from __future__ import annotations

import logging
import os
import sqlite3
import stat
from contextlib import closing, contextmanager
from datetime import timedelta
from pathlib import Path
from typing import Iterator, Optional

from pantauan_bentuk import NAMA_BERKAS, TABEL_SKEMA, VERSI_SKEMA

_log = logging.getLogger(__name__)

ENV_DB = "PANTAUAN_DB"
BERKAS_BAWAAN = "/data/" + NAMA_BERKAS
IZIN_BERKAS = 0o600
TIMEOUT_DETIK = 5.0
TIMEOUT_KUNCI_UJI_DETIK = 0.0

TUJUAN_SAH = ("nilai", "lomba", "kebiasaan")
SUMBER_SAH = ("langsung", "ig", "tiktok", "yt", "wa", "google", "guru", "lain", "iklan")
HALAMAN_SAH = ("landing", "daftar", "tka", "tka_tryout", "tka_selesai")
KELAS_TAK_DIKETAHUI = 0
KELAS_MAKS = 6
PANJANG_MATERI_MAKS = 80
# Tabel ber-CHECK sumber -> kolomnya, untuk disalin saat CHECK diperluas (lihat `_perluas_sumber`).
KOLOM_BERSUMBER = (
    ("asal_daftar", "id_akun, tujuan, sumber, dibuat"),
    ("kunjungan", "tanggal, halaman, sumber, jumlah"),
)
# Nilai yang harus sudah ada di CHECK tiap tabel itu; yang kurang berarti tabelnya usang.
NILAI_WAJIB = {"asal_daftar": SUMBER_SAH, "kunjungan": SUMBER_SAH + HALAMAN_SAH}
SELISIH_WIB = timedelta(hours=7)

_PESAN_TULIS = "Pantauan tidak bisa ditulis."
_PESAN_BACA = "Pantauan tidak bisa dibaca."
_PESAN_SKEMA = "Skema pantauan tidak dikenali."

_DUA = "[0-9][0-9]"
_POLA_BULAN = f"'{_DUA}{_DUA}-{_DUA}'"
_POLA_TANGGAL = f"'{_DUA}{_DUA}-{_DUA}-{_DUA}'"
_POLA_WAKTU = f"'{_DUA}{_DUA}-{_DUA}-{_DUA}T{_DUA}:{_DUA}:{_DUA}'"
_CEK_AKUN = (
    "id_akun TEXT NOT NULL PRIMARY KEY CHECK(length(id_akun)=37 AND substr(id_akun,1,5)='akun_' "
    "AND substr(id_akun,6) NOT GLOB '*[^0-9a-f]*')"
)


def _daftar_sql(nilai: tuple) -> str:
    """Allowlist konstanta modul ini sebagai daftar SQL (tidak pernah memuat input pengguna)."""
    return ",".join("'%s'" % butir for butir in nilai)


DDL_SKEMA = (
    "CREATE TABLE materi_tercatat (\n"
    "  cek_id INTEGER NOT NULL CHECK(cek_id>0),\n"
    f"  selesai_pada TEXT NOT NULL CHECK(selesai_pada GLOB {_POLA_WAKTU}),\n"
    "  PRIMARY KEY (cek_id, selesai_pada)\n"
    ")",
    "CREATE TABLE materi_cek (\n"
    f"  bulan TEXT NOT NULL CHECK(bulan GLOB {_POLA_BULAN}),\n"
    f"  kelas INTEGER NOT NULL CHECK(kelas BETWEEN {KELAS_TAK_DIKETAHUI} AND {KELAS_MAKS}),\n"
    f"  materi TEXT NOT NULL CHECK(length(materi) BETWEEN 1 AND {PANJANG_MATERI_MAKS}),\n"
    "  anak INTEGER NOT NULL CHECK(anak>0),\n"
    "  benar INTEGER NOT NULL,\n"
    "  total INTEGER NOT NULL,\n"
    "  CHECK(benar>=0 AND benar<=total),\n"
    "  PRIMARY KEY (bulan, kelas, materi)\n"
    ")",
    "CREATE TABLE mulai_cek (\n"
    f"  {_CEK_AKUN},\n"
    f"  tanggal TEXT NOT NULL CHECK(tanggal GLOB {_POLA_TANGGAL})\n"
    ")",
    "CREATE TABLE asal_daftar (\n"
    f"  {_CEK_AKUN},\n"
    f"  tujuan TEXT CHECK(tujuan IS NULL OR tujuan IN ({_daftar_sql(TUJUAN_SAH)})),\n"
    f"  sumber TEXT NOT NULL CHECK(sumber IN ({_daftar_sql(SUMBER_SAH)})),\n"
    f"  dibuat TEXT NOT NULL CHECK(dibuat GLOB {_POLA_WAKTU})\n"
    ")",
    "CREATE TABLE kunjungan (\n"
    f"  tanggal TEXT NOT NULL CHECK(tanggal GLOB {_POLA_TANGGAL}),\n"
    f"  halaman TEXT NOT NULL CHECK(halaman IN ({_daftar_sql(HALAMAN_SAH)})),\n"
    f"  sumber TEXT NOT NULL CHECK(sumber IN ({_daftar_sql(SUMBER_SAH)})),\n"
    "  jumlah INTEGER NOT NULL CHECK(jumlah>0),\n"
    "  PRIMARY KEY (tanggal, halaman, sumber)\n"
    ")",
)


class GalatPantauan(Exception):
    """DB pantauan tidak bisa dibuka, dibaca, atau ditulis. Pesan tidak memuat path maupun data."""


def _path_db(path) -> Path:
    """Tujuan DB: argumen, lalu env (dibaca saat dipanggil), lalu bawaan."""
    if path is not None:
        return Path(path)
    return Path(os.environ.get(ENV_DB, BERKAS_BAWAAN))


def _periksa_bukan_symlink(tujuan: Path, pesan: str) -> None:
    """Tolak symlink di komponen terakhir: SQLite akan mengikutinya ke sasaran di luar DB ini."""
    try:
        mode = os.lstat(tujuan).st_mode
    except FileNotFoundError:
        return
    except OSError as err:
        raise GalatPantauan(pesan) from err
    if stat.S_ISLNK(mode):
        raise GalatPantauan(pesan)


def _siapkan_berkas(tujuan: Path) -> bool:
    """Berkas baru dibuat 0600 sebelum SQLite membukanya. True bila dibuat di sini; yang sudah ada tidak diubah."""
    try:
        os.close(os.open(tujuan, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), IZIN_BERKAS))
    except FileExistsError:
        return False
    return True


def _buang_bila_kosong(tujuan: Path) -> None:
    """Buang berkas 0 byte tanpa penulis lain (backup operasional menolaknya). Galat apa pun = biarkan."""
    try:
        with closing(sqlite3.connect(tujuan.resolve().as_uri() + "?mode=rw", uri=True,
                                     timeout=TIMEOUT_KUNCI_UJI_DETIK)) as kon:
            kon.execute("BEGIN EXCLUSIVE")
            kosong = tujuan.stat().st_size == 0
            kon.execute("ROLLBACK")
        if kosong:
            tujuan.unlink()
    except (OSError, sqlite3.Error):
        _log.warning("berkas pantauan kosong tidak bisa dibersihkan")


@contextmanager
def transaksi(kon: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Satu `BEGIN IMMEDIATE` pada koneksi autocommit; commit bila selesai, rollback bila gagal."""
    kon.execute("BEGIN IMMEDIATE")
    try:
        yield kon
        kon.execute("COMMIT")
    finally:
        if kon.in_transaction:
            kon.execute("ROLLBACK")


def _versi(kon) -> int:
    return kon.execute("PRAGMA user_version").fetchone()[0]


def _sql_tabel(kon, nama: str) -> str:
    baris = kon.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone()
    return "" if baris is None else baris[0]


def _tabel_usang(kon) -> tuple:
    """Nama tabel yang CHECK-nya belum memuat semua `NILAI_WAJIB` (dibuat sebelum sumber atau halaman baru ada)."""
    usang = []
    for nama, _kolom in KOLOM_BERSUMBER:
        sql = _sql_tabel(kon, nama)
        if sql and any("'%s'" % nilai not in sql for nilai in NILAI_WAJIB[nama]):
            usang.append(nama)
    return tuple(usang)


def _jumlah_baris(kon, nama: str) -> int:
    return kon.execute(f"SELECT COUNT(*) FROM {nama}").fetchone()[0]


def _bangun_ulang(kon, nama: str) -> None:
    """Ganti satu tabel dengan DDL terkini tanpa kehilangan baris. Pemanggil memegang transaksinya."""
    kolom = dict(KOLOM_BERSUMBER)[nama]
    ddl = next(d for d in DDL_SKEMA if d.startswith(f"CREATE TABLE {nama} "))
    lama = nama + "_lama"
    kon.execute(f"ALTER TABLE {nama} RENAME TO {lama}")
    kon.execute(ddl)
    kon.execute(f"INSERT INTO {nama} ({kolom}) SELECT {kolom} FROM {lama}")
    if _jumlah_baris(kon, nama) != _jumlah_baris(kon, lama):
        raise GalatPantauan(_PESAN_SKEMA)
    kon.execute(f"DROP TABLE {lama}")


def _perluas_sumber(kon) -> None:
    """Perluas CHECK sumber dan halaman di tempat, semua atau tidak sama sekali. VERSI_SKEMA tidak berubah."""
    if not _tabel_usang(kon):
        return
    with transaksi(kon):
        for nama in _tabel_usang(kon):  # diperiksa ulang: proses lain bisa sudah memperluasnya
            _bangun_ulang(kon, nama)


def _buat_skema(kon) -> None:
    """Buat kelima tabel bila DB masih versi 0; versi lain selain VERSI_SKEMA ditolak."""
    if _versi(kon) == VERSI_SKEMA:
        return
    with transaksi(kon):
        versi = _versi(kon)
        if versi == VERSI_SKEMA:
            return
        if versi != 0:
            raise GalatPantauan(_PESAN_SKEMA)
        for ddl in DDL_SKEMA:
            kon.execute(ddl)
        kon.execute(f"PRAGMA user_version = {VERSI_SKEMA}")


def _pastikan_skema(kon) -> None:
    _buat_skema(kon)
    _perluas_sumber(kon)


@contextmanager
def buka_tulis(path=None, *, timeout: float = TIMEOUT_DETIK) -> Iterator[sqlite3.Connection]:
    """Koneksi tulis autocommit berskema siap; pakai `transaksi` untuk tulisan atomik.

    Galat SQLite/OS (termasuk yang terjadi di dalam blok pemanggil) menjadi `GalatPantauan`.
    """
    tujuan = _path_db(path)
    _periksa_bukan_symlink(tujuan, _PESAN_TULIS)
    dibuat_di_sini = False
    try:
        dibuat_di_sini = _siapkan_berkas(tujuan)
        with closing(sqlite3.connect(str(tujuan), timeout=timeout, isolation_level=None)) as kon:
            _pastikan_skema(kon)
            yield kon
    except (OSError, sqlite3.Error) as err:
        raise GalatPantauan(_PESAN_TULIS) from err
    finally:
        if dibuat_di_sini:
            _buang_bila_kosong(tujuan)


@contextmanager
def buka_baca(path=None, *, timeout: float = TIMEOUT_DETIK) -> Iterator[Optional[sqlite3.Connection]]:
    """Koneksi `mode=ro` + `query_only`, atau None bila berkas belum ada / belum berskema. Tidak membuat berkas."""
    tujuan = _path_db(path)
    _periksa_bukan_symlink(tujuan, _PESAN_BACA)
    if not tujuan.exists():
        yield None
        return
    try:
        with closing(sqlite3.connect(tujuan.resolve().as_uri() + "?mode=ro", uri=True, timeout=timeout)) as kon:
            kon.execute("PRAGMA query_only = ON")
            versi = _versi(kon)
            if versi not in (0, VERSI_SKEMA):
                raise GalatPantauan(_PESAN_SKEMA)
            yield kon if versi == VERSI_SKEMA else None
    except (OSError, sqlite3.Error) as err:
        raise GalatPantauan(_PESAN_BACA) from err

"""Dasar email orang tua: DB SQLite terpisah (`surel-ortu.db`), konstanta, bentuk momen, dan alat waktu.

Isinya alamat email orang dewasa pembayar (PII): berkas dibuat privat 0600, symlink ditolak, tanpa WAL, dan baca tidak
pernah membuat berkas. Terpisah dari data belajar anak, jadi kontrak persistensi rilis tidak berubah. Pesan galat dan
log tidak memuat alamat, token, atau path. Waktu = UTC naif `YYYY-MM-DDTHH:MM:SS` (format ledger pesanan).
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import stat
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from types import MappingProxyType
from typing import Iterator, Mapping, Optional

from harian_langganan_dasar import FORMAT_WAKTU, ke_baku
from surel_ortu_bentuk import NAMA_BERKAS, VERSI_SKEMA

_log = logging.getLogger(__name__)

ENV_DB = "SUREL_ORTU_DB"
BERKAS_BAWAAN = "/data/" + NAMA_BERKAS
IZIN_BERKAS = 0o600
TIMEOUT_DETIK = 5.0

WAJIB_SAAT_DAFTAR = True  # email wajib di form daftar akun orang tua (keputusan Pemilik 25 Nov 2026)

STATUS_MENUNGGU, STATUS_AKTIF, STATUS_BERHENTI = "menunggu", "aktif", "berhenti"
KIRIM_ANTRE, KIRIM_TERKIRIM, KIRIM_GAGAL, KIRIM_BATAL = "antre", "terkirim", "gagal", "batal"

JENIS_KONFIRMASI = "konfirmasi"
JENIS_SANDI = "sandi"  # tautan ganti sandi; `data` memuat token utuh hanya selama antre
UMUR_SANDI_MENIT = 60
JENIS_TAGIHAN, JENIS_BUKTI_SETUJU, JENIS_BUKTI_TOLAK = "tagihan", "bukti_setuju", "bukti_tolak"
JENIS_SEGERA_HABIS, JENIS_HABIS = "segera_habis", "habis"
JENIS_PENGGANTI, JENIS_GURU_BARU, JENIS_KELOMPOK, JENIS_CATATAN = "pengganti", "guru_baru", "kelompok", "catatan"

PRODUK_KELAS, PRODUK_HARIAN, PRODUK_LOMBA, PRODUK_PETA = "kelas", "harian", "lomba", "peta"

_HEX64 = "length({k})=64 AND {k} NOT GLOB '*[^0-9a-f]*'"
_AKUN = ("length(id_akun)=37 AND substr(id_akun,1,5)='akun_' AND substr(id_akun,6) NOT GLOB '*[^0-9a-f]*'")


def _daftar_sql(nilai: tuple) -> str:
    """Allowlist konstanta modul ini sebagai daftar SQL (tidak pernah memuat input pengguna)."""
    return ",".join("'%s'" % butir for butir in nilai)


DDL_SKEMA = (
    "CREATE TABLE alamat (\n"
    f"  id_akun TEXT NOT NULL PRIMARY KEY CHECK({_AKUN}),\n"
    "  alamat TEXT NOT NULL CHECK(length(alamat) BETWEEN 3 AND 254),\n"
    f"  status TEXT NOT NULL CHECK(status IN ({_daftar_sql((STATUS_MENUNGGU, STATUS_AKTIF, STATUS_BERHENTI))})),\n"
    f"  token_konfirmasi TEXT UNIQUE CHECK(token_konfirmasi IS NULL OR ({_HEX64.format(k='token_konfirmasi')})),\n"
    "  konfirmasi_hingga TEXT,\n"
    f"  token_berhenti TEXT NOT NULL UNIQUE CHECK({_HEX64.format(k='token_berhenti')}),\n"
    "  aktif_pada TEXT,\n"
    "  aktivitas_terakhir TEXT NOT NULL,\n"
    "  dibuat TEXT NOT NULL,\n"
    "  diperbarui TEXT NOT NULL\n"
    ")",
    "CREATE TABLE kiriman (\n"
    "  kunci TEXT NOT NULL PRIMARY KEY CHECK(length(kunci) BETWEEN 1 AND 120),\n"
    f"  id_akun TEXT NOT NULL CHECK({_AKUN}),\n"
    "  jenis TEXT NOT NULL,\n"
    "  produk TEXT NOT NULL,\n"
    "  data TEXT NOT NULL CHECK(length(data)<=200),\n"
    f"  alamat_sidik TEXT NOT NULL CHECK({_HEX64.format(k='alamat_sidik')}),\n"
    f"  kotak_sidik TEXT NOT NULL CHECK({_HEX64.format(k='kotak_sidik')}),\n"
    "  siswa_id INTEGER CHECK(siswa_id IS NULL OR siswa_id>0),\n"
    "  status TEXT NOT NULL CHECK(status IN "
    f"({_daftar_sql((KIRIM_ANTRE, KIRIM_TERKIRIM, KIRIM_GAGAL, KIRIM_BATAL))})),\n"
    "  percobaan INTEGER NOT NULL DEFAULT 0 CHECK(percobaan>=0),\n"
    "  berikut TEXT NOT NULL,\n"
    "  dibuat TEXT NOT NULL,\n"
    "  selesai TEXT\n"
    ")",
    "CREATE INDEX idx_kiriman_antre ON kiriman(status, berikut)",
    "CREATE INDEX idx_kiriman_akun ON kiriman(id_akun)",
    "CREATE INDEX idx_kiriman_kotak ON kiriman(kotak_sidik, dibuat)",
)

_PESAN_TULIS = "Email orang tua tidak bisa ditulis."
_PESAN_BACA = "Email orang tua tidak bisa dibaca."
_PESAN_SKEMA = "Skema email orang tua tidak dikenali."


class GalatSurelOrtu(Exception):
    """DB email orang tua tidak bisa dibuka, dibaca, atau ditulis. Pesan tidak memuat path maupun data."""


@dataclass(frozen=True)
class Momen:
    """Satu kejadian yang layak dikabarkan. `kunci` unik per kejadian; `data` hanya tanggal atau nomor pertemuan."""

    kunci: str
    jenis: str
    produk: str
    siswa_id: int
    waktu: str
    data: Mapping[str, object] = MappingProxyType({})


def geser(baku: str, **selisih) -> str:
    """Waktu baku digeser; kata kunci `hari`, `jam`, `menit`."""
    delta = timedelta(days=selisih.pop("hari", 0), hours=selisih.pop("jam", 0), minutes=selisih.pop("menit", 0))
    if selisih:
        raise TypeError("satuan waktu tidak dikenal")
    return (datetime.strptime(ke_baku(baku), FORMAT_WAKTU) + delta).strftime(FORMAT_WAKTU)


def _data_akhir(jenis: str, data: str) -> str:
    """`data` baris yang selesai: baris sandi kehilangan token utuhnya dan hanya menyisakan revisi."""
    if jenis != JENIS_SANDI:
        return data
    try:
        return json.dumps({"rev": json.loads(data)["rev"]})
    except (ValueError, KeyError, TypeError):
        return "{}"


def akhiri(kon, status: str, waktu: str, syarat: str, argumen: tuple) -> int:
    """Tutup semua kiriman yang memenuhi `syarat` (SQL tetap dari modul pemanggil); hasil = jumlah baris.

    Semua perubahan ke status akhir lewat sini, supaya token utuh tidak pernah tertinggal.
    """
    baris = kon.execute("SELECT kunci, jenis, data FROM kiriman WHERE " + syarat, argumen).fetchall()
    kon.executemany("UPDATE kiriman SET status = ?, selesai = ?, data = ? WHERE kunci = ?",
                    [(status, waktu, _data_akhir(jenis, data), kunci) for kunci, jenis, data in baris])
    return len(baris)


def path_db(path=None) -> Path:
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
        raise GalatSurelOrtu(pesan) from err
    if stat.S_ISLNK(mode):
        raise GalatSurelOrtu(pesan)


def ada_berkas(path=None) -> bool:
    """True bila DB sudah ada; symlink ditolak. Dipakai supaya jalur tanpa data tidak membuat berkas."""
    tujuan = path_db(path)
    _periksa_bukan_symlink(tujuan, _PESAN_BACA)
    return tujuan.exists()


def _siapkan_berkas(tujuan: Path) -> bool:
    """Berkas baru dibuat 0600 sebelum SQLite membukanya. True bila dibuat di sini; yang sudah ada tidak diubah."""
    try:
        os.close(os.open(tujuan, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), IZIN_BERKAS))
    except FileExistsError:
        return False
    return True


def _buang_bila_kosong(tujuan: Path) -> None:
    """Buang berkas 0 byte sisa pembuatan yang gagal (backup operasional menolaknya)."""
    try:
        if tujuan.stat().st_size == 0:
            tujuan.unlink()
    except OSError:
        _log.warning("berkas email orang tua kosong tidak bisa dibersihkan")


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


def _pastikan_skema(kon) -> None:
    """Buat tabel bila DB masih versi 0; versi lain selain VERSI_SKEMA ditolak."""
    if _versi(kon) == VERSI_SKEMA:
        return
    with transaksi(kon):
        versi = _versi(kon)
        if versi == VERSI_SKEMA:
            return
        if versi != 0:
            raise GalatSurelOrtu(_PESAN_SKEMA)
        for ddl in DDL_SKEMA:
            kon.execute(ddl)
        kon.execute(f"PRAGMA user_version = {VERSI_SKEMA}")


@contextmanager
def buka_tulis(path=None, *, timeout: float = TIMEOUT_DETIK) -> Iterator[sqlite3.Connection]:
    """Koneksi tulis autocommit berskema siap; pakai `transaksi` untuk tulisan atomik.

    Galat SQLite/OS (termasuk yang terjadi di dalam blok pemanggil) menjadi `GalatSurelOrtu`.
    """
    tujuan = path_db(path)
    _periksa_bukan_symlink(tujuan, _PESAN_TULIS)
    dibuat_di_sini = False
    try:
        dibuat_di_sini = _siapkan_berkas(tujuan)
        with closing(sqlite3.connect(str(tujuan), timeout=timeout, isolation_level=None)) as kon:
            kon.execute("PRAGMA secure_delete = ON")  # token yang dibuang tidak tertinggal di halaman bebas
            _pastikan_skema(kon)
            yield kon
    except (OSError, sqlite3.Error) as err:
        raise GalatSurelOrtu(_PESAN_TULIS) from err
    finally:
        if dibuat_di_sini:
            _buang_bila_kosong(tujuan)


@contextmanager
def buka_baca(path=None, *, timeout: float = TIMEOUT_DETIK) -> Iterator[Optional[sqlite3.Connection]]:
    """Koneksi `mode=ro` + `query_only`, atau None bila berkas belum ada / belum berskema."""
    tujuan = path_db(path)
    if not ada_berkas(tujuan):
        yield None
        return
    try:
        with closing(sqlite3.connect(tujuan.resolve().as_uri() + "?mode=ro", uri=True, timeout=timeout)) as kon:
            kon.execute("PRAGMA query_only = ON")
            versi = _versi(kon)
            if versi not in (0, VERSI_SKEMA):
                raise GalatSurelOrtu(_PESAN_SKEMA)
            yield kon if versi == VERSI_SKEMA else None
    except (OSError, sqlite3.Error) as err:
        raise GalatSurelOrtu(_PESAN_BACA) from err

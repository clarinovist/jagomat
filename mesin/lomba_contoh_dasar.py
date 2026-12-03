"""Metadata contoh soal Lomba (P7g-2): DB SQLite TERPISAH, append-only, dibuat lazy 0600.

Pola `guru_jadwal_tetap_dasar`: path dibaca saat dipanggil (env `LOMBA_CONTOH_DB`); berkas 0600 dibuat hanya saat
tulis; baca dari berkas yang belum ada = kosong TANPA membuat berkas. Setiap tulis satu BEGIN IMMEDIATE yang juga
memasang skema (IF NOT EXISTS) dan user_version. Tabel `contoh_berkas` dan `contoh_hapus` tidak bisa diubah/dihapus.
"""
from __future__ import annotations

import datetime
import os
import sqlite3
from pathlib import Path
from typing import Callable, List, Mapping, Optional, Sequence, TypeVar

import lomba_contoh_bentuk as B
import lomba_contoh_skema_peta as SP

IZIN_BERKAS = 0o600
TIMEOUT_KUNCI_DETIK = 5
PESAN_TOLAK_UBAH = B.PESAN_TOLAK_UBAH
KOLOM_BACA = (
    "c.id, c.nama_tampil, c.mime, c.ukuran, c.sha256, c.sumber, c.kelas_sasaran, c.bank_tujuan, "
    "c.format_beda, c.diunggah, c.oleh"
)
KOLOM_FORMAT = "c.format_lomba"
KOLOM_FORMAT_BELUM = "NULL AS format_lomba"  # DB baca-saja yang belum pernah ditulis sejak kolom ini ada
NAMA_KOLOM_FORMAT = "format_lomba"
SQL_TAMBAH_FORMAT = (
    "ALTER TABLE contoh_berkas ADD COLUMN format_lomba TEXT "
    f"CHECK (format_lomba IS NULL OR length(format_lomba) BETWEEN 1 AND {B.MAKS_FORMAT_LOMBA})"
)
SQL_SIMPAN = (
    "INSERT INTO contoh_berkas(id, nama_tampil, mime, ukuran, sha256, sumber, kelas_sasaran, bank_tujuan, "
    "format_beda, format_lomba, diunggah, oleh) VALUES (:id, :nama_tampil, :mime, :ukuran, :sha256, :sumber, "
    ":kelas_sasaran, :bank_tujuan, :format_beda, :format_lomba, :diunggah, :oleh)"
)
SQL_DAFTAR = (
    "SELECT {kolom} FROM contoh_berkas c LEFT JOIN contoh_hapus h ON h.berkas_id = c.id "
    "WHERE h.berkas_id IS NULL ORDER BY c.diunggah DESC, c.id"
)
SQL_AMBIL = (
    "SELECT {kolom} FROM contoh_berkas c LEFT JOIN contoh_hapus h ON h.berkas_id = c.id "
    "WHERE c.id = ? AND h.berkas_id IS NULL"
)
SQL_ADA_AKTIF = "SELECT 1 FROM contoh_berkas c LEFT JOIN contoh_hapus h ON h.berkas_id = c.id WHERE c.id = ? AND h.berkas_id IS NULL"
SQL_SHA_ADA = (
    "SELECT 1 FROM contoh_berkas c LEFT JOIN contoh_hapus h ON h.berkas_id = c.id "
    "WHERE c.sha256 = ? AND h.berkas_id IS NULL"
)
SQL_SIMPAN_DRAF = "INSERT INTO bank_draf(id, nama, dibuat, oleh) VALUES (:id, :nama, :dibuat, :oleh)"
SQL_DAFTAR_DRAF = "SELECT id, nama, dibuat, oleh FROM bank_draf ORDER BY dibuat, id"
SQL_AMBIL_DRAF = "SELECT id, nama, dibuat, oleh FROM bank_draf WHERE id = ?"
SQL_TANDAI_HAPUS = "INSERT INTO contoh_hapus(berkas_id, dihapus, oleh, alasan) VALUES (?, ?, ?, ?)"
_TOLAK = f"BEGIN SELECT RAISE(ABORT, '{PESAN_TOLAK_UBAH}'); END"
_SKEMA_CONTOH = (
    """CREATE TABLE IF NOT EXISTS contoh_berkas(
        id TEXT PRIMARY KEY CHECK (length(id) = 32 AND id NOT GLOB '*[^0-9a-f]*'),
        nama_tampil TEXT NOT NULL CHECK (length(nama_tampil) BETWEEN 1 AND 100),
        mime TEXT NOT NULL CHECK (mime IN ('application/pdf', 'image/png', 'image/jpeg')),
        ukuran INTEGER NOT NULL CHECK (ukuran BETWEEN 1 AND 20971520),
        sha256 TEXT NOT NULL CHECK (length(sha256) = 64),
        sumber TEXT NOT NULL CHECK (length(sumber) BETWEEN 1 AND 80),
        kelas_sasaran TEXT NOT NULL CHECK (kelas_sasaran IN ('3-4', '5-6')),
        bank_tujuan TEXT NOT NULL CHECK (length(bank_tujuan) BETWEEN 1 AND 64),
        format_beda INTEGER NOT NULL CHECK (format_beda IN (0, 1)),
        diunggah TEXT NOT NULL,
        oleh TEXT NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64))""",
    """CREATE TABLE IF NOT EXISTS contoh_hapus(
        berkas_id TEXT PRIMARY KEY REFERENCES contoh_berkas(id),
        dihapus TEXT NOT NULL,
        oleh TEXT NOT NULL CHECK (length(oleh) BETWEEN 1 AND 64),
        alasan TEXT NOT NULL CHECK (alasan IN ('admin', 'retensi')))""",
    "CREATE INDEX IF NOT EXISTS contoh_berkas_sha ON contoh_berkas(sha256)",
    f"CREATE TRIGGER IF NOT EXISTS contoh_berkas_tolak_ubah BEFORE UPDATE ON contoh_berkas {_TOLAK}",
    f"CREATE TRIGGER IF NOT EXISTS contoh_berkas_tolak_hapus BEFORE DELETE ON contoh_berkas {_TOLAK}",
    f"CREATE TRIGGER IF NOT EXISTS contoh_hapus_tolak_ubah BEFORE UPDATE ON contoh_hapus {_TOLAK}",
    f"CREATE TRIGGER IF NOT EXISTS contoh_hapus_tolak_hapus BEFORE DELETE ON contoh_hapus {_TOLAK}",
)
SKEMA = _SKEMA_CONTOH + SP.SKEMA_PETA
T = TypeVar("T")


class NamaDrafDipakai(ValueError):
    """Nama bank draf dipakai bank draf lain (dibandingkan tanpa huruf besar-kecil); tidak ada yang ditulis."""


class SudahAda(Exception):
    """Sidik SHA-256 sama dengan berkas yang masih aktif; tidak ada baris yang ditulis."""


class SkemaTidakCocok(sqlite3.DatabaseError):
    """Berkas DB berversi lain (mis. v1 dengan sidik UNIQUE): tulis ditolak, tidak dimigrasi diam-diam."""


def _versi(kon: sqlite3.Connection) -> int:
    return kon.execute("PRAGMA user_version").fetchone()[0]


def berkas_db() -> Path:
    return Path(os.environ.get(B.ENV_DB, B.BERKAS_BAWAAN))


def iso_dari_detik(detik: int) -> str:
    return datetime.datetime.fromtimestamp(detik, datetime.timezone.utc).isoformat(timespec="seconds")


def _buka_baca() -> Optional[sqlite3.Connection]:
    lokasi = berkas_db()
    if not lokasi.exists():
        return None
    kon = sqlite3.connect(lokasi.resolve().as_uri() + "?mode=ro", uri=True, timeout=TIMEOUT_KUNCI_DETIK)
    kon.row_factory = sqlite3.Row
    return kon


def _buka_tulis() -> sqlite3.Connection:
    lokasi = berkas_db()
    if not lokasi.exists():
        lokasi.parent.mkdir(parents=True, exist_ok=True)
        os.close(os.open(lokasi, os.O_WRONLY | os.O_CREAT, IZIN_BERKAS))
    kon = sqlite3.connect(lokasi, isolation_level=None, timeout=TIMEOUT_KUNCI_DETIK)
    kon.row_factory = sqlite3.Row
    kon.execute("PRAGMA foreign_keys = ON")
    return kon


def _punya_kolom(kon: sqlite3.Connection, nama: str) -> bool:
    return any(baris[1] == nama for baris in kon.execute("PRAGMA table_info(contoh_berkas)"))


def _pastikan_kolom_format(kon: sqlite3.Connection) -> None:
    """Tambah kolom format_lomba bila belum ada (ADD COLUMN aditif); aman diulang pada setiap tulis."""
    if not _punya_kolom(kon, NAMA_KOLOM_FORMAT):
        kon.execute(SQL_TAMBAH_FORMAT)


def _kolom_baca(kon: sqlite3.Connection) -> str:
    """Daftar kolom baca berkas; DB baca-saja tanpa kolom format_lomba dibaca sebagai NULL (tanpa menulis)."""
    akhir = KOLOM_FORMAT if _punya_kolom(kon, NAMA_KOLOM_FORMAT) else KOLOM_FORMAT_BELUM
    return KOLOM_BACA + ", " + akhir


def _pasang_skema(kon: sqlite3.Connection) -> None:
    for pernyataan in SKEMA:
        kon.execute(pernyataan)
    _pastikan_kolom_format(kon)
    kon.execute(f"PRAGMA user_version = {B.VERSI_SKEMA}")


def _transaksi(fungsi: Callable[[sqlite3.Connection], T]) -> T:
    kon = _buka_tulis()
    try:
        kon.execute("BEGIN IMMEDIATE")
        try:
            if _versi(kon) not in B.VERSI_TULIS_DITERIMA:
                raise SkemaTidakCocok("versi skema contoh lomba tidak dikenal")
            _pasang_skema(kon)
            hasil = fungsi(kon)
            kon.execute("COMMIT")
        except BaseException:
            if kon.in_transaction:
                kon.execute("ROLLBACK")
            raise
        return hasil
    finally:
        kon.close()


def _baca(fungsi: Callable[[sqlite3.Connection], T], bawaan: T, versi_min: int = B.VERSI_BERKAS_MIN) -> T:
    """Baca ro; berkas tidak ada, kosong, atau versinya di luar `versi_min..VERSI_SKEMA` = `bawaan`."""
    kon = _buka_baca()
    if kon is None:
        return bawaan
    try:
        if not versi_min <= _versi(kon) <= B.VERSI_SKEMA:  # kosong/skema belum terpasang/versi lain = belum ada data
            return bawaan
        return fungsi(kon)
    finally:
        kon.close()


def sha_ada(daftar_sha: Sequence[str]) -> set:
    """Himpunan sidik berkas AKTIF (belum dihapus) di antara `daftar_sha`."""
    daftar = list(daftar_sha)
    if not daftar:
        return set()
    tanda = ",".join("?" * len(daftar))
    sql = (f"SELECT c.sha256 FROM contoh_berkas c LEFT JOIN contoh_hapus h ON h.berkas_id = c.id "
           f"WHERE c.sha256 IN ({tanda}) AND h.berkas_id IS NULL")
    return _baca(lambda kon: {baris[0] for baris in kon.execute(sql, daftar)}, set())


def simpan_banyak(baris: Sequence[Mapping], draf_baru: Optional[Mapping] = None) -> None:
    """Simpan semua baris (dan bank draf baru bila ada) dalam SATU transaksi; sidik ada = SudahAda tanpa menulis apa pun."""
    def tulis(kon: sqlite3.Connection) -> None:
        for satu in baris:
            if kon.execute(SQL_SHA_ADA, (satu["sha256"],)).fetchone() is not None:
                raise SudahAda()
        if draf_baru is not None:
            _pastikan_nama_draf_bebas(kon, draf_baru["nama"])
            kon.execute(SQL_SIMPAN_DRAF, dict(draf_baru))
        kon.executemany(SQL_SIMPAN, [dict(satu) for satu in baris])
    _transaksi(tulis)


def _pastikan_nama_draf_bebas(kon: sqlite3.Connection, nama: str) -> None:
    kunci = nama.strip().casefold()
    for (lama,) in kon.execute("SELECT nama FROM bank_draf"):
        if lama.strip().casefold() == kunci:
            raise NamaDrafDipakai()


def daftar_draf() -> List[dict]:
    """Bank draf (tidak pernah dihapus), tertua dulu."""
    return _baca(lambda kon: [dict(baris) for baris in kon.execute(SQL_DAFTAR_DRAF)], [], versi_min=B.VERSI_SKEMA)


def ambil_draf(draf_id: str) -> Optional[dict]:
    """Satu bank draf; None bila tidak ada atau DB belum berisi."""
    return _baca(lambda kon: _satu(kon.execute(SQL_AMBIL_DRAF, (draf_id,))), None, versi_min=B.VERSI_SKEMA)


def berkas_aktif_dalam(kon: sqlite3.Connection) -> List[dict]:
    """Berkas yang belum dihapus dalam koneksi yang sudah dibuka (dipakai sapuan retensi dalam satu potret)."""
    return [dict(baris) for baris in kon.execute(SQL_DAFTAR.format(kolom=_kolom_baca(kon)))]


def daftar() -> List[dict]:
    """Berkas yang belum dihapus, terbaru dulu."""
    return _baca(berkas_aktif_dalam, [])


def ambil(berkas_id: str) -> Optional[dict]:
    """Satu berkas yang belum dihapus; None bila tidak ada atau sudah dihapus."""
    return _baca(lambda kon: _satu(kon.execute(SQL_AMBIL.format(kolom=_kolom_baca(kon)), (berkas_id,))), None)


def _satu(kursor) -> Optional[dict]:
    baris = kursor.fetchone()
    return None if baris is None else dict(baris)


def tandai_hapus(berkas_id: str, oleh: str, alasan: str, kini: int) -> bool:
    """Catat penghapusan (append-only). False bila berkas tidak ada atau sudah dihapus."""
    def tulis(kon: sqlite3.Connection) -> bool:
        if kon.execute(SQL_ADA_AKTIF, (berkas_id,)).fetchone() is None:
            return False
        kon.execute(SQL_TANDAI_HAPUS, (berkas_id, iso_dari_detik(kini), oleh, alasan))
        return True
    return _transaksi(tulis)

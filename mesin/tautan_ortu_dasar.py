"""Penyimpanan tautan orang tua per anak: DB SQLite SENDIRI, hanya handle dan metadata (tanpa token mentah).

Satu tautan aktif per anak, dijaga indeks unik parsial. Putar = cabut baris aktif lalu sisipkan baris baru dengan
versi naik, dalam satu transaksi `BEGIN IMMEDIATE`. Baris tidak pernah dihapus; trigger hanya mengizinkan pencabutan
sekali (NULL ke nilai) dan menolak perubahan kolom lain. Pembacaan tidak pernah membuat berkas; penulisan membuat
berkas dengan izin 0600. Tujuan DB: argumen `path`, lalu env `TAUTAN_ORTU_DB`, lalu bawaan (dibaca tiap panggilan).
Kunci server dibaca lewat `tautan_ortu_token`; tanpa kunci sah, fungsi ini melempar `KunciTidakAda` sebelum
menyentuh berkas.
"""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional

import tautan_ortu_token as tok
from tautan_ortu_bentuk import NAMA_BERKAS, VERSI_SKEMA

ENV_DB = "TAUTAN_ORTU_DB"
BERKAS_BAWAAN = "/data/" + NAMA_BERKAS
IZIN_BERKAS = 0o600
TIMEOUT_DETIK = 5.0
FORMAT_WAKTU = "%Y-%m-%dT%H:%M:%S"
MAKS_PENCATAT = 64
_POLA_WAKTU = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")
_SQL_WAKTU = "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]'"
_SQL_PENCATAT = "length({kolom}) BETWEEN 1 AND 64"

# Setiap pernyataan dijalankan terpisah di dalam transaksi (executescript akan mengakhiri transaksi).
PERNYATAAN_SKEMA = (
    "CREATE TABLE IF NOT EXISTS tautan_ortu ("
    " id INTEGER PRIMARY KEY AUTOINCREMENT,"
    " siswa_id INTEGER NOT NULL CHECK(siswa_id >= 1),"
    " versi INTEGER NOT NULL CHECK(versi >= 1),"
    " handle TEXT NOT NULL UNIQUE CHECK(length(handle) = 32 AND handle NOT GLOB '*[^0-9a-f]*'),"
    f" dibuat TEXT NOT NULL CHECK(dibuat GLOB {_SQL_WAKTU}),"
    f" dibuat_oleh TEXT NOT NULL CHECK({_SQL_PENCATAT.format(kolom='dibuat_oleh')}),"
    f" dicabut TEXT CHECK(dicabut IS NULL OR dicabut GLOB {_SQL_WAKTU}),"
    f" dicabut_oleh TEXT CHECK(dicabut_oleh IS NULL OR {_SQL_PENCATAT.format(kolom='dicabut_oleh')}),"
    " UNIQUE(siswa_id, versi),"
    " CHECK((dicabut IS NULL) = (dicabut_oleh IS NULL)))",
    "CREATE UNIQUE INDEX IF NOT EXISTS tautan_ortu_aktif ON tautan_ortu(siswa_id) WHERE dicabut IS NULL",
    "CREATE TRIGGER IF NOT EXISTS tautan_ortu_tolak_hapus BEFORE DELETE ON tautan_ortu"
    " BEGIN SELECT RAISE(ABORT, 'tautan orang tua tidak boleh dihapus'); END",
    "CREATE TRIGGER IF NOT EXISTS tautan_ortu_tolak_ubah BEFORE UPDATE ON tautan_ortu"
    " WHEN OLD.dicabut IS NOT NULL OR NEW.dicabut IS NULL"
    " OR NEW.siswa_id IS NOT OLD.siswa_id OR NEW.versi IS NOT OLD.versi"
    " OR NEW.handle IS NOT OLD.handle OR NEW.dibuat IS NOT OLD.dibuat"
    " OR NEW.dibuat_oleh IS NOT OLD.dibuat_oleh"
    " BEGIN SELECT RAISE(ABORT, 'tautan orang tua hanya boleh dicabut sekali'); END",
)


def _path(path=None) -> Path:
    """Tujuan DB: argumen, lalu env (dibaca saat dipanggil), lalu bawaan."""
    if path is not None:
        return Path(path)
    return Path(os.environ.get(ENV_DB, BERKAS_BAWAAN))


def _periksa_siswa(siswa_id) -> None:
    if type(siswa_id) is not int or siswa_id < 1:
        raise ValueError("ID siswa tautan tidak sah.")


def _periksa_pencatat(oleh) -> None:
    if type(oleh) is not str or not 1 <= len(oleh) <= MAKS_PENCATAT:
        raise ValueError("Pencatat tautan tidak sah.")


def _waktu_sekarang(kini) -> str:
    if kini is None:
        return datetime.now(timezone.utc).strftime(FORMAT_WAKTU)
    if type(kini) is not str or _POLA_WAKTU.fullmatch(kini) is None:
        raise ValueError("Waktu tautan tidak sah.")
    return kini


def _siapkan_berkas(berkas: Path) -> None:
    """Buat berkas kosong dengan izin privat bila belum ada; tidak membuat direktori."""
    if berkas.exists():
        return
    try:
        fd = os.open(str(berkas), os.O_CREAT | os.O_EXCL | os.O_WRONLY, IZIN_BERKAS)
    except FileExistsError:
        return
    os.close(fd)


def _versi_skema(kon: sqlite3.Connection) -> int:
    return kon.execute("PRAGMA user_version").fetchone()[0]


def _pastikan_skema(kon: sqlite3.Connection) -> None:
    """Buat tabel dan trigger bila DB masih versi 0; versi lain selain VERSI_SKEMA ditolak."""
    versi = _versi_skema(kon)
    if versi == VERSI_SKEMA:
        return
    if versi != 0:
        raise sqlite3.DatabaseError("skema tautan orang tua tidak dikenali")
    for pernyataan in PERNYATAAN_SKEMA:
        kon.execute(pernyataan)
    kon.execute(f"PRAGMA user_version = {VERSI_SKEMA}")


@contextmanager
def _transaksi(path=None) -> Iterator[sqlite3.Connection]:
    """Transaksi tulis `BEGIN IMMEDIATE`: commit bila selesai, rollback bila galat."""
    berkas = _path(path)
    _siapkan_berkas(berkas)
    kon = sqlite3.connect(str(berkas), timeout=TIMEOUT_DETIK, isolation_level=None)
    kon.row_factory = sqlite3.Row
    try:
        kon.execute("BEGIN IMMEDIATE")
        try:
            _pastikan_skema(kon)
            yield kon
        except BaseException:
            kon.execute("ROLLBACK")
            raise
        kon.execute("COMMIT")
    finally:
        kon.close()


def _buka_baca(path=None) -> Optional[sqlite3.Connection]:
    """Koneksi baca-saja, atau None bila berkas belum ada atau skemanya bukan versi ini. Tidak pernah membuat berkas."""
    berkas = _path(path)
    if not berkas.exists():
        return None
    kon = sqlite3.connect(berkas.resolve().as_uri() + "?mode=ro", uri=True, timeout=TIMEOUT_DETIK)
    kon.row_factory = sqlite3.Row
    if _versi_skema(kon) != VERSI_SKEMA:
        kon.close()
        return None
    return kon


def _baris_aktif(kon: sqlite3.Connection, siswa_id: int):
    return kon.execute(
        "SELECT handle FROM tautan_ortu WHERE siswa_id = ? AND dicabut IS NULL", (siswa_id,),
    ).fetchone()


def _sisipkan(kon: sqlite3.Connection, siswa_id: int, oleh: str, kini: str) -> str:
    versi = kon.execute(
        "SELECT COALESCE(MAX(versi), 0) + 1 FROM tautan_ortu WHERE siswa_id = ?", (siswa_id,),
    ).fetchone()[0]
    handle = tok.handle_baru()
    kon.execute(
        "INSERT INTO tautan_ortu (siswa_id, versi, handle, dibuat, dibuat_oleh) VALUES (?, ?, ?, ?, ?)",
        (siswa_id, versi, handle, kini, oleh),
    )
    return handle


def _cabut(kon: sqlite3.Connection, siswa_id: int, oleh: str, kini: str) -> None:
    kon.execute(
        "UPDATE tautan_ortu SET dicabut = ?, dicabut_oleh = ? WHERE siswa_id = ? AND dicabut IS NULL",
        (kini, oleh, siswa_id),
    )


def pastikan_tautan(siswa_id: int, oleh: str, *, path=None, kini: Optional[str] = None) -> str:
    """Token tautan aktif anak ini; bila belum ada, buat yang pertama. Tidak pernah memutar tautan yang ada."""
    _periksa_siswa(siswa_id)
    _periksa_pencatat(oleh)
    kunci = tok.kunci_server()
    waktu = _waktu_sekarang(kini)
    with _transaksi(path) as kon:
        baris = _baris_aktif(kon, siswa_id)
        handle = baris["handle"] if baris is not None else _sisipkan(kon, siswa_id, oleh, waktu)
    return tok.bentuk_token(kunci, handle)


def putar_tautan(siswa_id: int, oleh: str, *, path=None, kini: Optional[str] = None) -> str:
    """Cabut tautan aktif (bila ada) lalu buat tautan baru dengan versi naik, dalam satu transaksi."""
    _periksa_siswa(siswa_id)
    _periksa_pencatat(oleh)
    kunci = tok.kunci_server()
    waktu = _waktu_sekarang(kini)
    with _transaksi(path) as kon:
        _cabut(kon, siswa_id, oleh, waktu)
        handle = _sisipkan(kon, siswa_id, oleh, waktu)
    return tok.bentuk_token(kunci, handle)


def tautan_aktif(siswa_id: int, *, path=None) -> Optional[str]:
    """Token tautan aktif yang dibentuk ulang dari handle tersimpan, atau None bila belum ada."""
    _periksa_siswa(siswa_id)
    kunci = tok.kunci_server()
    kon = _buka_baca(path)
    if kon is None:
        return None
    with closing(kon):
        baris = _baris_aktif(kon, siswa_id)
    return None if baris is None else tok.bentuk_token(kunci, baris["handle"])


def tautan_aktif_banyak(siswa_ids, *, path=None) -> dict:
    """{siswa_id: dibuat} tautan aktif beberapa anak sekaligus (baca-saja, tanpa kunci server).

    Dipakai admin untuk status tautan di daftar anak. Berkas belum ada atau versi skema lain = {}. Tidak
    pernah membuat berkas dan tidak pernah membentuk token.
    """
    ids = sorted({i for i in siswa_ids if type(i) is int and i >= 1})
    if not ids:
        return {}
    kon = _buka_baca(path)
    if kon is None:
        return {}
    hasil = {}
    with closing(kon):
        for awal in range(0, len(ids), 500):
            potong = ids[awal:awal + 500]
            for baris in kon.execute(
                "SELECT siswa_id, dibuat FROM tautan_ortu WHERE dicabut IS NULL AND siswa_id IN (%s)"
                % ",".join("?" * len(potong)), potong,
            ):
                hasil[int(baris["siswa_id"])] = str(baris["dibuat"])
    return hasil


def mac_token_sah(token) -> bool:
    """True bila bentuk dan MAC token benar. Tidak menyentuh basis data; melempar `KunciTidakAda` bila kunci tak ada."""
    pecah = tok.pecah_token(token)
    if pecah is None:
        return False
    handle, mac = pecah
    return tok.mac_sah(tok.kunci_server(), handle, mac)


def siswa_dari_token(token, *, path=None) -> Optional[int]:
    """Anak pemilik tautan aktif untuk token ini, atau None. MAC diperiksa sebelum akses basis data."""
    if not mac_token_sah(token):
        return None
    handle, _ = tok.pecah_token(token)
    kon = _buka_baca(path)
    if kon is None:
        return None
    with closing(kon):
        baris = kon.execute(
            "SELECT siswa_id FROM tautan_ortu WHERE handle = ? AND dicabut IS NULL", (handle,),
        ).fetchone()
    return None if baris is None else int(baris["siswa_id"])

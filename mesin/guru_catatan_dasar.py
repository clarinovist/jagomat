"""Penyimpanan catatan sesi guru dan tautan tugas per pertemuan: DB SQLite terpisah, append-only.

Isi catatan (teks bebas guru) disimpan mentah di DB privat (0600); escape HTML dilakukan saat tampil. Baris dibentuk
dan divalidasi dulu (`bentuk_baris`, tanpa I/O), lalu ditulis dalam satu transaksi (`catat`). Pembaca tidak pernah
membuat berkas. Versi terbaru per (pertemuan, anak) yang menang; halaman orang tua hanya membaca versi `terkirim`.
"""

from __future__ import annotations

import logging
import os
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple, TypeVar

import auth
import guru_catatan_aturan as aturan
import guru_pertemuan_aturan as pertemuan
from guru_catatan_bentuk import MAKS_KOMENTAR_TINJAU, NAMA_BERKAS, TABEL_SKEMA, VERSI_SKEMA

_log = logging.getLogger(__name__)

ENV_DB = "GURU_CATATAN_DB"
BERKAS_BAWAAN = "/data/" + NAMA_BERKAS
IZIN_BERKAS = 0o600
TIMEOUT_DETIK = 5.0
TIMEOUT_KUNCI_UJI_DETIK = 0.0
SISWA_ID_MIN = 1
PESAN_TOLAK_UBAH = "hanya boleh ditambah"
_PESAN_TULIS = "Catatan sesi guru tidak bisa ditulis."
_PESAN_BACA = "Catatan sesi guru tidak bisa dibaca."
_PESAN_SKEMA = "Skema catatan sesi guru tidak dikenali."

# Potongan SQL CHECK. Pola yang sama dengan guru_pertemuan_dasar (tidak di-import: modul ini mandiri).
_HEX = "NOT GLOB '*[^0-9a-f]*'"
_WAKTU = "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]'"
_CEK_KUNCI = (
    "length(kunci)=38 AND substr(kunci,1,4) IN ('klp_','kor_') AND substr(kunci,5,32) " + _HEX
    + " AND substr(kunci,37,1)=':' AND substr(kunci,38) GLOB '[1-8]'"
)
_CEK_KUNCI_REF = _CEK_KUNCI.replace("kunci", "pertemuan_ref")
_CEK_GURU = "length(guru_akun)=37 AND substr(guru_akun,1,5)='akun_' AND substr(guru_akun,6) " + _HEX
_MAKS_MATERI_SQL = 1000

_DDL_CATATAN = (
    "CREATE TABLE catatan_sesi (\n"
    "  id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "  pertemuan_ref TEXT NOT NULL CHECK({kunci}),\n"
    "  mulai TEXT NOT NULL CHECK(mulai GLOB {waktu}),\n"
    "  pertemuan_ke INTEGER NOT NULL CHECK(pertemuan_ke BETWEEN 1 AND 8),\n"
    "  siswa_id INTEGER NOT NULL CHECK(siswa_id>=1),\n"
    "  guru_akun TEXT NOT NULL CHECK({guru}),\n"
    "  materi TEXT NOT NULL CHECK(length(materi) BETWEEN 2 AND {materi_maks}),\n"
    "  catatan_anak_ortu TEXT NOT NULL CHECK(length(catatan_anak_ortu) <= {catatan_maks}),\n"
    "  catatan_kelompok TEXT NULL CHECK(catatan_kelompok IS NULL OR length(catatan_kelompok) <= {catatan_maks}),\n"
    "  status TEXT NOT NULL CHECK(status IN ('draf','terkirim')),\n"
    "  dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu}),\n"
    "  CHECK(status='draf' OR length(catatan_anak_ortu)>=1)\n"
    ")"
).format(kunci=_CEK_KUNCI_REF, waktu=_WAKTU, guru=_CEK_GURU, materi_maks=_MAKS_MATERI_SQL,
         catatan_maks=aturan.MAKS_CATATAN)

_DDL_TUGAS = (
    "CREATE TABLE tugas_pertemuan (\n"
    "  id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "  sesi_id INTEGER NOT NULL UNIQUE CHECK(sesi_id>=1),\n"
    "  pertemuan_ref TEXT NOT NULL CHECK({kunci}),\n"
    "  mulai TEXT NOT NULL CHECK(mulai GLOB {waktu}),\n"
    "  pertemuan_ke INTEGER NOT NULL CHECK(pertemuan_ke BETWEEN 1 AND 8),\n"
    "  siswa_id INTEGER NOT NULL CHECK(siswa_id>=1),\n"
    "  tenggat TEXT NULL CHECK(tenggat IS NULL OR tenggat GLOB {waktu}),\n"
    "  dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu}),\n"
    "  UNIQUE(pertemuan_ref, mulai, siswa_id)\n"
    ")"
).format(kunci=_CEK_KUNCI_REF, waktu=_WAKTU)

_DDL_INDEKS = (
    "CREATE INDEX idx_catatan_sesi_siswa ON catatan_sesi(siswa_id, status, mulai, id)",
    "CREATE INDEX idx_catatan_sesi_ref ON catatan_sesi(pertemuan_ref, mulai, siswa_id, id)",
)

# Tabel tambahan (D2a, antrean periksa): aditif, IF NOT EXISTS, tanpa menaikkan user_version dan tanpa mengubah
# TABEL_SKEMA backup. Hanya dipasang oleh penulisan tinjauan (`pasang_tambahan`), jadi tulis catatan dan tautan
# tidak mengubah bentuk berkas. Berkas lama tanpa tabel ini tetap sah; pembaca memeriksa `ada_tabel` dulu.
# APPEND-ONLY: grup yang sudah dirilis jangan diedit (pola `jadwal_private_dasar.DDL_TAMBAHAN`).
_CEK_SOAL_TINJAU = "soal_ke BETWEEN 0 AND 60"
_DDL_TINJAUAN = (
    "CREATE TABLE IF NOT EXISTS tinjauan_tugas (\n"
    "  id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "  sesi_id INTEGER NOT NULL CHECK(sesi_id>=1),\n"
    "  siswa_id INTEGER NOT NULL CHECK(siswa_id>=1),\n"
    "  guru_akun TEXT NOT NULL CHECK({guru}),\n"
    "  soal_ke INTEGER NOT NULL CHECK({soal} AND (soal_ke>=1 OR (bahas_di_kelas=1 AND komentar=''))),\n"
    "  bahas_di_kelas INTEGER NOT NULL CHECK(bahas_di_kelas IN (0,1)),\n"
    "  komentar TEXT NOT NULL CHECK(length(komentar) <= {komentar_maks}),\n"
    "  dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu})\n"
    ")"
).format(guru=_CEK_GURU, soal=_CEK_SOAL_TINJAU, komentar_maks=MAKS_KOMENTAR_TINJAU, waktu=_WAKTU)
_DDL_TINJAUAN_INDEKS = (
    "CREATE INDEX IF NOT EXISTS idx_tinjauan_tugas_sesi ON tinjauan_tugas(sesi_id, soal_ke, id)",
)
_DDL_TINJAUAN_TOLAK = tuple(
    f"CREATE TRIGGER IF NOT EXISTS tinjauan_tugas_tolak_{kata} BEFORE {aksi} ON tinjauan_tugas "
    f"BEGIN SELECT RAISE(ABORT, '{PESAN_TOLAK_UBAH}'); END"
    for kata, aksi in (("ubah", "UPDATE"), ("hapus", "DELETE"))
)
NAMA_TABEL_TINJAUAN = "tinjauan_tugas"
DDL_TAMBAHAN = ((_DDL_TINJAUAN,) + _DDL_TINJAUAN_INDEKS + _DDL_TINJAUAN_TOLAK,)


def pasang_tambahan(kon) -> None:
    """Pasang `DDL_TAMBAHAN` (IF NOT EXISTS) di dalam transaksi tulis yang sudah berjalan."""
    for kelompok in DDL_TAMBAHAN:
        for ddl in kelompok:
            kon.execute(ddl)


def ada_tabel(kon, nama: str) -> bool:
    """Tabel ada di berkas ini? Berkas lama belum punya tabel tambahan sampai penulisan pertamanya."""
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nama,)).fetchone() is not None


T = TypeVar("T")


class GalatCatatanSesi(RuntimeError):
    """Catatan sesi tidak bisa dibaca atau ditulis; pesan tanpa data privat dan tanpa path berkas."""


def _ddl_tolak(tabel: str, kata: str, aksi: str) -> str:
    return (
        f"CREATE TRIGGER {tabel}_tolak_{kata} BEFORE {aksi} ON {tabel} "
        f"BEGIN SELECT RAISE(ABORT, '{PESAN_TOLAK_UBAH}'); END"
    )


_DDL_TRIGGER = tuple(
    _ddl_tolak(tabel, kata, aksi)
    for tabel in TABEL_SKEMA
    for kata, aksi in (("ubah", "UPDATE"), ("hapus", "DELETE"))
)
DDL_SKEMA = (_DDL_CATATAN, _DDL_TUGAS) + _DDL_INDEKS + _DDL_TRIGGER


@dataclass(frozen=True)
class Baris:
    """Satu baris catatan sesi untuk satu anak; sudah tervalidasi oleh `bentuk_baris`."""

    pertemuan_ref: str
    mulai: str
    pertemuan_ke: int
    siswa_id: int
    guru_akun: str
    materi_json: str
    catatan_anak_ortu: str
    catatan_kelompok: Optional[str]
    status: str
    dibuat: str


# --- validasi (tanpa I/O) ---------------------------------------------------------------

def _periksa_pertemuan(pertemuan_ref, mulai, pertemuan_ke, guru_akun, dibuat) -> None:
    if not pertemuan.kunci_sah(pertemuan_ref):
        raise ValueError("Kunci pertemuan tidak sah.")
    if not pertemuan.waktu_sah(mulai):
        raise ValueError("Waktu mulai pertemuan tidak sah.")
    if type(pertemuan_ke) is not int or not pertemuan.PERTEMUAN_KE_MIN <= pertemuan_ke <= pertemuan.PERTEMUAN_KE_MAKS:
        raise ValueError("Nomor pertemuan harus 1 sampai 8.")
    if not pertemuan_ref.endswith(f":{pertemuan_ke}"):
        raise ValueError("Nomor pertemuan tidak cocok dengan kunci.")
    if not auth.id_akun_sah(guru_akun):
        raise ValueError("ID akun guru tidak sah.")
    if not pertemuan.waktu_sah(dibuat):
        raise ValueError("Waktu pencatatan tidak sah.")


def _periksa_siswa(siswa_id) -> None:
    if type(siswa_id) is not int or siswa_id < SISWA_ID_MIN:
        raise ValueError("ID siswa tidak sah.")


def _teks_per_anak(catatan_anak_ortu: Mapping) -> Dict[int, str]:
    if not isinstance(catatan_anak_ortu, Mapping) or not catatan_anak_ortu:
        raise ValueError("Catatan per anak harus pemetaan dan tidak boleh kosong.")
    hasil = {}
    for siswa_id, teks in catatan_anak_ortu.items():
        _periksa_siswa(siswa_id)
        hasil[siswa_id] = aturan.normalisasi_teks(teks, aturan.MAKS_CATATAN)
    return hasil


def bentuk_baris(*, pertemuan_ref, mulai, pertemuan_ke, guru_akun, materi, catatan_anak_ortu: Mapping,
                 catatan_kelompok, status, dibuat) -> Tuple[Baris, ...]:
    """Baris tervalidasi untuk tiap anak, urut id anak. Tanpa I/O: galat terjadi sebelum berkas disentuh."""
    _periksa_pertemuan(pertemuan_ref, mulai, pertemuan_ke, guru_akun, dibuat)
    if not aturan.status_sah(status):
        raise ValueError("Status catatan tidak sah.")
    materi_bersih = aturan.periksa_materi(materi)
    teks_anak = _teks_per_anak(catatan_anak_ortu)
    kelompok = None if catatan_kelompok is None else aturan.normalisasi_teks(catatan_kelompok, aturan.MAKS_CATATAN)
    if status == aturan.STATUS_TERKIRIM:
        aturan.periksa_siap_kirim(materi_bersih, teks_anak.values(), kelompok)
    materi_json = aturan.materi_ke_json(materi_bersih)
    return tuple(
        Baris(pertemuan_ref, mulai, pertemuan_ke, siswa_id, guru_akun, materi_json, teks, kelompok, status, dibuat)
        for siswa_id, teks in sorted(teks_anak.items())
    )


# --- berkas dan skema -------------------------------------------------------------------

def _path_db(path) -> Path:
    """Tujuan DB: argumen, lalu env (dibaca saat dipanggil), lalu bawaan."""
    if path is not None:
        return Path(path)
    return Path(os.environ.get(ENV_DB, BERKAS_BAWAAN))


def _versi(kon) -> int:
    return kon.execute("PRAGMA user_version").fetchone()[0]


def _pastikan_skema(kon) -> None:
    """Buat tabel, indeks, dan trigger bila DB masih versi 0; versi lain selain VERSI_SKEMA ditolak."""
    versi = _versi(kon)
    if versi == VERSI_SKEMA:
        return
    if versi != 0:
        raise GalatCatatanSesi(_PESAN_SKEMA)
    for ddl in DDL_SKEMA:
        kon.execute(ddl)
    kon.execute(f"PRAGMA user_version = {VERSI_SKEMA}")


def _siapkan_berkas(tujuan: Path) -> bool:
    """Berkas baru dibuat 0600 sebelum SQLite membukanya. True bila dibuat di sini; yang sudah ada tidak diubah."""
    try:
        os.close(os.open(tujuan, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), IZIN_BERKAS))
    except FileExistsError:
        return False
    return True


def _bisa_dibuang(tujuan: Path) -> bool:
    """True bila berkas masih 0 byte dan tak ada penulis lain yang memegangnya. Galat apa pun = jangan buang."""
    try:
        with closing(sqlite3.connect(tujuan.resolve().as_uri() + "?mode=rw", uri=True,
                                     timeout=TIMEOUT_KUNCI_UJI_DETIK)) as kon:
            kon.execute("BEGIN EXCLUSIVE")
            kosong = tujuan.stat().st_size == 0
            kon.execute("ROLLBACK")
    except (OSError, sqlite3.Error):
        _log.warning("berkas catatan sesi kosong tidak diperiksa; dibiarkan")
        return False
    return kosong


def _hapus_bila_kosong(tujuan: Path, dibuat_di_sini: bool) -> None:
    """Bersihkan berkas 0 byte yang baru dibuat bila penulisan pertama gagal; berkas yang berisi tidak disentuh."""
    if not dibuat_di_sini or not _bisa_dibuang(tujuan):
        return
    try:
        tujuan.unlink()
    except OSError:
        _log.warning("berkas catatan sesi kosong tidak bisa dibersihkan")


# --- tulis dan baca (umum, dipakai juga oleh tautan tugas) ------------------------------

def tulis(fungsi: Callable[[sqlite3.Connection], T], *, path=None) -> T:
    """Jalankan `fungsi(kon)` dalam satu transaksi tulis; berkas dan skema dibuat bila belum ada."""
    tujuan = _path_db(path)
    dibuat_di_sini = False
    try:
        dibuat_di_sini = _siapkan_berkas(tujuan)
        with closing(sqlite3.connect(str(tujuan), timeout=TIMEOUT_DETIK)) as kon, kon:
            kon.execute("BEGIN IMMEDIATE")
            _pastikan_skema(kon)
            return fungsi(kon)
    except (OSError, sqlite3.Error) as err:
        raise GalatCatatanSesi(_PESAN_TULIS) from err
    finally:
        _hapus_bila_kosong(tujuan, dibuat_di_sini)


def baca(fungsi: Callable[[sqlite3.Connection], T], kosong: T, *, path=None) -> T:
    """Jalankan `fungsi(kon)` mode ro dan query_only. Berkas tak ada atau versi 0 = `kosong`; versi asing ditolak."""
    tujuan = _path_db(path)
    if not tujuan.exists():
        return kosong
    try:
        with closing(sqlite3.connect(tujuan.resolve().as_uri() + "?mode=ro", uri=True,
                                     timeout=TIMEOUT_DETIK)) as kon:
            kon.execute("PRAGMA query_only = ON")
            versi = _versi(kon)
            if versi == 0:
                return kosong
            if versi != VERSI_SKEMA:
                raise GalatCatatanSesi(_PESAN_SKEMA)
            return fungsi(kon)
    except sqlite3.Error as err:
        raise GalatCatatanSesi(_PESAN_BACA) from err


# --- catat ------------------------------------------------------------------------------

_SQL_TERKINI_BARIS = ("SELECT materi, catatan_anak_ortu, catatan_kelompok, status FROM catatan_sesi "
                      "WHERE pertemuan_ref = ? AND mulai = ? AND siswa_id = ? ORDER BY id DESC LIMIT 1")
_SQL_SISIPKAN = ("INSERT INTO catatan_sesi (pertemuan_ref, mulai, pertemuan_ke, siswa_id, guru_akun, materi, "
                 "catatan_anak_ortu, catatan_kelompok, status, dibuat) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)")


def _sama_dengan_terkini(kon, baris: Baris) -> bool:
    terkini = kon.execute(_SQL_TERKINI_BARIS, (baris.pertemuan_ref, baris.mulai, baris.siswa_id)).fetchone()
    return terkini is not None and tuple(terkini) == (
        baris.materi_json, baris.catatan_anak_ortu, baris.catatan_kelompok, baris.status)


def _sisipkan(kon, baris: Baris) -> None:
    kon.execute(_SQL_SISIPKAN, (baris.pertemuan_ref, baris.mulai, baris.pertemuan_ke, baris.siswa_id,
                                baris.guru_akun, baris.materi_json, baris.catatan_anak_ortu,
                                baris.catatan_kelompok, baris.status, baris.dibuat))


def _tulis_selisih(kon, baris: Sequence[Baris]) -> List[int]:
    """Tulis baris yang beda dari versi terkini. Mengembalikan siswa yang baru punya versi `terkirim`."""
    baru_terkirim = []
    for item in baris:
        if _sama_dengan_terkini(kon, item):
            continue
        _sisipkan(kon, item)
        if item.status == aturan.STATUS_TERKIRIM:
            baru_terkirim.append(item.siswa_id)
    return baru_terkirim


def catat(baris: Sequence[Baris], *, path=None) -> List[int]:
    """Tulis dalam satu transaksi; kirim ulang identik = 0 baris. Mengembalikan siswa yang baru terkirim.

    Daftar itu adalah titik pemicu notifikasi (belum ada pengirim). Daftar kosong tidak menyentuh berkas.
    """
    if not baris:
        return []
    return tulis(lambda kon: _tulis_selisih(kon, baris), path=path)


# --- baca: keadaan terkini (guru) dan terkirim terakhir (orang tua) ---------------------

_SQL_TERKINI_REF = ("SELECT id, siswa_id, materi, catatan_anak_ortu, catatan_kelompok, status, guru_akun, dibuat "
                    "FROM catatan_sesi WHERE pertemuan_ref = ? AND mulai = ? ORDER BY id ASC")
_SQL_TERKIRIM_TERAKHIR = ("SELECT pertemuan_ke, mulai, materi, catatan_anak_ortu, catatan_kelompok "
                          "FROM catatan_sesi WHERE siswa_id = ? AND status = 'terkirim' "
                          "ORDER BY mulai DESC, id DESC LIMIT 1")


def _keadaan(materi: str, catatan: str, kelompok: Optional[str], status: str) -> dict:
    return {"status": status, "materi": aturan.materi_dari_json(materi),
            "catatan_anak_ortu": catatan, "catatan_kelompok": kelompok}


def _terkini(kon, pertemuan_ref: str, mulai: str, minat: set) -> Dict[int, dict]:
    hasil: Dict[int, dict] = {}
    for baris_id, siswa_id, materi, catatan, kelompok, status, guru_akun, dibuat in kon.execute(
            _SQL_TERKINI_REF, (pertemuan_ref, mulai)):
        if siswa_id in minat:
            hasil[siswa_id] = {**_keadaan(materi, catatan, kelompok, status), "id": baris_id,
                               "guru_akun": guru_akun, "dibuat": dibuat}
    return hasil


def terkini_per_siswa(pertemuan_ref: str, mulai: str, siswa_ids: Iterable[int], *, path=None) -> Dict[int, dict]:
    """Versi terkini (draf atau terkirim) per anak untuk satu pertemuan. Tidak membuat berkas."""
    if not pertemuan.kunci_sah(pertemuan_ref) or not pertemuan.waktu_sah(mulai):
        raise ValueError("Kunci atau waktu pertemuan tidak sah.")
    minat = set(siswa_ids)
    if not minat:
        return {}
    return baca(lambda kon: _terkini(kon, pertemuan_ref, mulai, minat), {}, path=path)


def _terkirim_terakhir(kon, siswa_id: int) -> Optional[dict]:
    baris = kon.execute(_SQL_TERKIRIM_TERAKHIR, (siswa_id,)).fetchone()
    if baris is None:
        return None
    ke, mulai, materi, catatan, kelompok = baris
    return {"pertemuan_ke": ke, "mulai": mulai, "materi": aturan.materi_dari_json(materi),
            "catatan_anak_ortu": catatan, "catatan_kelompok": kelompok}


def terkirim_terakhir(siswa_id: int, *, path=None) -> Optional[dict]:
    """Versi `terkirim` terbaru untuk satu anak (urut mulai, lalu id). Draf tidak pernah dibaca di sini."""
    _periksa_siswa(siswa_id)
    return baca(lambda kon: _terkirim_terakhir(kon, siswa_id), None, path=path)

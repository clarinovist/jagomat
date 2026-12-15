"""Katalog Paket Lomba per event: baca, buat, dan ubah (tanpa HTTP). Satu-satunya penulis `lombapaket_katalog`.

Aturan harga: rentang dan kelipatan sama dengan produk lain (`harga_aturan`), harga upgrade tidak lebih besar dari harga
penuh, dan tiap harga harus berjarak lebih dari `KODE_MAKS` dari semua harga Private, Mini, Peta, dan Latihan Harian
(`harga_validasi.periksa_jarak_lomba`), supaya satu nominal transfer tidak cocok dengan dua produk. Antar paket Lomba
harga BOLEH sama: semua tagihannya memakai satu pengalokasi kode unik. Pembelian menyimpan salinan nilai paket, jadi
perubahan di sini tidak mengubah tagihan yang sudah terbit. Pemanggil memegang koneksi dan transaksi.
"""
from __future__ import annotations

import sqlite3
import unicodedata
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import database
import harga_validasi
import schema_lomba_paket as sk

MAKS_OLEH = 64
_KOLOM = "id,event_id,nama,pertemuan,harga,harga_upgrade,status,revisi"


class PaketTolak(ValueError):
    """Isian paket ditolak; pesannya aman ditampilkan ke admin."""


class PaketBerubah(Exception):
    """Paket sudah diubah sejak form dibuka, atau tidak ada; tidak ada yang ditulis."""


@dataclass(frozen=True)
class PaketLomba:
    id: int
    event_id: str
    nama: str
    pertemuan: int
    harga: int
    harga_upgrade: int
    status: str
    revisi: int

    @property
    def aktif(self) -> bool:
        return self.status == sk.STATUS_AKTIF


@dataclass(frozen=True)
class Isian:
    nama: str
    pertemuan: int
    harga: int
    harga_upgrade: int


def _dari(baris) -> Optional[PaketLomba]:
    return None if baris is None else PaketLomba(*tuple(baris))


def daftar(kon, event_id: str, *, hanya_aktif: bool = False) -> Tuple[PaketLomba, ...]:
    """Paket satu event: aktif dulu, lalu jumlah pertemuan, lalu harga."""
    saring = " AND status='aktif'" if hanya_aktif else ""
    return tuple(_dari(b) for b in kon.execute(
        "SELECT " + _KOLOM + " FROM lombapaket_katalog WHERE event_id=?" + saring +
        " ORDER BY status='arsip', pertemuan, harga, id", (event_id,)))


def ambil(kon, event_id: str, paket_id: int) -> Optional[PaketLomba]:
    """Paket milik event itu; id milik event lain = None (tak terbedakan dari tidak ada)."""
    if type(paket_id) is not int:
        return None
    return _dari(kon.execute("SELECT " + _KOLOM + " FROM lombapaket_katalog WHERE id=? AND event_id=?",
                             (paket_id, event_id)).fetchone())


def harga_terpakai(kon) -> Tuple[int, ...]:
    """Semua harga paket (aktif maupun arsip: tagihannya mungkin masih terbuka), unik dan terurut."""
    return tuple(b[0] for b in kon.execute(
        "SELECT harga FROM lombapaket_katalog UNION SELECT harga_upgrade FROM lombapaket_katalog ORDER BY 1"))


def harga_ketat(path=None) -> Tuple[int, ...]:
    """`harga_terpakai` baca-saja untuk penjaga harga produk lain. Galat baca = OSError, tidak pernah ditebak.

    Berkas atau tabel yang belum ada berarti belum pernah ada paket, jadi kosong memang benar.
    """
    jalur = Path(database.BAWAAN if path is None else path)
    if not jalur.exists():
        return ()
    try:
        with closing(sqlite3.connect(jalur.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as kon:
            kon.execute("PRAGMA query_only = ON")
            if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lombapaket_katalog'").fetchone() is None:
                return ()
            return harga_terpakai(kon)
    except sqlite3.Error as galat:
        raise OSError("harga paket lomba tidak terbaca") from galat


def _nama(nilai) -> str:
    bersih = nilai.strip() if type(nilai) is str else ""
    if not 1 <= len(bersih) <= sk.NAMA_MAKS or any(unicodedata.category(c).startswith("C") for c in bersih):
        raise PaketTolak("Nama paket wajib diisi, paling panjang %d karakter." % sk.NAMA_MAKS)
    return bersih


def _harga(nilai, label: str) -> int:
    try:
        harga_validasi.periksa_tipe(nilai)
        harga_validasi.periksa_rentang(nilai)
        harga_validasi.periksa_kelipatan(nilai)
    except ValueError as galat:
        raise PaketTolak("%s: %s." % (label, galat)) from None
    return nilai


def periksa(isian: Isian, harga_kelas, harga_harian) -> Isian:
    """Isian ternormalisasi, atau PaketTolak. Harga produk lain dibaca KETAT oleh pemanggil."""
    nama = _nama(isian.nama)
    if type(isian.pertemuan) is not int or not sk.PERTEMUAN_MIN <= isian.pertemuan <= sk.PERTEMUAN_MAKS:
        raise PaketTolak("Jumlah pertemuan harus %d sampai %d." % (sk.PERTEMUAN_MIN, sk.PERTEMUAN_MAKS))
    harga, upgrade = _harga(isian.harga, "Harga"), _harga(isian.harga_upgrade, "Harga upgrade")
    if upgrade > harga:
        raise PaketTolak("Harga upgrade tidak boleh lebih besar dari harga paket.")
    try:
        harga_validasi.periksa_jarak_lomba(
            harga_validasi.nominal_per_modul(harga_kelas, harga_harian), (harga, upgrade))
    except ValueError as galat:
        raise PaketTolak("%s." % str(galat).rstrip(".")) from None
    return Isian(nama, isian.pertemuan, harga, upgrade)


def _terjemah(galat: sqlite3.IntegrityError) -> Exception:
    if "lombapaket_katalog.event_id, lombapaket_katalog.nama" in str(galat):
        return PaketTolak("Nama paket sudah dipakai di event ini.")
    return galat


def buat(kon, event_id: str, isian: Isian, *, oleh: str, kini: str) -> int:
    """Paket baru berstatus aktif; `isian` sudah lolos `periksa`. Mengembalikan id."""
    try:
        return kon.execute(
            "INSERT INTO lombapaket_katalog(event_id,nama,pertemuan,harga,harga_upgrade,status,diubah,diubah_oleh) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (event_id, isian.nama, isian.pertemuan, isian.harga, isian.harga_upgrade, sk.STATUS_AKTIF, kini,
             oleh[:MAKS_OLEH])).lastrowid
    except sqlite3.IntegrityError as galat:
        raise _terjemah(galat) from None


def ubah(kon, paket: PaketLomba, isian: Isian, status: str, *, oleh: str, kini: str) -> None:
    """Ubah paket pada revisi yang dilihat admin; revisi sudah bergeser = PaketBerubah tanpa tulis."""
    if status not in sk.STATUS_SAH:
        raise PaketTolak("Status paket tidak dikenal.")
    try:
        kursor = kon.execute(
            "UPDATE lombapaket_katalog SET nama=?,pertemuan=?,harga=?,harga_upgrade=?,status=?,revisi=revisi+1,"
            "diubah=?,diubah_oleh=? WHERE id=? AND event_id=? AND revisi=?",
            (isian.nama, isian.pertemuan, isian.harga, isian.harga_upgrade, status, kini, oleh[:MAKS_OLEH],
             paket.id, paket.event_id, paket.revisi))
    except sqlite3.IntegrityError as galat:
        raise _terjemah(galat) from None
    if kursor.rowcount != 1:
        raise PaketBerubah()

"""Penugasan Mode Lomba per anak: Guru mengaktifkan, anak tanpa baris (atau `aktif=0`) tidak melihat Lomba.

Satu baris per (anak, paket/event) di `lomba_penugasan` (PK komposit sejak 7a). `ambil` memilih baris paket aktif
kode lebih dulu (lalu urutan `paket_id`), sehingga untuk satu event hasilnya sama seperti sebelum 7a.

`tanggal_lomba` dan `nama_lomba` (23 Nov 2026) milik anak itu sendiri: tanggal
None = tanpa hitung mundur, nama None = tanpa nama (nama hanya tampil ke Guru). `target_harian`, `tampil_hitung_mundur`, dan durasi per mode
(`durasi_latihan_detik`, `durasi_simulasi_detik`; 300-10800 detik = 5-180 menit) bernilai None bila mengikuti
nilai paket. `atur` mewajibkan semua nilai (tanpa bawaan) supaya pemanggil yang hanya mengubah satu hal harus
meneruskan nilai lama secara eksplisit, bukan menghapusnya tanpa sengaja. Modul ini satu-satunya pemilik SQL tabel itu dan tidak melakukan commit sendiri
(pemanggil memegang transaksi, seperti `contest_store`). Nilai divalidasi di Python sebelum menyentuh DB;
CHECK pada tabel tetap menjadi sabuk pengaman kedua.
"""
from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Optional

import contest_event as CE
import contest_paket as PK

MAKS_PANJANG_OLEH = 64
MAKS_PANJANG_PAKET_ID = 64
MAKS_PANJANG_NAMA_LOMBA = 60
DURASI_MIN_DETIK = PK.DURASI_MIN_MENIT * PK.DETIK_PER_MENIT
DURASI_MAKS_DETIK = PK.DURASI_MAKS_MENIT * PK.DETIK_PER_MENIT
_KOLOM = ("siswa_id, paket_id, aktif, target_harian, tampil_hitung_mundur, diubah_epoch, diubah_oleh, "
          "durasi_latihan_detik, durasi_simulasi_detik, tanggal_lomba, nama_lomba")


@dataclass(frozen=True)
class Penugasan:
    siswa_id: int
    paket_id: str
    aktif: bool
    target_harian: Optional[int]
    tampil_hitung_mundur: Optional[bool]
    diubah_epoch: int
    diubah_oleh: str
    durasi_latihan_detik: Optional[int] = None
    durasi_simulasi_detik: Optional[int] = None
    tanggal_lomba: Optional[datetime.date] = None   # None = tanpa tanggal, tanpa hitung mundur
    nama_lomba: Optional[str] = None                # hanya tampil ke Guru


def _bool_atau_none(nilai: Optional[int]) -> Optional[bool]:
    return None if nilai is None else bool(nilai)


def ambil(kon, siswa_id: int) -> Optional[Penugasan]:
    """Penugasan yang berlaku bagi anak: yang aktif, lalu yang paling baru diubah; None bila tidak ada sama sekali.

    Anak bisa punya baris untuk lebih dari satu event (PK siswa+event). Baris event lama yang dimatikan atau sudah
    diarsipkan tidak boleh menutupi penugasan event baru. Seri (waktu sama) memakai paket aktif kode, lalu id.
    """
    baris = kon.execute(
        f"SELECT {_KOLOM} FROM lomba_penugasan WHERE siswa_id = ? "
        "ORDER BY aktif DESC, diubah_epoch DESC, (paket_id = ?) DESC, paket_id LIMIT 1",
        (siswa_id, PK.PAKET_AKTIF.id)).fetchone()
    return None if baris is None else _dari_baris(baris)


def ambil_event(kon, siswa_id: int, paket_id: str) -> Optional[Penugasan]:
    """Baris penugasan anak untuk SATU event (aktif atau mati); None bila tidak ada.

    Gerbang per event (Lomba guru, P1) memakai ini, bukan `ambil`: `ambil` memilih satu baris terpilih dan bisa
    menyembunyikan baris event arsip yang masih perlu dicatat hasilnya.
    """
    baris = kon.execute(
        f"SELECT {_KOLOM} FROM lomba_penugasan WHERE siswa_id = ? AND paket_id = ?", (siswa_id, paket_id)).fetchone()
    return None if baris is None else _dari_baris(baris)


def _dari_baris(baris) -> Penugasan:
    return Penugasan(
        siswa_id=baris["siswa_id"], paket_id=baris["paket_id"], aktif=bool(baris["aktif"]),
        target_harian=baris["target_harian"],
        tampil_hitung_mundur=_bool_atau_none(baris["tampil_hitung_mundur"]),
        diubah_epoch=baris["diubah_epoch"], diubah_oleh=baris["diubah_oleh"],
        durasi_latihan_detik=baris["durasi_latihan_detik"], durasi_simulasi_detik=baris["durasi_simulasi_detik"],
        tanggal_lomba=_tanggal_dari_db(baris["tanggal_lomba"]), nama_lomba=baris["nama_lomba"])


def _tanggal_dari_db(teks: Optional[str]) -> Optional[datetime.date]:
    return None if teks is None else datetime.date.fromisoformat(teks)


def _periksa_tanggal(tanggal: Optional[datetime.date]) -> None:
    # datetime.datetime adalah subkelas date; isoformat-nya (dengan jam) akan gagal di CHECK, jadi ditolak di sini.
    if tanggal is not None and (isinstance(tanggal, datetime.datetime) or not isinstance(tanggal, datetime.date)):
        raise ValueError("tanggal lomba harus kosong atau tanggal kalender")


def bersihkan_nama_lomba(nama: Optional[str]) -> Optional[str]:
    """Nama lomba tervalidasi (strip; 1-60 karakter tercetak) atau None; ValueError bila tidak sah."""
    if nama is None:
        return None
    if not isinstance(nama, str):
        raise ValueError("nama lomba harus kosong atau teks")
    bersih = nama.strip()
    if not 1 <= len(bersih) <= MAKS_PANJANG_NAMA_LOMBA or not bersih.isprintable():
        raise ValueError(f"nama lomba harus kosong atau 1-{MAKS_PANJANG_NAMA_LOMBA} karakter tanpa karakter kontrol")
    return bersih


def _periksa_durasi(nama: str, detik: Optional[int]) -> None:
    if detik is None:
        return
    if (isinstance(detik, bool) or not isinstance(detik, int) or detik % PK.DETIK_PER_MENIT
            or not DURASI_MIN_DETIK <= detik <= DURASI_MAKS_DETIK):
        raise ValueError(f"{nama} harus kosong atau {PK.DURASI_MIN_MENIT}-{PK.DURASI_MAKS_MENIT} menit bulat")


def _periksa(aktif, target_harian, tampil_hitung_mundur, sekarang, oleh) -> None:
    if not isinstance(aktif, bool):
        raise ValueError("aktif harus True atau False")
    if target_harian is not None and (
            isinstance(target_harian, bool) or not isinstance(target_harian, int)
            or not 0 <= target_harian <= PK.MAKS_TARGET_HARIAN):
        raise ValueError(f"target harian harus kosong atau 0 sampai {PK.MAKS_TARGET_HARIAN}")
    if tampil_hitung_mundur is not None and not isinstance(tampil_hitung_mundur, bool):
        raise ValueError("hitung mundur harus kosong, True, atau False")
    if isinstance(sekarang, bool) or not isinstance(sekarang, int):
        raise ValueError("waktu harus bilangan bulat epoch")
    if not isinstance(oleh, str) or len(oleh) > MAKS_PANJANG_OLEH:
        raise ValueError(f"pengubah harus teks paling panjang {MAKS_PANJANG_OLEH} karakter")


def _periksa_paket_id(paket_id: str) -> None:
    if not isinstance(paket_id, str) or not 1 <= len(paket_id) <= MAKS_PANJANG_PAKET_ID:
        raise ValueError("id event lomba harus teks 1-64 karakter")


def atur(kon, siswa_id: int, *, aktif: bool, target_harian: Optional[int],
         tampil_hitung_mundur: Optional[bool], durasi_latihan_detik: Optional[int],
         durasi_simulasi_detik: Optional[int], tanggal_lomba: Optional[datetime.date],
         nama_lomba: Optional[str], sekarang: int, oleh: str,
         paket_id: Optional[str] = None) -> Penugasan:
    """Simpan (upsert, satu pernyataan atomik) lalu kembalikan keadaan tersimpan.

    `paket_id` = id event (`lomba_event.id`); None = event bawaan (`CE.id_bawaan`). Pemanggil yang hanya mengubah
    aktif/target harus meneruskan `paket_id` lama, supaya anak tidak pindah event.
    `tanggal_lomba` dan `nama_lomba` selalu ditulis eksplisit (None -> NULL): anak baru tidak mewarisi tanggal paket.
    """
    _periksa(aktif, target_harian, tampil_hitung_mundur, sekarang, oleh)
    _periksa_tanggal(tanggal_lomba)
    nama_lomba = bersihkan_nama_lomba(nama_lomba)
    _periksa_durasi("durasi latihan", durasi_latihan_detik)
    _periksa_durasi("durasi simulasi", durasi_simulasi_detik)
    id_paket = CE.id_bawaan(kon) if paket_id is None else paket_id
    _periksa_paket_id(id_paket)
    kon.execute(
        f"INSERT INTO lomba_penugasan({_KOLOM}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(siswa_id, paket_id) DO UPDATE SET aktif = excluded.aktif, "
        "target_harian = excluded.target_harian, tampil_hitung_mundur = excluded.tampil_hitung_mundur, "
        "diubah_epoch = excluded.diubah_epoch, diubah_oleh = excluded.diubah_oleh, "
        "durasi_latihan_detik = excluded.durasi_latihan_detik, durasi_simulasi_detik = excluded.durasi_simulasi_detik, "
        "tanggal_lomba = excluded.tanggal_lomba, nama_lomba = excluded.nama_lomba",
        (siswa_id, id_paket, int(aktif), target_harian,
         None if tampil_hitung_mundur is None else int(tampil_hitung_mundur), sekarang, oleh,
         durasi_latihan_detik, durasi_simulasi_detik,
         None if tanggal_lomba is None else tanggal_lomba.isoformat(), nama_lomba))
    return ambil_event(kon, siswa_id, id_paket)  # baris yang baru ditulis; selalu ada setelah upsert

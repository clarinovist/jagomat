"""Pembaca kartu les halaman orang tua (C2): BACA-SAJA, per anak, dari sesi atau token. Tanpa tulis.

`baca_les` hanya SELECT di DB admin lewat koneksi jadwal yang dibuka pemanggil. Yang TIDAK dibaca: lokasi
(bisa memuat tautan rapat), nama guru (halaman mencetak "Guru"), dan id apa pun yang tampil. Mini: nama kelompok
hanya bila sah; tidak ada nama anak lain. Galat baca = tanpa kartu (log hanya tipe galat), jangan jatuhkan halaman.
"""
from __future__ import annotations

import dataclasses
import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import admin_store
import admin_store_core
import guru_catatan_dasar
import guru_catatan_ortu
import jadwal_anak_baca as baca_jadwal
import jadwal_dasar as jd
import jadwal_store
import kelas_dasar as dasar
import kelas_status as ks
import paket_belajar_katalog as katalog
import paket_guru_baca
import pesanan_transfer_pages

_log = logging.getLogger(__name__)
GALAT_BACA = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)
NAMA_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
FORMAT_JAM = "%H.%M"
SQL_PAKET_ORDER = "SELECT paket FROM kelas_order WHERE id=?"
SQL_KELOMPOK_ORDER = "SELECT kelompok_id FROM jadwal_penempatan WHERE order_id=?"
SQL_NAMA_KELOMPOK = "SELECT nama FROM jadwal_kelompok WHERE id=?"
SQL_PERTEMUAN_KELOMPOK = "SELECT ke,mulai,menit,dibatalkan FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY mulai,id"
SQL_PERTEMUAN_ORDER = "SELECT ke,mulai,menit,dibatalkan FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai,id"


@dataclass(frozen=True)
class Les:
    paket_kode: str
    paket_nama: str
    mode: str
    sesi_selesai: int
    total: int
    jadwal_rutin: str  # "" bila jam pertemuan aktif tidak seragam (pola tidak ditebak)
    kelompok: Optional[str]  # nama kelompok Mini bila sah; None untuk Private
    berikutnya: Optional[dict]  # {"ke", "mulai", "menit", "berlangsung"} dari `jadwal_anak_baca`
    terlewat: tuple = ()  # pertemuan Mini terlewat (`sesi_terlewat`); () bila tidak ada atau tak terbaca
    guru: Optional[str] = None  # nama guru penempatan (Mini dari kelompok, Private dari penempatan); None = tak terbaca
    anggota_kelompok: int = 0  # jumlah anak di kelompok Mini (angka saja); 0 untuk Private/tak terbaca

    @property
    def selesai(self) -> bool:
        return self.sesi_selesai >= self.total


def nama_kelompok_sah(teks) -> Optional[str]:
    bersih = (teks or "").strip()
    return bersih or None


def wib(mulai_baku: str) -> datetime:
    """Waktu baku UTC (naif) sebagai waktu WIB naif; dipakai pembaca dan render kartu."""
    return datetime.strptime(mulai_baku, jd.FORMAT_BAKU) + timedelta(hours=pesanan_transfer_pages.WIB_JAM)


def _akhir(pertemuan) -> datetime:
    return datetime.strptime(pertemuan["mulai"], jd.FORMAT_BAKU) + timedelta(minutes=pertemuan["menit"])


def _gabung_hari(indeks) -> str:
    nama = [NAMA_HARI[i] for i in sorted(indeks)]
    if len(nama) == 1:
        return nama[0]
    return ", ".join(nama[:-1]) + " & " + nama[-1]


def _jadwal_rutin(pertemuan) -> str:
    """'Selasa & Kamis, 16.00' bila semua pertemuan aktif berjam sama (WIB); selain itu '' (tidak menebak)."""
    aktif = [p for p in pertemuan if not p["dibatalkan"]]
    jam = {wib(p["mulai"]).strftime(FORMAT_JAM) for p in aktif}
    if len(jam) != 1:
        return ""
    hari = {wib(p["mulai"]).weekday() for p in aktif}
    return f"{_gabung_hari(hari)}, {jam.pop()}"


def _sesi_selesai(pertemuan, kini: str) -> int:
    """Pertemuan tidak dibatalkan yang sudah berakhir pada `kini` (akhir <= kini)."""
    waktu = datetime.strptime(kini, jd.FORMAT_BAKU)
    return sum(1 for p in pertemuan if not p["dibatalkan"] and _akhir(p) <= waktu)


def _pertemuan(kon, order_id: str, kelompok_id: Optional[str]) -> list:
    if kelompok_id is not None:
        return [dict(b) for b in kon.execute(SQL_PERTEMUAN_KELOMPOK, (kelompok_id,)).fetchall()]
    return [dict(b) for b in kon.execute(SQL_PERTEMUAN_ORDER, (order_id,)).fetchall()]


def _paket_order(kon, order_id: str) -> str:
    baris = kon.execute(SQL_PAKET_ORDER, (order_id,)).fetchone()
    if baris is None:
        raise ValueError("order penempatan tidak ditemukan")
    return baris["paket"]


def _kelompok_order(kon, order_id: str) -> Optional[str]:
    baris = kon.execute(SQL_KELOMPOK_ORDER, (order_id,)).fetchone()
    return None if baris is None else baris["kelompok_id"]


def _nama_kelompok(kon, kelompok_id: Optional[str]) -> Optional[str]:
    if kelompok_id is None:
        return None
    baris = kon.execute(SQL_NAMA_KELOMPOK, (kelompok_id,)).fetchone()
    return None if baris is None else nama_kelompok_sah(baris["nama"])


def _berikutnya(kon, akun_id: str, siswa_id: int, kini: str) -> Optional[dict]:
    sesi = baca_jadwal.sesi_berikutnya_murid(kon, akun_id, siswa_id, kini)
    if sesi is None:
        return None
    return {"ke": sesi["ke"], "mulai": sesi["mulai"], "menit": sesi["menit"], "berlangsung": sesi["berlangsung"]}


def baca_les(kon, akun_id: str, siswa_id: int, kini: str) -> Optional[Les]:
    """Kartu les satu anak dari order aktif yang berpenempatan; None bila tidak ada. `kon` = koneksi jadwal."""
    waktu = dasar.ke_baku(kini)
    order_id = baca_jadwal.order_penempatan_murid(kon, akun_id, siswa_id, waktu)
    if order_id is None:
        return None
    paket = katalog.ambil(_paket_order(kon, order_id))
    kelompok_id = _kelompok_order(kon, order_id)
    pertemuan = _pertemuan(kon, order_id, kelompok_id)
    ringkas = paket_guru_baca.ringkas_penempatan(kon, order_id)
    return Les(paket_kode=paket.kode, paket_nama=paket.nama, mode=paket.mode,
               sesi_selesai=_sesi_selesai(pertemuan, waktu), total=paket.pertemuan,
               jadwal_rutin=_jadwal_rutin(pertemuan), kelompok=_nama_kelompok(kon, kelompok_id),
               berikutnya=_berikutnya(kon, akun_id, siswa_id, waktu),
               guru=ringkas["guru"], anggota_kelompok=ringkas["anggota"])


def baca(akun_id: str, siswa_id: int, kini: str, *, path=None) -> Optional[Les]:
    """Buka DB admin baca-saja lalu `baca_les`. Berkas belum ada, atau galat baca = None (tanpa membuat berkas)."""
    tujuan = admin_store.BAWAAN if path is None else path  # dibaca saat dipanggil, bukan saat impor
    if not Path(tujuan).exists():
        return None
    try:
        with jadwal_store.buka(tujuan) as kon:
            les = baca_les(kon, akun_id, siswa_id, kini)
            if les is None:
                return None
            return dataclasses.replace(les, terlewat=_terlewat(kon, akun_id, siswa_id, kini))
    except GALAT_BACA as galat:
        _log.warning("kartu les halaman orang tua dilewati: %s", type(galat).__name__)
        return None


def _terlewat(kon, akun_id: str, siswa_id: int, kini: str) -> tuple:
    """Sesi Mini terlewat (B1). Galat catatan/jurnal = () supaya kartu les tetap tampil."""
    import guru_pertemuan_dasar
    import sesi_terlewat
    try:
        return tuple(sesi_terlewat.terlewat_untuk_anak(kon, akun_id, siswa_id, kini))
    except GALAT_BACA + (guru_catatan_dasar.GalatCatatanSesi, guru_pertemuan_dasar.GalatCatatan) as galat:
        _log.warning("sesi terlewat halaman orang tua dilewati: %s", type(galat).__name__)
        return ()


def _order_belum_ditempatkan(kon, akun_id: str, siswa_id: int, waktu: str) -> Optional[str]:
    """Kode paket order AKTIF terbaru yang belum berpenempatan; None bila semua order aktif sudah berpenempatan."""
    semua = _semua_belum_ditempatkan(kon, akun_id, siswa_id, waktu)
    return semua[0] if semua else None


def _semua_belum_ditempatkan(kon, akun_id: str, siswa_id: int, waktu: str) -> tuple:
    """Kode paket unik semua order AKTIF (terbaru dulu) yang belum berpenempatan."""
    hasil = []
    sql = "SELECT %s FROM kelas_order WHERE akun_id=? AND siswa_id=? ORDER BY dibuat DESC,id DESC" % ks.KOLOM_ORDER
    for order in kon.execute(sql, (akun_id, siswa_id)).fetchall():
        if ks.status_dari(order, ks.fakta_order(kon, order["id"]), waktu) != dasar.STATUS_AKTIF:
            continue
        berakhir = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE order_id=?", (order["id"],)).fetchone()[0]
        if berakhir is not None and berakhir <= waktu:  # status lunas tetap AKTIF; masa paket yang lewat tidak dihitung
            continue
        if baca_jadwal.penempatan_order(kon, order["id"]) is None and order["paket"] not in hasil:
            hasil.append(order["paket"])
    return tuple(hasil)


def baca_belum_ditempatkan(akun_id: str, siswa_id: int, kini: str, *, path=None) -> Optional[str]:
    """Kode paket (`private` atau `mini`) order aktif milik anak ini yang belum berpenempatan, untuk tombol pilih
    kelompok/jadwal (F4). Berkas belum ada atau galat baca = None: tombol tidak tampil (fail-closed)."""
    tujuan = admin_store.BAWAAN if path is None else path
    if not Path(tujuan).exists():
        return None
    try:
        with jadwal_store.buka(tujuan) as kon:
            return _order_belum_ditempatkan(kon, akun_id, siswa_id, dasar.ke_baku(kini))
    except GALAT_BACA as galat:
        _log.warning("pilihan kelompok halaman orang tua dilewati: %s", type(galat).__name__)
        return None


def baca_semua_belum_ditempatkan(akun_id: str, siswa_id: int, kini: str, *, path=None) -> tuple:
    """Seperti `baca_belum_ditempatkan` tetapi semua kode paket (dua paket lunas tampil keduanya, temuan uji 9 Des
    2026). Berkas belum ada atau galat baca = () (fail-closed: tanpa tombol pilih)."""
    tujuan = admin_store.BAWAAN if path is None else path
    if not Path(tujuan).exists():
        return ()
    try:
        with jadwal_store.buka(tujuan) as kon:
            return _semua_belum_ditempatkan(kon, akun_id, siswa_id, dasar.ke_baku(kini))
    except GALAT_BACA as galat:
        _log.warning("pilihan kelompok halaman orang tua dilewati: %s", type(galat).__name__)
        return ()


def baca_catatan(siswa_id: int, *, path=None) -> Optional[dict]:
    """Catatan terkirim terbaru (`guru_catatan_ortu`), atau None. Galat catatan = tanpa kartu, tanpa pesan galat."""
    try:
        return guru_catatan_ortu.catatan_terakhir(siswa_id, path=path)
    except (guru_catatan_dasar.GalatCatatanSesi, ValueError, OSError) as galat:
        _log.warning("catatan les halaman orang tua dilewati: %s", type(galat).__name__)
        return None

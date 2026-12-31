"""Satu putaran email orang tua: antrekan momen, klaim, kirim, tandai.

Satu-satunya syarat jalan adalah `RESEND_API_KEY` terisi; kosong = tidak mengantrekan dan tidak mengirim. Sapuan alamat
(retensi dan yatim) tetap jalan tanpa kunci. Satu momen paling banyak satu email: `kunci` unik di antrean dan
`Idempotency-Key` yang sama pada setiap percobaan. Klaim memakai sewa di dalam transaksi, pengiriman di luar transaksi.
Tautan ganti sandi paling didahulukan, lalu konfirmasi, lalu kabar. Sandi dan konfirmasi punya jatah harian sendiri,
supaya banjir permintaan atau pendaftaran tidak menghabiskan kuota kabar. Baris sandi yang selesai kehilangan tokennya
(`surel_ortu_dasar.akhiri`) dan yang lewat masa berlaku digugurkan walau belum sempat dicoba.
Kabar anak hanya dikirim bila akun itu masih wali anaknya tepat sebelum kirim; DB belajar tidak terbaca = tidak dikirim.
Pemanggil produksi memakai `jalankan_latar`; galat hanya dicatat jenisnya (tanpa alamat, token, atau isi).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import akun_ortu_store as ortu
import database
import surel_resend
import surel_ortu_alamat as alamat
import surel_ortu_batas as batas
import surel_ortu_dasar as d
import surel_ortu_teks as teks
from surel_ortu_momen import momen_berakun
from surel_ortu_sapu import sapu_terjadwal

_log = logging.getLogger(__name__)

BATAS_PER_PUTARAN = 5
MAKS_PERCOBAAN = 4
JEDA_ULANG = ({"menit": 10}, {"jam": 1}, {"jam": 6})
SEWA_MENIT = 10
# Kabar yang tertunda kuota masih terkirim di hari berikutnya. Resend menyimpan Idempotency-Key 24 jam sejak percobaan
# pertama; jeda ulang (`JEDA_ULANG`) totalnya sekitar 7 jam, jadi percobaan ulang tetap di dalam masa itu.
UMUR_ANTRE_JAM = 72
UMUR_MOMEN_HARI = 2
SIMPAN_SELESAI_HARI = 60  # jauh di luar jendela momen, jadi yang dibuang tidak bisa terantre ulang
_GALAT_KIRIM = (d.GalatSurelOrtu, sqlite3.Error, OSError, ValueError)
_DATA_DIPAKAI = ("tanggal", "ke")
_KOLOM_KLAIM = "kunci, id_akun, jenis, produk, data, alamat_sidik, siswa_id, dibuat, percobaan"
_TANPA_ANAK = (d.JENIS_KONFIRMASI, d.JENIS_SANDI)  # tidak memakai cek wali


@dataclass(frozen=True)
class HasilPutaran:
    """Hitungan saja."""

    diantrekan: int = 0
    terkirim: int = 0
    gagal: int = 0
    batal: int = 0


@dataclass(frozen=True)
class _Klaim:
    kunci: str
    id_akun: str = field(repr=False)
    jenis: str
    produk: str
    data: str = field(repr=False)  # baris sandi memuat token
    alamat_sidik: str
    siswa_id: Optional[int]
    dibuat: str
    percobaan: int


def kunci_terpasang() -> bool:
    return bool(os.environ.get(surel_resend.ENV_KUNCI, "").strip())


def _aman(tahap: str, fungsi: Callable, bawaan, galat_ditangkap=Exception):
    try:
        return fungsi()
    except galat_ditangkap as galat:
        _log.warning("email orang tua, %s gagal: %s", tahap, type(galat).__name__)
        return bawaan


# ── Antrean momen ───────────────────────────────────────────────────────


def _ada_alamat_aktif(path) -> bool:
    with d.buka_baca(path) as kon:
        return kon is not None and kon.execute("SELECT 1 FROM alamat WHERE status = ? LIMIT 1",
                                               (d.STATUS_AKTIF,)).fetchone() is not None


def _antrekan_satu(kon, id_akun: Optional[str], momen: d.Momen, waktu: str) -> int:
    """Hanya ke alamat aktif, untuk momen sejak `aktif_pada` dan tidak lebih tua dari `UMUR_MOMEN_HARI`."""
    baris = None if id_akun is None else alamat.baris(kon, id_akun)
    if baris is None or baris.status != d.STATUS_AKTIF:
        return 0
    sejak = max(baris.aktif_pada, d.geser(waktu, hari=-UMUR_MOMEN_HARI))
    if not sejak <= momen.waktu <= waktu:
        return 0
    data = json.dumps({k: momen.data[k] for k in _DATA_DIPAKAI if k in momen.data})
    return kon.execute(
        "INSERT OR IGNORE INTO kiriman(kunci, id_akun, jenis, produk, data, alamat_sidik, kotak_sidik, siswa_id, "
        "status, berikut, dibuat) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (momen.kunci, id_akun, momen.jenis, momen.produk, data, alamat.sidik(baris.alamat),
         alamat.sidik_kotak(baris.alamat), momen.siswa_id, d.KIRIM_ANTRE, waktu, waktu)).rowcount


def _antrekan(waktu: str, path, sumber_momen: Callable) -> int:
    if not _ada_alamat_aktif(path):
        return 0
    pasangan = sumber_momen(waktu)  # dibaca sebelum kunci tulis dipegang
    with d.buka_tulis(path) as kon, d.transaksi(kon):
        return sum(_antrekan_satu(kon, id_akun, momen, waktu) for id_akun, momen in pasangan)


# ── Klaim, kirim, tandai ────────────────────────────────────────────────


def _bereskan(kon, waktu: str) -> int:
    """Gugurkan antrean usang (umur atau percobaan habis, tautan sandi lewat masa) dan buang baris selesai lama."""
    gugur = d.akhiri(kon, d.KIRIM_GAGAL, waktu, "status = ? AND berikut <= ? AND (dibuat < ? OR percobaan >= ?)",
                     (d.KIRIM_ANTRE, waktu, d.geser(waktu, jam=-UMUR_ANTRE_JAM), MAKS_PERCOBAAN))
    gugur += d.akhiri(kon, d.KIRIM_GAGAL, waktu, "status = ? AND jenis = ? AND dibuat <= ?",
                      (d.KIRIM_ANTRE, d.JENIS_SANDI, d.geser(waktu, menit=-d.UMUR_SANDI_MENIT)))
    kon.execute("DELETE FROM kiriman WHERE status <> ? AND selesai < ?",
                (d.KIRIM_ANTRE, d.geser(waktu, hari=-SIMPAN_SELESAI_HARI)))
    return gugur


def _terkirim_sehari(kon, waktu: str) -> tuple:
    """(semua, konfirmasi, sandi) yang terkirim dalam 24 jam bergulir."""
    return tuple(kon.execute(
        "SELECT COUNT(*), COALESCE(SUM(jenis = ?), 0), COALESCE(SUM(jenis = ?), 0) FROM kiriman "
        "WHERE status = ? AND selesai > ?",
        (d.JENIS_KONFIRMASI, d.JENIS_SANDI, d.KIRIM_TERKIRIM, d.geser(waktu, jam=-24))).fetchone())


def _klaim(kon, waktu: str) -> Optional[_Klaim]:
    """Ambil satu baris jatuh tempo secara atomik (sandi, konfirmasi, lalu kabar); None bila habis atau kuota penuh."""
    with d.transaksi(kon):
        semua, konfirmasi, sandi = _terkirim_sehari(kon, waktu)
        if semua >= batas.harian():
            return None
        baris = kon.execute(
            "SELECT %s FROM kiriman WHERE status = ? AND berikut <= ? AND (jenis <> ? OR ?) AND (jenis <> ? OR ?) "
            "ORDER BY jenis <> ?, jenis <> ?, berikut, dibuat, rowid LIMIT 1" % _KOLOM_KLAIM,
            (d.KIRIM_ANTRE, waktu, d.JENIS_SANDI, sandi < batas.sandi(), d.JENIS_KONFIRMASI,
             konfirmasi < batas.konfirmasi(), d.JENIS_SANDI, d.JENIS_KONFIRMASI)).fetchone()
        if baris is None:
            return None
        kon.execute("UPDATE kiriman SET percobaan = percobaan + 1, berikut = ? WHERE kunci = ?",
                    (d.geser(waktu, menit=SEWA_MENIT), baris[0]))
        return _Klaim(*baris[:-1], baris[-1] + 1)


def _boleh(baris: Optional[alamat.Alamat], klaim: _Klaim, waktu: str) -> bool:
    """Dibaca tepat sebelum kirim: kabar dan sandi hanya ke alamat aktif (sandi juga belum lewat masa), konfirmasi
    hanya ke yang menunggu, dan alamatnya sama."""
    if baris is None or alamat.sidik(baris.alamat) != klaim.alamat_sidik:
        return False
    if klaim.jenis == d.JENIS_SANDI and klaim.dibuat <= d.geser(waktu, menit=-d.UMUR_SANDI_MENIT):
        return False
    if klaim.jenis != d.JENIS_KONFIRMASI:
        return baris.status == d.STATUS_AKTIF
    return (baris.status == d.STATUS_MENUNGGU and baris.token_konfirmasi is not None
            and baris.konfirmasi_hingga > waktu)


def _susun(baris: alamat.Alamat, klaim: _Klaim) -> teks.Surel:
    if klaim.jenis == d.JENIS_SANDI:
        return teks.sandi(json.loads(klaim.data).get("token"))
    if klaim.jenis == d.JENIS_KONFIRMASI:
        sambutan = json.loads(klaim.data)
        return teks.konfirmasi(baris.token_konfirmasi, baru=bool(sambutan.get("baru")), tka=bool(sambutan.get("tka")))
    return teks.kabar(klaim.jenis, klaim.produk, json.loads(klaim.data), baris.token_berhenti)


def _selesai(kon, klaim: _Klaim, status: str, waktu: str) -> str:
    d.akhiri(kon, status, waktu, "kunci = ?", (klaim.kunci,))
    return status


def _boleh_diulang(hasil: surel_resend.HasilKirim) -> bool:
    if hasil.status == surel_resend.STATUS_DITAHAN or hasil.alasan == surel_resend.ALASAN_JARINGAN:
        return True
    kode = hasil.kode_http
    return kode is not None and (kode == surel_resend.KODE_TERLALU_BANYAK or kode >= surel_resend.KODE_SERVER_MIN)


def _catat_hasil(kon, klaim: _Klaim, hasil: surel_resend.HasilKirim, waktu: str) -> str:
    if hasil.status == surel_resend.STATUS_TERKIRIM:
        return _selesai(kon, klaim, d.KIRIM_TERKIRIM, waktu)
    if not _boleh_diulang(hasil) or klaim.percobaan >= MAKS_PERCOBAAN:
        _log.warning("email orang tua gagal permanen: kode %s", hasil.kode_http)
        return _selesai(kon, klaim, d.KIRIM_GAGAL, waktu)
    # Bersyarat: berhenti atau ganti alamat saat pengiriman berlangsung tetap membatalkan.
    kon.execute("UPDATE kiriman SET berikut = ? WHERE kunci = ? AND status = ?",
                (d.geser(waktu, **JEDA_ULANG[klaim.percobaan - 1]), klaim.kunci, d.KIRIM_ANTRE))
    return d.KIRIM_ANTRE


def _masih_wali(id_akun: str, siswa_id: int) -> bool:
    """Dibaca dari DB belajar lewat koneksi singkat; DB belum ada = galat, bukan "bukan wali"."""
    if not Path(database.BAWAAN).exists():
        raise FileNotFoundError()
    with database.buka() as kon:
        return ortu.wali_dari(kon, siswa_id) == id_akun


def _status_wali(klaim: _Klaim, masih_wali: Callable) -> Optional[bool]:
    """True atau False; None bila tidak terbaca (gagal tertutup: jangan kirim dulu)."""
    if klaim.siswa_id is None:
        return False
    try:
        return bool(masih_wali(klaim.id_akun, klaim.siswa_id))
    except Exception as galat:  # noqa: BLE001 - apa pun galatnya, kabar anak tidak dikirim
        _log.warning("email orang tua, wali tidak terbaca: %s", type(galat).__name__)
        return None


def _tunda(kon, klaim: _Klaim) -> str:
    """Belum ada percobaan kirim: kembalikan hitungannya; `berikut` tetap sewa, jadi dicoba lagi nanti."""
    kon.execute("UPDATE kiriman SET percobaan = percobaan - 1 WHERE kunci = ? AND status = ?",
                (klaim.kunci, d.KIRIM_ANTRE))
    return d.KIRIM_ANTRE


def _proses(kon, klaim: _Klaim, waktu: str, transport, masih_wali: Callable) -> str:
    baris = alamat.baris(kon, klaim.id_akun)
    if not _boleh(baris, klaim, waktu):
        return _selesai(kon, klaim, d.KIRIM_BATAL, waktu)
    wali = True if klaim.jenis in _TANPA_ANAK else _status_wali(klaim, masih_wali)
    if wali is None:
        return _tunda(kon, klaim)
    if not wali:
        return _selesai(kon, klaim, d.KIRIM_BATAL, waktu)
    try:
        surel = _susun(baris, klaim)
    except ValueError as galat:
        _log.warning("email orang tua tidak bisa disusun: %s", type(galat).__name__)
        return _selesai(kon, klaim, d.KIRIM_GAGAL, waktu)
    idempotensi = hashlib.sha256(("%s|%s" % (klaim.kunci, klaim.alamat_sidik)).encode("utf-8")).hexdigest()
    hasil = surel_resend.kirim(baris.alamat, surel.subjek, surel.teks, kunci_idempotensi=idempotensi,
                               transport=transport)
    return _catat_hasil(kon, klaim, hasil, waktu)


def _kirim_antrean(waktu: str, path, transport, masih_wali: Callable) -> tuple:
    """Status akhir tiap baris yang diproses di putaran ini."""
    with d.buka_tulis(path) as kon:
        with d.transaksi(kon):
            status = [d.KIRIM_GAGAL] * _bereskan(kon, waktu)
        for _ in range(BATAS_PER_PUTARAN):
            klaim = _klaim(kon, waktu)
            if klaim is None:
                break
            status.append(_proses(kon, klaim, waktu, transport, masih_wali))
    return tuple(status)


# ── Putaran ─────────────────────────────────────────────────────────────


def putaran(kini, *, transport=None, path=None, path_auth=None, sumber_momen=None, masih_wali=None) -> HasilPutaran:
    """Satu putaran. `kini` = waktu baku UTC, datetime, atau epoch; `transport` disuntik hanya oleh tes."""
    waktu = d.ke_baku(kini)
    _aman("sapuan", lambda: sapu_terjadwal(waktu, path=path, path_auth=path_auth), None)
    if not kunci_terpasang() or not _aman("buka", lambda: d.ada_berkas(path), False):
        return HasilPutaran()
    diantrekan = _aman("antrean momen", lambda: _antrekan(waktu, path, sumber_momen or momen_berakun), 0)
    status = _aman("pengiriman", lambda: _kirim_antrean(waktu, path, transport, masih_wali or _masih_wali), (),
                   _GALAT_KIRIM)
    return HasilPutaran(diantrekan, status.count(d.KIRIM_TERKIRIM), status.count(d.KIRIM_GAGAL),
                        status.count(d.KIRIM_BATAL))


_kunci_latar = threading.Lock()
_benang: Optional[threading.Thread] = None


def _latar(kini) -> None:
    try:
        _aman("putaran latar", lambda: putaran(kini), None)
    finally:
        _kunci_latar.release()


def jalankan_latar(kini=None) -> bool:
    """Mulai satu thread daemon bila tidak ada putaran berjalan; True bila dimulai. Galat kirim tidak dilempar."""
    global _benang
    if not _kunci_latar.acquire(blocking=False):
        return False
    try:
        _benang = threading.Thread(target=_latar, args=(time.time() if kini is None else kini,),
                                   name="surel-ortu", daemon=True)
        _benang.start()
    except RuntimeError as galat:
        _kunci_latar.release()
        _log.warning("email orang tua, thread tidak bisa dimulai: %s", type(galat).__name__)
        return False
    return True

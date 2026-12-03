"""Data halaman orang tua di akun murid: hasil cek, laporan Guru terbit terbaru, laporan Peta terbit (Guru atau sistem),
status pesanan.

Semua kunci datang dari sesi server (`id_akun`, `siswa_id`), tidak pernah dari URL/form. Modul ini tidak
membaca kunci jawaban, malrule, kode diagnosis, atau kontak. Status pesanan dibaca dari ledger pesanan lewat
koneksi read-only (tanpa transaksi tulis, tanpa menghubungi penyedia pembayaran). Pengecualian: bila order sudah lunas,
`kumpulkan` memicu penerbitan laporan Peta otomatis (`peta_otomatis`, best-effort) sebelum membaca hasilnya.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
import sqlite3
from typing import Optional

import admin_store
import admin_store_core
import akses_harian
import cek_gratis
import harian_langganan_ringkas
import kode_murid
import parent_report_store
import pesanan_dasar
import peta_laporan_store
import peta_otomatis
import pesanan_status
import pesanan_transfer_tampil
import pesanan_voucher_baca

_FORMAT_WAKTU = "%Y-%m-%dT%H:%M:%S"
_LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class DataOrangTua:
    nama_anak: str
    hasil_cek: dict
    laporan: Optional[dict]
    status_pesanan: Optional[str]
    langganan: Optional[harian_langganan_ringkas.Ringkasan] = None
    harian: Optional[object] = None  # RingkasanHarian (Latihan Harian) atau None bila sakelar mati
    purna: Optional[object] = None  # KeadaanPurna (janji terbit laporan) atau None: belum lunas / purna belum dipasang
    peta: Optional[dict] = None  # laporan Peta TERBIT (isi, catatan, diterbitkan) bila order lunas; selain itu None
    nominal_bayar: Optional[int] = None  # rupiah order Peta lunas (pesanan_order.rupiah); None bila belum lunas
    kode_murid: Optional[str] = None  # kode murid permanen JM-XXX-XXX (K-C; bukan rahasia) atau None bila belum dibuat
    kelas: Optional[int] = None  # kelas sekolah anak (angka 1-6, profil belajar) untuk pesan admin; None bila belum diisi
    xp: Optional[object] = None  # `xp_level.Xp` (Fase F, sakelar `xp_level_aktif`) atau None
    pesanan_ditolak_lewat: bool = False  # kedaluwarsa setelah bukti terakhir ditolak (tampilan saja)


def _sekarang_baku() -> str:
    return datetime.now(timezone.utc).strftime(_FORMAT_WAKTU)


def _nama_anak(kon, siswa_id: int) -> str:
    baris = kon.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    return "" if baris is None else baris["nama"]


def _order_id(kon, id_akun: str, siswa_id: int) -> Optional[str]:
    """order_id milik akun ini untuk anak ini (kunci dari sesi server), atau None."""
    baris = kon.execute(
        "SELECT order_id FROM pesanan_order WHERE akun_id = ? AND siswa_id = ?", (id_akun, siswa_id)
    ).fetchone()
    return None if baris is None else baris["order_id"]


def _rupiah_order(kon, id_akun: str, siswa_id: int) -> Optional[int]:
    """Nominal order Peta milik akun ini untuk anak ini (`pesanan_order.rupiah`); None bila tak ada atau tak sah."""
    baris = kon.execute(
        "SELECT rupiah FROM pesanan_order WHERE akun_id = ? AND siswa_id = ?", (id_akun, siswa_id)
    ).fetchone()
    nilai = None if baris is None else baris["rupiah"]
    return nilai if isinstance(nilai, int) and nilai > 0 else None


def status_pesanan(id_akun: str, siswa_id: int, sekarang: Optional[str] = None) -> Optional[str]:
    """Status turunan order milik akun ini untuk anak ini, atau None (tanpa order / penyimpanan belum siap).

    Penyimpanan pesanan yang belum dipasang atau tak terbaca menyembunyikan kartu (dicatat tanpa data),
    bukan membuat halaman gagal: kartu ini hanya informasi tambahan.
    """
    try:
        with pesanan_dasar.buka(admin_store.BAWAAN) as kon:
            order_id = _order_id(kon, id_akun, siswa_id)
            if order_id is None:
                return None
            kini = _sekarang_baku() if sekarang is None else sekarang
            return pesanan_status.status_order(kon, order_id, id_akun, kini)["status"]
    except (admin_store_core.StoreBelumSiap, pesanan_dasar.PesananError, sqlite3.Error) as galat:
        _LOG.warning("status pesanan halaman orang tua tidak terbaca: %s", type(galat).__name__)
        return None


def pesanan_ditolak_lewat(id_akun: str, siswa_id: int, status: Optional[str]) -> bool:
    """True bila order Peta anak ini kedaluwarsa SETELAH bukti terakhirnya ditolak (kartu: alasan + bayar ulang).

    Hanya penanda tampilan; tak terbaca = False (kartu kedaluwarsa biasa), bukan halaman gagal.
    """
    if status != pesanan_dasar.STATUS_KEDALUWARSA:
        return False
    try:
        with pesanan_dasar.buka(admin_store.BAWAAN) as kon:
            order_id = _order_id(kon, id_akun, siswa_id)
            return order_id is not None and pesanan_transfer_tampil.ditolak_lewat_jendela(kon, order_id)
    except (admin_store_core.StoreBelumSiap, pesanan_dasar.PesananError, sqlite3.Error) as galat:
        _LOG.warning("penolakan pesanan halaman orang tua tidak terbaca: %s", type(galat).__name__)
        return False


def keadaan_purna(id_akun: str, siswa_id: int, status: Optional[str], sekarang: Optional[str] = None):
    """Keadaan purna order anak ini untuk baris janji terbit; None bila belum lunas atau purna belum dipasang."""
    if status != pesanan_dasar.STATUS_SUDAH_DIBAYAR:
        return None
    try:
        with pesanan_dasar.buka(admin_store.BAWAAN) as kon:
            order_id = _order_id(kon, id_akun, siswa_id)
    except (admin_store_core.StoreBelumSiap, pesanan_dasar.PesananError, sqlite3.Error) as galat:
        _LOG.warning("order halaman orang tua tidak terbaca: %s", type(galat).__name__)
        return None
    return None if order_id is None else pesanan_voucher_baca.keadaan_order(order_id, id_akun, sekarang)


def nominal_lunas(id_akun: str, siswa_id: int, status: Optional[str]) -> Optional[int]:
    """Nominal Peta yang sudah lunas untuk anak ini; None bila belum lunas atau penyimpanan pesanan tak terbaca."""
    if status != pesanan_dasar.STATUS_SUDAH_DIBAYAR:
        return None
    try:
        with pesanan_dasar.buka(admin_store.BAWAAN) as kon:
            return _rupiah_order(kon, id_akun, siswa_id)
    except (admin_store_core.StoreBelumSiap, pesanan_dasar.PesananError, sqlite3.Error) as galat:
        _LOG.warning("nominal pesanan halaman orang tua tidak terbaca: %s", type(galat).__name__)
        return None


def peta_terbit(kon, siswa_id: int, status: Optional[str]) -> Optional[dict]:
    """Laporan Peta TERBIT anak ini (Guru atau sistem), hanya bila status pesanannya sudah_dibayar; selain itu None.

    Belum lunas, ditahan, atau dikembalikan tidak membaca laporan sama sekali. Isi rusak atau penyimpanan tak
    terbaca menyembunyikan blok (dicatat tanpa data), bukan membuat halaman gagal. `oleh_sistem` = True bila laporan
    terbit oleh sistem; tidak memuat nama atau akun Guru.
    """
    return _tandai_sumber_peta(kon, siswa_id, _baca_peta_terbit(kon, siswa_id, status))


def _baca_peta_terbit(kon, siswa_id: int, status: Optional[str]) -> Optional[dict]:
    """Isi laporan TERBIT dari penyimpanan tanpa penanda sumber; status selain sudah_dibayar tidak membaca apa pun."""
    if status != pesanan_dasar.STATUS_SUDAH_DIBAYAR:
        return None
    try:
        return peta_laporan_store.terbit_terakhir(kon, siswa_id)
    except (ValueError, sqlite3.Error) as galat:
        _LOG.warning("laporan peta halaman orang tua tidak terbaca: %s", type(galat).__name__)
        return None


def _tandai_sumber_peta(kon, siswa_id: int, hasil: Optional[dict]) -> Optional[dict]:
    """Salinan hasil dengan kunci `oleh_sistem` (True bila terbit oleh sistem); None tetap None. Tanpa akun Guru."""
    if hasil is None:
        return None
    return {**hasil, "oleh_sistem": peta_otomatis.oleh_sistem(kon, siswa_id)}


def langganan(kon, siswa_id: int, sekarang: str) -> Optional[harian_langganan_ringkas.Ringkasan]:
    """Ringkasan langganan Latihan Harian anak ini; None bila sakelar LATIHAN_HARIAN mati (tanpa kartu dan banner)."""
    if not akses_harian.aktif():
        return None
    return harian_langganan_ringkas.ringkasan(kon, siswa_id, sekarang)


def _nilai_bila_sudah_kumpul(kon, id_akun: str, siswa_id: int, sekarang: Optional[str]) -> None:
    """Nilai cek anak yang sudah dikumpulkan tetapi skornya masih kosong (data lama atau balapan).

    Hanya berjalan bila status `belum_selesai`, jadi tampilan biasa tidak mengambil kunci tulis.
    Idempoten; gagal menilai dicatat tanpa data dan halaman tetap tampil (belum selesai).
    """
    if cek_gratis.hasil_siswa(kon, id_akun, siswa_id)["status"] != "belum_selesai":
        return
    try:
        if not kon.in_transaction:
            kon.execute("BEGIN IMMEDIATE")
        cek_gratis.selesaikan_jika_siap(kon, id_akun, _sekarang_baku() if sekarang is None else sekarang)
    except (ValueError, sqlite3.Error) as galat:
        _LOG.warning("penilaian cek halaman orang tua gagal: %s", type(galat).__name__)
        if kon.in_transaction:
            kon.rollback()


def _commit_bila_menggantung(kon) -> None:
    """Commit penilaian cek yang masih menggantung sebelum pemicu Peta (pemicu butuh koneksi tanpa transaksi).

    Galat commit dicatat tanpa data; koneksi tetap dalam transaksi, jadi pemicu melewati diri dengan hasil GAGAL.
    """
    if not kon.in_transaction:
        return
    try:
        kon.commit()
    except sqlite3.Error as galat:
        _LOG.warning("commit penilaian cek halaman orang tua gagal: %s", type(galat).__name__)


def _terbitkan_bila_lunas(kon, id_akun: str, siswa_id: int, status: Optional[str], sekarang: Optional[str]) -> None:
    """Pemicu Peta jalur halaman orang tua: hanya untuk order sudah_dibayar; best-effort, tanpa efek lain."""
    if status != pesanan_dasar.STATUS_SUDAH_DIBAYAR:
        return
    _commit_bila_menggantung(kon)
    peta_otomatis.pastikan_untuk_siswa(kon, id_akun, siswa_id, sekarang)


def _kelas_anak(kon, siswa_id: int) -> Optional[int]:
    """Kelas sekolah anak sesi ini (angka saja); selain angka = None. Dibaca dari profil belajar, bukan kontak."""
    import cek_status
    kelas = cek_status.kelas_anak(kon, siswa_id)
    return kelas if type(kelas) is int else None


def kumpulkan(kon, id_akun: str, siswa_id: int, sekarang: Optional[str] = None, *,
              baca_saja: bool = False) -> DataOrangTua:
    """Isi halaman untuk anak sesi ini; `kon` ber-row_factory Row (database.buka).

    `kon` harus koneksi tulis: cek yang sudah dikumpulkan tetapi belum bernilai dinilai dulu. Order sudah lunas
    memicu penerbitan laporan Peta otomatis sebelum laporan dan purna dibaca.
    `baca_saja=True` (halaman tautan tanpa login) melewati kedua penulisan itu: tanpa penilaian dan tanpa
    penerbitan Peta otomatis. Laporan Peta yang belum pernah terbit tidak diterbitkan lewat jalur ini.
    """
    import harian_http  # F4: ringkasan Latihan Harian; None bila sakelar LATIHAN_HARIAN mati
    if not baca_saja:
        _nilai_bila_sudah_kumpul(kon, id_akun, siswa_id, sekarang)
    status = status_pesanan(id_akun, siswa_id, sekarang)
    if not baca_saja:
        _terbitkan_bila_lunas(kon, id_akun, siswa_id, status, sekarang)
    return DataOrangTua(
        nama_anak=_nama_anak(kon, siswa_id),
        hasil_cek=cek_gratis.hasil_siswa(kon, id_akun, siswa_id),
        laporan=parent_report_store.terbit_terbaru(kon, siswa_id),
        status_pesanan=status,
        pesanan_ditolak_lewat=pesanan_ditolak_lewat(id_akun, siswa_id, status),
        langganan=langganan(kon, siswa_id, _sekarang_baku() if sekarang is None else sekarang),
        harian=harian_http.ringkasan_untuk_orang_tua(kon, siswa_id),
        xp=harian_http.xp_untuk_orang_tua(kon, siswa_id),
        purna=keadaan_purna(id_akun, siswa_id, status, sekarang),
        peta=peta_terbit(kon, siswa_id, status),
        nominal_bayar=nominal_lunas(id_akun, siswa_id, status),
        kode_murid=kode_murid.ambil(kon, siswa_id),
        kelas=_kelas_anak(kon, siswa_id),
    )

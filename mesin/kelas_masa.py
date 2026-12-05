"""Masa berlaku Paket Belajar per anak untuk kartu tagihan dan banner perpanjang di halaman orang tua (BACA-SAJA).

Keputusan Pemilik 25 Nov 2026: perpanjangan paket kelas bulanan (Private/Mini) hanya memakai tagihan dan notifikasi
di dalam aplikasi. Masa diturunkan dari `kelas_akses` (sumber masa aktif); tidak ada baris yang ditulis di sini.
Kartu tagihan empat keadaan mengikuti mockup 30 Nov 2026 (`tagihan_tampil`).

Aturan:

- Masa paket = `MAX(berakhir)` akses milik akun pembeli untuk (anak, paket). Perpanjangan yang sudah disetujui tetapi
  belum mulai ikut terhitung lewat MAX, sehingga tidak memicu banner (perilaku yang diinginkan).
- Akun SELALU ikut di kueri: akses atau order milik akun lain tidak pernah terbaca (sama seperti tidak ada).
- Paket dengan order TERBUKA (belum bayar, menunggu, atau ditolak) untuk anak itu DILEWATI: pembeli sedang
  memperpanjang, jadi tidak ada entri dan tidak ada banner untuk paket tersebut.
- Paket yang berakhir lebih awal daripada paket lain milik anak yang sama dilewati (anak yang pindah paket tidak
  mendapat banner "berakhir" untuk paket lamanya).
- Paket tanpa akses dilewati. Urutan hasil mengikuti katalog.
- Paket yang refundnya sudah berlaku (`pengembalian_kelas`) dilewati: paket dicabut, bukan masa berjalan.
- `sisa_hari` dibulatkan ke atas (0 bila sudah berakhir). Status: `habis` bila sisa 0, `segera` bila sisa
  1..HARI_PENGINGAT, selain itu `aktif`.
- Modul ini tidak mengimpor domain harian; alat waktu dan validasi dari `kelas_dasar` dan `pesanan_dasar`.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple

import kelas_dasar as k
import kelas_status as ks
import paket_belajar_katalog as katalog
import pengembalian_kelas_baca as pkb
import pesanan_dasar as d

HARI_PENGINGAT = 3
DETIK_PER_HARI = 86_400
FORMAT_WAKTU = "%Y-%m-%dT%H:%M:%S"
STATUS_AKTIF = "aktif"
STATUS_SEGERA = "segera"
STATUS_HABIS = "habis"

_SQL_BERAKHIR = ("SELECT MAX(a.berakhir) FROM kelas_akses a JOIN kelas_order o ON o.id=a.order_id "
                 "WHERE o.akun_id=? AND a.siswa_id=? AND o.paket=?")
_SQL_BERAKHIR_SEMUA_PAKET = ("SELECT MAX(a.berakhir) FROM kelas_akses a JOIN kelas_order o ON o.id=a.order_id "
                             "WHERE o.akun_id=? AND a.siswa_id=?")
# Jumlah order lunas (akses tertulis) milik akun/anak ini yang lebih awal dari order sekarang: nomor paket = +1.
_PREDIKAT_LUNAS = "EXISTS(SELECT 1 FROM kelas_verifikasi v WHERE v.order_id=o.id AND v.keputusan='setuju')"
_SQL_LUNAS_SEBELUM = ("SELECT COUNT(*) FROM kelas_order o WHERE o.akun_id=? AND o.siswa_id=? AND o.rowid<? "
                      "AND " + _PREDIKAT_LUNAS)
# Order lunas ke-(OFFSET+1) menurut urutan order: paket sebelumnya dari paket bernomor OFFSET+2 (4e-4).
_SQL_PAKET_LUNAS_KE = ("SELECT o.paket FROM kelas_order o WHERE o.akun_id=? AND o.siswa_id=? AND "
                       + _PREDIKAT_LUNAS + " ORDER BY o.rowid LIMIT 1 OFFSET ?")
_SQL_ORDER_TAMPIL = ("SELECT rowid AS urut,id,paket,kedaluwarsa FROM kelas_order WHERE akun_id=? AND siswa_id=? "
                     "ORDER BY rowid DESC")
_SQL_AKSES = "SELECT mulai FROM kelas_akses WHERE order_id=?"
_SQL_BUKTI_TERAKHIR = "SELECT MAX(diunggah) FROM kelas_bukti WHERE order_id=?"


@dataclass(frozen=True)
class KartuTagihan:
    """Satu kartu tagihan paket di halaman orang tua (mockup 30 Nov 2026: empat keadaan).

    `status` memakai status turunan `kelas_status`; `aktif` hanya dipakai untuk paket lanjutan yang sudah lunas tetapi
    belum mulai (kartu "Lunas"). Paket yang sudah berjalan tidak punya kartu (masa aktifnya tampil di kartu les).
    """
    kode_paket: str
    nama: str
    nomor_paket: int
    status: str
    kedaluwarsa: str
    nominal: int
    total: int
    alasan_tolak: Optional[str] = None
    diunggah: Optional[str] = None
    mulai: Optional[str] = None


@dataclass(frozen=True)
class MasaPaket:
    kode_paket: str
    nama: str
    berakhir: str
    sisa_hari: int
    status: str


def _sisa_hari(berakhir: str, kini: str) -> int:
    """Hari tersisa dibulatkan ke atas; 0 bila `berakhir` sudah lewat atau tepat `kini`."""
    selisih = (datetime.strptime(berakhir, FORMAT_WAKTU) - datetime.strptime(kini, FORMAT_WAKTU)).total_seconds()
    if selisih <= 0:
        return 0
    return math.ceil(selisih / DETIK_PER_HARI)


def _status(sisa: int) -> str:
    if sisa == 0:
        return STATUS_HABIS
    return STATUS_SEGERA if sisa <= HARI_PENGINGAT else STATUS_AKTIF


def _dengan_belum_direfund(kon, sql: str, parameter: tuple, kini: Optional[str]) -> Tuple[str, tuple]:
    """Tambahkan pengecualian paket direfund bila `kini` diberikan; None = riwayat (tanpa pengecualian)."""
    if kini is None:
        return sql, parameter
    klausa, par = pkb.filter_belum_direfund(kon, "a.order_id", kini)
    return sql + klausa, parameter + par


def _berakhir_terakhir(kon, akun_id: str, siswa_id: int, kode_paket: str, kini: Optional[str] = None) -> Optional[str]:
    sql, parameter = _dengan_belum_direfund(kon, _SQL_BERAKHIR, (akun_id, siswa_id, kode_paket), kini)
    baris = kon.execute(sql, parameter).fetchone()
    return baris[0]


def pernah_aktif(kon, akun_id: str, siswa_id: int, kode_paket: str) -> bool:
    """Akun ini pernah punya akses paket itu untuk anak ini (tagihan baru = paket lanjutan). SELECT saja."""
    return _berakhir_terakhir(kon, akun_id, siswa_id, kode_paket) is not None


def _masa_paket(kon, akun_id: str, siswa_id: int, paket: katalog.PaketBelajar, kini: str,
                akhir_semua_paket: Optional[str]) -> Optional[MasaPaket]:
    """Masa satu paket, atau None bila tak ada akses, ada order terbuka, atau anak punya paket lain yang lebih akhir."""
    if ks.order_terbuka(kon, akun_id, siswa_id, paket.kode, kini) is not None:
        return None
    berakhir = _berakhir_terakhir(kon, akun_id, siswa_id, paket.kode, kini)
    if berakhir is None or berakhir < akhir_semua_paket:
        return None
    sisa = _sisa_hari(berakhir, kini)
    return MasaPaket(paket.kode, paket.nama, berakhir, sisa, _status(sisa))


def tagihan_tampil(kon, akun_id: str, siswa_id: int, sekarang) -> Tuple[KartuTagihan, ...]:
    """Kartu tagihan halaman orang tua: empat keadaan mockup 30 Nov 2026, satu kartu per paket, terbaru dulu.

    - `belum_bayar`, `menunggu` (bukti diperiksa), dan `ditolak` (perlu unggah ulang) selalu tampil;
    - `aktif` hanya tampil sebagai kartu "Lunas" bila aksesnya BELUM mulai (paket lanjutan); paket yang sudah berjalan
      tidak punya kartu karena masa aktifnya tampil di kartu les;
    - kedaluwarsa/dibatalkan tidak tampil. Hanya order TERBARU per paket yang dinilai, dan akun selalu ikut di kueri
      (order akun lain tidak pernah terbaca). Tanpa tulis.
    """
    d.periksa_koneksi(kon)
    d.periksa_akun_id(akun_id)
    k.periksa_siswa_id(siswa_id)
    kini = k.ke_baku(sekarang)
    terlihat = set()
    hasil = []
    for order in kon.execute(_SQL_ORDER_TAMPIL, (akun_id, siswa_id)).fetchall():
        if order["paket"] in terlihat:
            continue
        terlihat.add(order["paket"])
        fakta = ks.fakta_order(kon, order["id"])
        status = ks.status_dari(order, fakta, kini)
        akses = kon.execute(_SQL_AKSES, (order["id"],)).fetchone()
        if status == k.STATUS_AKTIF:
            if akses is None or akses["mulai"] <= kini:
                continue
        elif status not in (k.STATUS_BELUM_BAYAR, k.STATUS_MENUNGGU, k.STATUS_DITOLAK):
            continue
        tagihan = ks.baris_tagihan(kon, order["id"])
        if tagihan is None:
            continue
        nomor = 1 + kon.execute(_SQL_LUNAS_SEBELUM, (akun_id, siswa_id, order["urut"])).fetchone()[0]
        diunggah = kon.execute(_SQL_BUKTI_TERAKHIR, (order["id"],)).fetchone()[0]
        hasil.append(KartuTagihan(
            order["paket"], katalog.ambil(order["paket"]).nama, nomor, status, order["kedaluwarsa"],
            tagihan["nominal"], tagihan["total_transfer"],
            fakta.alasan if status == k.STATUS_DITOLAK else None, diunggah,
            None if akses is None else akses["mulai"]))
    return tuple(hasil)


@dataclass(frozen=True)
class Pindah:
    """Banner pindah paket (4e-4): paket terbaru beda jenis dari paket sebelumnya, dengan nomor paket terbaru."""
    nama_paket: str
    nomor: int


def paket_sebelumnya(kon, akun_id: str, siswa_id: int, nomor: int) -> Optional[str]:
    """Kode paket lunas tepat sebelum paket bernomor `nomor` (nomor = 1 + jumlah lunas sebelumnya); None bila paket pertama."""
    if nomor < 2:
        return None
    baris = kon.execute(_SQL_PAKET_LUNAS_KE, (akun_id, siswa_id, nomor - 2)).fetchone()
    return None if baris is None else baris["paket"]


def pindah_paket(kon, akun_id: str, siswa_id: int, tagihan: Tuple[KartuTagihan, ...]) -> Optional[Pindah]:
    """Paket tagihan terbaru (nomor terbesar) bila jenisnya beda dari paket sebelumnya; None bila tidak pindah."""
    if not tagihan:
        return None
    terbaru = max(tagihan, key=lambda t: t.nomor_paket)
    sebelumnya = paket_sebelumnya(kon, akun_id, siswa_id, terbaru.nomor_paket)
    if sebelumnya is None or sebelumnya == terbaru.kode_paket:
        return None
    return Pindah(terbaru.nama, terbaru.nomor_paket)


def masa_paket_anak(kon, akun_id: str, siswa_id: int, sekarang) -> Tuple[MasaPaket, ...]:
    """Masa tiap paket katalog yang punya akses milik `akun_id` untuk `siswa_id` dan tidak sedang diperpanjang."""
    d.periksa_koneksi(kon)
    d.periksa_akun_id(akun_id)
    k.periksa_siswa_id(siswa_id)
    kini = k.ke_baku(sekarang)
    sql, parameter = _dengan_belum_direfund(kon, _SQL_BERAKHIR_SEMUA_PAKET, (akun_id, siswa_id), kini)
    akhir_semua = kon.execute(sql, parameter).fetchone()[0]
    masa = (_masa_paket(kon, akun_id, siswa_id, paket, kini, akhir_semua) for paket in katalog.DAFTAR_PAKET)
    return tuple(m for m in masa if m is not None)

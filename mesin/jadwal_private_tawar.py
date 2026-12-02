"""Tawaran jam lain untuk pola Private orang tua (admin, BACA-SAJA): chip jam kosong guru dan teks pesan WhatsApp.

Tidak menulis apa pun (tanpa tabel baru, tanpa penanda terkirim, tanpa momen antrean). Pola 'diajukan' orang tua
(2 hari + 1 jam) yang jamnya tidak bisa dipenuhi ditawari jam lain pada DUA HARI YANG SAMA. Chip = salah satu `dsr.JAM_BOLEH`
selain jam pola yang, untuk guru pilihan, memenuhi semua syarat berikut (sama dengan yang akan diperiksa saat orang tua
mengajukan ulang dan admin menyetujui): delapan pertemuan dari tanggal usulan terdekat (>= 24 jam) tidak beririsan dengan
sesi guru itu, seluruhnya di dalam masa akses paket, dan bila guru punya jadwal tetap aktif seluruhnya di dalam jam tetap.
Isian admin TIDAK dipercaya: `pilih_chip` menghitung ulang chip dan menolak jam yang bukan salah satunya.
Balasan orang tua = ajukan pola baru lewat alur yang sudah ada.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Mapping, Optional, Tuple

import guru_jadwal_tetap_peringatan as tetap
import jadwal_dasar as jd
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_private_pola as jpp
import jadwal_private_pola_aturan as aturan
import kelas_status as ks
import kontak_akun
import paket_belajar_katalog as katalog
import schema_jadwal
import wa_antrean
import wa_templat

PESAN_BUKAN_CHIP = "jam bukan salah satu jam kosong guru ini"
PESAN_GURU = "guru tidak sah"
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
         "November", "Desember")
# Hanya {nama} dan {url} yang ditafsirkan (`wa_templat.isi`); sisanya teks tetap yang dibentuk kode ini.
_AWAL = "Halo Ayah/Bunda {nama}, jam les {nama} yang diajukan (%s) belum bisa kami penuhi. Kami menawarkan %s, mulai %s."
_AKHIR_URL = " Kalau cocok, ajukan jam ini lewat halaman orang tua: {url}"
_AKHIR_TANPA_URL = " Kalau cocok, ajukan jam ini lewat halaman orang tua ya."


@dataclass(frozen=True)
class Chip:
    """Satu jam tawaran: jam WIB, tanggal mulai usulan (WIB, YYYY-MM-DD), dan delapan waktu baku UTC pertemuannya."""

    jam: str
    tanggal_mulai: str
    pertemuan: Tuple[str, ...]


@dataclass(frozen=True)
class Penerima:
    """Data pesan untuk satu order: nama anak, nomor WhatsApp orang tua (atau None), tautan halaman orang tua (atau None)."""

    nama: str
    wa: Optional[str]
    url: Optional[str]


def _baca_pola_ada(kon, pid) -> Optional[aturan.Pola]:
    if not dsr.ada_tabel(kon, jpp.TABEL):
        return None
    try:
        return jpp.baca_pola(kon, pid)
    except jd.JadwalTidakDitemukan:
        return None


def _pastikan_diajukan(pola: Optional[aturan.Pola]) -> aturan.Pola:
    if pola is None:
        raise jd.JadwalTidakDitemukan()
    if pola.status != jpp.STATUS_DIAJUKAN:
        raise jd.JadwalKonflik(jpp.PESAN_SUDAH_DIPUTUSKAN)
    return pola


def pola_diajukan(pola_id, path=None) -> aturan.Pola:
    """Pola yang masih diajukan. Tidak ada = JadwalTidakDitemukan; sudah diputuskan = JadwalKonflik. Hanya membaca."""
    pid = dsr.periksa_id(pola_id, "pola")
    return _pastikan_diajukan(dsr.dengan_baca(path, lambda kon: _baca_pola_ada(kon, pid), None))


def pola_diajukan_dalam(kon, pola_id) -> aturan.Pola:
    """Sama dengan pola_diajukan, tetapi dibaca dalam koneksi yang sudah ada (transaksi tulis pemanggil)."""
    return _pastikan_diajukan(_baca_pola_ada(kon, dsr.periksa_id(pola_id, "pola")))


def periksa_guru(guru_id, guru_sah: Mapping[str, str]) -> str:
    """Guru harus akun guru aktif (kunci `guru_sah`); selain itu ValueError."""
    if type(guru_id) is not str or guru_id not in guru_sah:
        raise ValueError(PESAN_GURU)
    return guru_id


def _bentrok(sesi, guru: str, pertemuan: Tuple[str, ...], menit: int) -> bool:
    for s in sesi:
        if s["guru"] != guru:
            continue
        akhir_sesi = bc.geser_menit(s["mulai"], int(s["menit"]))
        if any(s["mulai"] < bc.geser_menit(waktu, menit) and akhir_sesi > waktu for waktu in pertemuan):
            return True
    return False


def _luar_jam(linimasa, pertemuan: Tuple[str, ...], menit: int) -> bool:
    if linimasa is None:
        return False
    sesi = [{"mulai": waktu, "menit": menit} for waktu in pertemuan]
    return any(item[tetap.KUNCI_LUAR_JAM] for item in tetap.tandai_dengan_blok(sesi, linimasa))


def _chip(kon, pola: aturan.Pola, guru: str, jam: str, kini: str, batas: str, linimasa, menit: int) -> Optional[Chip]:
    try:
        tanggal = aturan.tanggal_mulai_default(kini, pola.hari_a, pola.hari_b, jam)
        pertemuan = aturan.rencana_pertemuan(tanggal, jam, pola.hari_a, pola.hari_b, kini)
    except jd.JadwalTidakSah:
        return None
    if pertemuan[-1] > batas or _luar_jam(linimasa, pertemuan, menit):
        return None
    sesi = bc.sesi_guru(kon, {guru}, bc.geser_menit(pertemuan[0], -bc.DURASI_MAKS_MENIT),
                        bc.geser_menit(pertemuan[-1], menit))
    if _bentrok(sesi, guru, pertemuan, menit):
        return None
    return Chip(jam, tanggal, pertemuan)


def kandidat(kon_admin, pola: aturan.Pola, guru: str, kini: str, linimasa) -> Tuple[Chip, ...]:
    """Jam kosong guru untuk pola ini (lihat dokumen modul). Order tidak aktif/sudah berjadwal/terhalang = kosong."""
    fakta = bc.fakta_order(kon_admin, pola.order_id, kini)
    if not fakta.aktif or fakta.berjadwal or fakta.terhalang or fakta.batas is None or kini >= fakta.batas:
        return ()
    menit = katalog.ambil(schema_jadwal.KODE_PAKET_PRIVATE).menit
    hasil = (_chip(kon_admin, pola, guru, jam, kini, fakta.batas, linimasa, menit)
             for jam in dsr.JAM_BOLEH if jam != pola.jam)
    return tuple(chip for chip in hasil if chip is not None)


def pilih_chip(kon_admin, pola: aturan.Pola, guru: str, jam, kini: str, linimasa) -> Chip:
    """Chip untuk `jam` isian; bukan salah satu chip yang dihitung ulang server = JadwalTidakSah."""
    if type(jam) is not str:
        raise jd.JadwalTidakSah(PESAN_BUKAN_CHIP)
    for chip in kandidat(kon_admin, pola, guru, kini, linimasa):
        if chip.jam == jam:
            return chip
    raise jd.JadwalTidakSah(PESAN_BUKAN_CHIP)


def penerima(kon_belajar, kon_admin, order_id: str) -> Optional[Penerima]:
    """Nama anak, nomor WA orang tua, dan tautan halaman orang tua untuk order; None bila order/anak tidak ada.

    Pola yang sama dengan antrean WA (`wa_antrean._lengkapi`): nomor hanya dari `kontak_akun`, tautan hanya dari handle
    tersimpan (tidak pernah dibuat/diputar di sini).
    """
    order = ks.baris_order(kon_admin, order_id)
    if order is None:
        return None
    siswa_id = int(order["siswa_id"])
    anak = kon_belajar.execute("SELECT nama FROM siswa WHERE id=?", (siswa_id,)).fetchone()
    if anak is None:
        return None
    akun = order["akun_id"] or wa_antrean.akun_anak(kon_belajar, siswa_id)
    kontak = None
    if akun:
        try:
            kontak = kontak_akun.ambil(kon_belajar, akun)
        except ValueError:
            kontak = None
    return Penerima(anak["nama"], kontak["wa"] if kontak else None, wa_antrean.url_tautan(siswa_id))


def tanggal_teks(tanggal_iso: str) -> str:
    tanggal = date.fromisoformat(tanggal_iso)
    return "%d %s %d" % (tanggal.day, BULAN[tanggal.month - 1], tanggal.year)


def susun_pesan(pola: aturan.Pola, chip: Chip, penerima_: Penerima) -> str:
    """Teks pesan tawaran. Nama anak dan tautan disisipkan sebagai nilai (tidak ditafsirkan ulang)."""
    templat = _AWAL % (aturan.teks_pola(pola.hari_a, pola.hari_b, pola.jam),
                       aturan.teks_pola(pola.hari_a, pola.hari_b, chip.jam), tanggal_teks(chip.tanggal_mulai))
    templat += _AKHIR_URL if penerima_.url else _AKHIR_TANPA_URL
    return wa_templat.isi(templat, {"nama": penerima_.nama, "url": penerima_.url or ""})


def tautan_wa(penerima_: Penerima, teks: str) -> Optional[str]:
    """wa.me dengan teks, hanya bila nomor dan tautan halaman orang tua ada (sama dengan antrean WA)."""
    if not penerima_.wa or not penerima_.url:
        return None
    return wa_antrean.tautan_wa(penerima_.wa, teks)

"""Serah-terima jadwal sebelum guru dinonaktifkan (admin, P9-4 / KP-35). Tanpa skema; hanya jadwal yang BELUM mulai.

Item = yang masih dipegang guru dan belum mulai:
- Private: order yang pemiliknya guru ini (guru hasil ganti guru terbaru, selain itu guru penempatan; sama dengan
  `guru_murid_baca`) dan masih punya pertemuan belum mulai. Pindah = `guru_izin.tetapkan_banyak` (cara ganti_guru) hanya pada
  pertemuan belum mulai, SATU transaksi per order. Riwayat, honor, dan pertemuan yang sudah lewat tetap milik guru lama.
- Mini: kelompok yang guru_id-nya guru ini dan masih punya pertemuan belum mulai. TIDAK dipindah otomatis (keputusan
  2 Des 2026): mengganti guru kelompok menggeser atribusi honor sesi lalu; admin memakai Ubah kelompok. Hanya ditampilkan.
- `sisa_sesi`: pertemuan belum mulai yang guru efektifnya guru ini tetapi bukan bagian item di atas (pengganti izin satu
  kali, order tidak aktif). Menahan nonaktif juga; diselesaikan lewat Ketersediaan guru.
Guru tujuan dihitung ulang di server tiap kali: guru aktif, bukan guru asal, kosong di SEMUA pertemuan item, cocok kelas.
Modul ini hanya MEMBACA dari koneksi admin yang diberi; satu-satunya tulis = `guru_izin.tetapkan_banyak`.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Dict, List, Mapping, Optional, Tuple

import guru_izin
import guru_kelas
import guru_murid_baca
import jadwal_dasar as jd
import kapasitas
import kapasitas_baca as kb

JENIS_PRIVATE, JENIS_MINI = "private", "mini"
BATAS_AKHIR = kapasitas.ke_baku_wib(date(2100, 1, 1), 0)
PESAN_SUDAH_PINDAH = "item sudah tidak dipegang guru ini"
PESAN_TUJUAN = "guru tujuan tidak sah"
PESAN_TUJUAN_TIDAK_KOSONG = "guru tujuan tidak kosong di semua pertemuan"
PESAN_RIWAYAT = "riwayat ganti guru tidak terbaca"
PESAN_MEMEGANG = "guru masih memegang jadwal yang belum mulai"


class MasihMemegang(Exception):
    """Guru masih memegang jadwal belum mulai: nonaktif ditahan (409)."""


class RiwayatTakTerbaca(Exception):
    """Riwayat ganti guru tidak terbaca: pemilik order tidak bisa dipastikan (fail-closed, 503)."""


@dataclass(frozen=True)
class Item:
    jenis: str
    ref: str                                        # order_id (Private) / kelompok_id (Mini)
    pertemuan: Tuple[Tuple[int, str, int], ...]     # (id, mulai, menit) belum mulai, urut waktu
    siswa_id: Optional[int] = None                  # Private
    nama_kelompok: str = ""                         # Mini
    anggota: int = 0                                # Mini
    calon: Tuple[str, ...] = ()                     # Private: guru tujuan sah (urut id)
    saran: Optional[str] = None


@dataclass(frozen=True)
class Serah:
    items: Tuple[Item, ...]
    sisa_sesi: int

    @property
    def memegang(self) -> bool:
        return bool(self.items) or self.sisa_sesi > 0


def _sesi_belum_mulai(kon, kini: str) -> List[dict]:
    return [s for s in kb.sesi_dari_kon(kon, kini, BATAS_AKHIR) if s["mulai"] > kini]


def _tiga(ss: List[dict]) -> Tuple[Tuple[int, str, int], ...]:
    return tuple((int(s["id"]), s["mulai"], int(s["menit"])) for s in sorted(ss, key=lambda s: (s["mulai"], s["id"])))


def _siswa_per_order(kon, order_ids) -> Dict[str, int]:
    ids = sorted(order_ids)
    if not ids:
        return {}
    return {b[0]: int(b[1]) for b in kon.execute(
        "SELECT id, siswa_id FROM kelas_order WHERE id IN (%s)" % ",".join("?" * len(ids)), ids)}


def _info_kelompok(kon, kelompok_ids) -> Dict[str, Tuple[str, int]]:
    ids = sorted(kelompok_ids)
    if not ids:
        return {}
    return {b[0]: (b[1], int(b[2])) for b in kon.execute(
        "SELECT k.id, k.nama, (SELECT COUNT(*) FROM jadwal_penempatan p WHERE p.kelompok_id=k.id) FROM jadwal_kelompok k "
        "WHERE k.id IN (%s)" % ",".join("?" * len(ids)), ids)}


def _calon(kon, peta, item_sesi, order_id: str, guru_id: str, guru_sah: Mapping[str, str], rentang) -> Tuple[str, ...]:
    menit = max(m for _i, _w, m in item_sesi)
    kosong = kapasitas.guru_kosong_semua(peta, [w for _i, w, _m in item_sesi], menit)
    kelas = guru_kelas.kelas_order(kon, order_id)
    return tuple(sorted(g for g in kosong if g != guru_id and g in guru_sah and guru_kelas.cocok(rentang, g, kelas)))


def _saran(peta, calon: Tuple[str, ...], item_sesi) -> Optional[str]:
    """Guru dengan jam kosong tersedikit pada pekan pertemuan pertama (aturan sama dengan `kapasitas.pilih_guru`)."""
    if not calon:
        return None
    senin = kapasitas.senin_dari(jd.tanggal_wib(item_sesi[0][1]))

    def sisa(guru: str) -> int:
        total, terisi = kapasitas.menit_pekan(peta, guru, senin)
        return total - terisi
    return min(calon, key=lambda g: (sisa(g), g))


AWAL_RIWAYAT = kapasitas.ke_baku_wib(date(2000, 1, 1), 0)


def terakhir_mengajar(kon, guru_id: str, kini: str) -> Optional[str]:
    """Waktu mulai pertemuan terakhir yang SUDAH mulai, tidak dibatalkan, dan guru efektifnya guru ini; None bila belum
    pernah. Sumber sama dengan kapasitas (pengganti/ganti guru diterapkan). Hanya membaca."""
    # Batas atas sesi_dari_kon eksklusif: `kini` + 1 detik agar pertemuan tepat di `kini` ikut. Batas sebenarnya
    # tetap filter <= kini (pertemuan sesudah `kini` belum terjadi); bentuk teks ISO sama, jadi urutan teks aman.
    akhir = (datetime.fromisoformat(kini) + timedelta(seconds=1)).isoformat(timespec="seconds")
    lewat = [s["mulai"] for s in kb.sesi_dari_kon(kon, AWAL_RIWAYAT, akhir)
             if s["guru"] == guru_id and s["mulai"] <= kini]
    return max(lewat) if lewat else None


def baca_serah(kon, guru_id: str, kini: str, guru_sah: Mapping[str, str]) -> Serah:
    """Item yang masih dipegang guru dan belum mulai, lengkap dengan guru tujuan yang sah. Hanya membaca."""
    ganti = guru_murid_baca.guru_ganti_per_order(kon)
    if ganti is None:
        raise RiwayatTakTerbaca(PESAN_RIWAYAT)
    sesi = _sesi_belum_mulai(kon, kini)
    per_order: Dict[str, List[dict]] = {}
    per_kelompok: Dict[str, List[dict]] = {}
    for s in sesi:
        (per_order if s["order_id"] else per_kelompok).setdefault(s["order_id"] or s["kelompok_id"], []).append(s)
    milik_order = {oid: ss for oid, ss in per_order.items() if ganti.get(oid, ss[0]["guru_asal"]) == guru_id}
    milik_kel = {kid: ss for kid, ss in per_kelompok.items() if ss[0]["guru_asal"] == guru_id}
    tertangani = {int(s["id"]) for ss in list(milik_order.values()) + list(milik_kel.values()) for s in ss}
    sisa = sum(1 for s in sesi if s["guru"] == guru_id and int(s["id"]) not in tertangani)
    items: List[Item] = []
    if milik_order:
        waktu = [s["mulai"] for ss in milik_order.values() for s in ss]
        peta, _gm, _s = kb.baca(jd.tanggal_wib(min(waktu)), jd.tanggal_wib(max(waktu)) + timedelta(days=1), kon=kon)
        rentang = guru_kelas.rentang_semua()
        siswa = _siswa_per_order(kon, milik_order)
        for oid, ss in sorted(milik_order.items(), key=lambda kv: min(s["mulai"] for s in kv[1])):
            tiga = _tiga(ss)
            calon = _calon(kon, peta, tiga, oid, guru_id, guru_sah, rentang)
            items.append(Item(JENIS_PRIVATE, oid, tiga, siswa_id=siswa.get(oid), calon=calon,
                              saran=_saran(peta, calon, tiga)))
    info = _info_kelompok(kon, milik_kel)
    for kid, ss in sorted(milik_kel.items(), key=lambda kv: min(s["mulai"] for s in kv[1])):
        nama, anggota = info.get(kid, ("Kelompok Mini", 0))
        items.append(Item(JENIS_MINI, kid, _tiga(ss), nama_kelompok=nama, anggota=anggota))
    return Serah(tuple(items), sisa)


def pindah_private(kon, guru_id: str, order_id, tujuan, oleh: str, kini: str, guru_sah: Mapping[str, str]) -> int:
    """Pindahkan SATU order Private (pertemuan belum mulai) ke `tujuan`; satu transaksi. Hasil = jumlah pertemuan pindah.

    Tujuan tak sah (bukan teks, bukan guru aktif, atau guru asal) = ValueError; bukan salah satu calon yang dihitung
    ulang = JadwalKonflik; order sudah tidak dipegang guru ini = JadwalKonflik. Tidak ada tulis bila salah satunya terjadi.
    """
    if type(tujuan) is not str or tujuan == guru_id or tujuan not in guru_sah:
        raise ValueError(PESAN_TUJUAN)
    item = next((i for i in baca_serah(kon, guru_id, kini, guru_sah).items
                 if i.jenis == JENIS_PRIVATE and i.ref == order_id), None)
    if item is None:
        raise jd.JadwalKonflik(PESAN_SUDAH_PINDAH)
    if tujuan not in item.calon:
        raise jd.JadwalKonflik(PESAN_TUJUAN_TIDAK_KOSONG)
    return guru_izin.tetapkan_banyak([i for i, _w, _m in item.pertemuan], cara=guru_izin.CARA_GANTI_GURU,
                                     guru_id=tujuan, oleh=oleh, kini=kini)


def pindah_semua_private(kon, guru_id: str, oleh: str, kini: str, guru_sah: Mapping[str, str]) -> Tuple[int, int]:
    """Pindahkan setiap order Private ke saran sistem, satu transaksi per order (tidak ada order setengah pindah).

    Setiap putaran membaca ulang (tujuan yang baru terisi tidak dipakai dua kali). Order tanpa saran atau yang gagal
    dilewati. Hasil = (order dipindah, order Private tersisa).
    """
    dipindah, dicoba = 0, set()
    while True:
        serah = baca_serah(kon, guru_id, kini, guru_sah)
        item = next((i for i in serah.items if i.jenis == JENIS_PRIVATE and i.saran and i.ref not in dicoba), None)
        if item is None:
            return dipindah, sum(1 for i in serah.items if i.jenis == JENIS_PRIVATE)
        dicoba.add(item.ref)
        try:
            pindah_private(kon, guru_id, item.ref, item.saran, oleh, kini, guru_sah)
        except (jd.JadwalKonflik, ValueError):
            continue
        dipindah += 1

"""Pembaca "Sesi berikutnya" untuk beranda anak: hanya SELECT, tanpa lokasi, tautan, atau id di hasil.

Pemilihan order meniru `jadwal_store.jadwal_terbaru_murid` (order AKTIF terbaru milik (akun, anak) yang punya
penempatan); kode di jadwal_store sengaja tidak diubah. Guru Mini diambil dari kelompok, guru Private = pemegang
sekarang (`paket_guru_baca.guru_pemegang`: ganti guru admin, selain itu penempatan). Nama guru TIDAK dibaca di sini: itu tugas kartu (`jadwal_anak_kartu`).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Optional

import guru_pertemuan_aturan as aturan_pertemuan
import jadwal_dasar as jd
import kelas_dasar as dasar
import kelas_status as ks
import paket_guru_baca
import pesanan_dasar as d


def _tambah_menit(waktu: str, menit: int) -> str:
    return (datetime.strptime(waktu, jd.FORMAT_BAKU) + timedelta(minutes=menit)).strftime(jd.FORMAT_BAKU)


def _penempatan_order(kon, order_id: str) -> Optional[dict]:
    """Guru pemegang sekarang dan kelompok penempatan satu order, atau None bila order belum berpenempatan."""
    baris = kon.execute(
        """SELECT p.kelompok_id,p.guru_id AS guru_privat,k.guru_id AS guru_kelompok
             FROM jadwal_penempatan p LEFT JOIN jadwal_kelompok k ON k.id=p.kelompok_id
            WHERE p.order_id=?""", (order_id,)).fetchone()
    if baris is None:
        return None
    guru = (baris["guru_kelompok"] if baris["kelompok_id"] is not None
            else paket_guru_baca.guru_pemegang(kon, order_id, baris["guru_privat"]))
    return {"order_id": order_id, "kelompok_id": baris["kelompok_id"], "guru_id": guru}


def _penempatan_terbaru(kon, akun_id: str, siswa_id: int, kini: str) -> Optional[dict]:
    """Penempatan order AKTIF terbaru milik (akun, anak) ini; order aktif tanpa penempatan dilewati."""
    orders = kon.execute("SELECT %s FROM kelas_order WHERE akun_id=? AND siswa_id=? "
                         "ORDER BY dibuat DESC,id DESC" % ks.KOLOM_ORDER, (akun_id, siswa_id)).fetchall()
    for order in orders:
        if ks.status_dari(order, ks.fakta_order(kon, order["id"]), kini) != dasar.STATUS_AKTIF:
            continue
        penempatan = _penempatan_order(kon, order["id"])
        if penempatan is not None:
            return penempatan
    return None


def _pertemuan_penempatan(kon, penempatan: dict) -> list:
    """Semua pertemuan kelompok atau order penempatan, urut mulai lalu id (termasuk yang dibatalkan)."""
    return kon.execute("SELECT id,ke,mulai,menit,dibatalkan FROM jadwal_pertemuan "
                       "WHERE kelompok_id=? OR order_id=? ORDER BY mulai,id",
                       (penempatan["kelompok_id"], penempatan["order_id"])).fetchall()


def _sesi_mendatang(pertemuan: list, kini: str) -> Optional[sqlite3.Row]:
    """Pertemuan pertama yang tidak dibatalkan dan belum selesai (selesai = mulai + menit > kini)."""
    for sesi in pertemuan:
        if sesi["dibatalkan"]:
            continue
        if _tambah_menit(sesi["mulai"], sesi["menit"]) > kini:
            return sesi
    return None


def penempatan_order(kon, order_id: str) -> Optional[dict]:
    """Antarmuka publik `_penempatan_order` untuk modul lain (guru dan kelompok penempatan satu order). SELECT saja."""
    return _penempatan_order(kon, order_id)


def penempatan_terbaru(kon, akun_id: str, siswa_id: int, kini: str) -> Optional[dict]:
    """Antarmuka publik `_penempatan_terbaru` (penempatan order AKTIF terbaru milik akun dan anak ini). SELECT saja."""
    return _penempatan_terbaru(kon, akun_id, siswa_id, kini)


def order_penempatan_murid(kon, akun_id, siswa_id, kini) -> Optional[str]:
    """order_id penempatan order AKTIF terbaru milik (akun, anak) ini, atau None (pemilihan sama dengan `jadwal_terbaru_murid`).

    Dipakai pembuat berkas kalender sebagai kunci UID stabil per order. Hanya SELECT.
    """
    d.periksa_koneksi(kon)
    d.periksa_akun_id(akun_id)
    dasar.periksa_siswa_id(siswa_id)
    penempatan = _penempatan_terbaru(kon, akun_id, siswa_id, dasar.ke_baku(kini))
    return None if penempatan is None else penempatan["order_id"]


def ada_order_aktif(kon, akun_id, siswa_id, kini) -> bool:
    """True bila anak punya order paket AKTIF, termasuk yang belum berpenempatan. Hanya SELECT."""
    d.periksa_koneksi(kon)
    d.periksa_akun_id(akun_id)
    dasar.periksa_siswa_id(siswa_id)
    waktu = dasar.ke_baku(kini)
    for order in kon.execute("SELECT %s FROM kelas_order WHERE akun_id=? AND siswa_id=? "
                             "ORDER BY dibuat DESC,id DESC" % ks.KOLOM_ORDER, (akun_id, siswa_id)).fetchall():
        if ks.status_dari(order, ks.fakta_order(kon, order["id"]), waktu) == dasar.STATUS_AKTIF:
            return True
    return False


def ada_order_aktif_siswa(kon, siswa_id, kini) -> bool:
    """True bila ADA order paket AKTIF (lunas) untuk anak ini di akun mana pun, termasuk yang belum ditempatkan.

    Hanya SELECT.

    Tanpa `akun_id` karena pemanggil (`akses_harian.akses`) hanya punya id anak. Itu aman: order menjadi AKTIF hanya
    lewat keputusan setuju admin (`kelas_verifikasi`), tidak pernah lewat isian pembeli, jadi order lunas untuk
    `siswa_id` adalah bukti hak akses yang sah.

    Status order lunas tetap AKTIF selamanya (`kelas_status`), jadi masa paket diperiksa sendiri: order yang
    `MAX(kelas_akses.berakhir) <= kini` tidak dihitung (aturan sama dengan `guru_akses._akses_habis`).
    """
    d.periksa_koneksi(kon)
    dasar.periksa_siswa_id(siswa_id)
    waktu = dasar.ke_baku(kini)
    for order in kon.execute("SELECT %s FROM kelas_order WHERE siswa_id=?" % ks.KOLOM_ORDER,
                             (siswa_id,)).fetchall():
        if ks.status_dari(order, ks.fakta_order(kon, order["id"]), waktu) != dasar.STATUS_AKTIF:
            continue
        baris = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE order_id=?", (order["id"],)).fetchone()
        berakhir = baris[0] if baris else None
        if berakhir is None or berakhir > waktu:
            return True
    return False


def sesi_berikutnya_murid(kon, akun_id, siswa_id, kini) -> Optional[dict]:
    """`{"guru_id", "ke", "mulai", "menit", "berlangsung", "kelompok", "anggota"}` untuk sesi berikutnya anak ini, atau None.

    `akun_id` dan `siswa_id` harus dari sesi murid; order akun/anak lain tidak pernah terbaca. `berlangsung`
    True bila pertemuan sudah mulai (mulai <= kini) tetapi belum selesai.
    """
    d.periksa_koneksi(kon)
    d.periksa_akun_id(akun_id)
    dasar.periksa_siswa_id(siswa_id)
    waktu = dasar.ke_baku(kini)
    penempatan = _penempatan_terbaru(kon, akun_id, siswa_id, waktu)
    if penempatan is None:
        return None
    sesi = _sesi_mendatang(_pertemuan_penempatan(kon, penempatan), waktu)
    if sesi is None:
        return None
    ringkas = paket_guru_baca.ringkas_penempatan(kon, penempatan["order_id"])
    return {"guru_id": penempatan["guru_id"], "ke": sesi["ke"], "mulai": sesi["mulai"],
            "menit": sesi["menit"], "berlangsung": sesi["mulai"] <= waktu,
            "kelompok": ringkas["kelompok"], "anggota": ringkas["anggota"]}


KEADAAN_TUNGGU_PENEMPATAN = "tunggu_penempatan"   # lunas, guru/kelompok belum ditempatkan admin (mockup 5b)
KEADAAN_TUNGGU_JADWAL = "tunggu_jadwal"           # sudah ditempatkan, belum ada pertemuan mendatang (mockup 5c)
KEADAAN_SELESAI = "selesai"                       # pertemuan ke-8 sudah lewat, tanpa paket baru (mockup 5d)


def _order_aktif(kon, akun_id: str, siswa_id: int, waktu: str) -> list:
    orders = kon.execute("SELECT %s FROM kelas_order WHERE akun_id=? AND siswa_id=? "
                         "ORDER BY dibuat DESC,id DESC" % ks.KOLOM_ORDER, (akun_id, siswa_id)).fetchall()
    return [o for o in orders if ks.status_dari(o, ks.fakta_order(kon, o["id"]), waktu) == dasar.STATUS_AKTIF]


def keadaan_tanpa_sesi(kon, akun_id, siswa_id, kini) -> Optional[dict]:
    """`{"keadaan", "paket", "guru_id"}` untuk beranda les yang TIDAK punya sesi mendatang, atau None. Hanya SELECT.

    None bila anak masih punya sesi mendatang (kartu Les berikutnya yang tampil) atau tidak punya order aktif.
    Order aktif terbaru tanpa penempatan menang (perpanjangan yang belum ditempatkan = menunggu penempatan).
    `guru_id` None untuk menunggu penempatan; `paket` = kode katalog order yang dipakai.
    """
    d.periksa_koneksi(kon)
    d.periksa_akun_id(akun_id)
    dasar.periksa_siswa_id(siswa_id)
    waktu = dasar.ke_baku(kini)
    if sesi_berikutnya_murid(kon, akun_id, siswa_id, waktu) is not None:
        return None
    for order in _order_aktif(kon, akun_id, siswa_id, waktu):
        penempatan = _penempatan_order(kon, order["id"])
        if penempatan is None:
            return {"keadaan": KEADAAN_TUNGGU_PENEMPATAN, "paket": order["paket"], "guru_id": None}
        pertemuan = _pertemuan_penempatan(kon, penempatan)
        selesai = any(not p["dibatalkan"] and int(p["ke"]) == aturan_pertemuan.PERTEMUAN_KE_MAKS for p in pertemuan)
        return {"keadaan": KEADAAN_SELESAI if selesai else KEADAAN_TUNGGU_JADWAL, "paket": order["paket"],
                "guru_id": penempatan["guru_id"]}
    return None

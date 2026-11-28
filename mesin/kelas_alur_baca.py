"""Bacaan DB untuk layar alur pembelian kelas (Pilih, Ringkasan, Terdaftar): hanya SELECT, tanpa tulis.

- `nama_anak(kon_belajar, siswa_id)`: nama anak dari DB belajar, "" bila tak ada. Dipakai judul layar, dari sesi saja.
- `order_lunas(kon, akun_id, siswa_id, kode_paket, kini)`: order AKTIF (lunas) milik (akun, anak) untuk paket ini, atau
  None. Order menunggu, ditolak, kedaluwarsa, dan dibatalkan tidak lolos; paket lain tidak ikut (scoped per kode).
- `guru_penempatan(kon_jadwal, order_id)`: id guru penempatan order ini (privat atau kelompok Mini), atau None.
- `nama_guru(guru_id)`: nama login guru aktif, atau None (memakai pembaca kartu jadwal anak yang sudah ada).
- `kode_berpenempatan_terbaru(kon, akun_id, siswa_id, kini)`: kode paket order aktif terbaru yang berpenempatan (sumber kartu jadwal).
- `sesi_pertama(jadwal)`: sesi pertama yang tidak dibatalkan dari `jadwal_store.jadwal_untuk_murid`, atau None.
- `peta_lunas(id_akun, siswa_id, kini)`: sinyal yang sama dengan halaman orang tua (`orang_tua_data.status_pesanan`).

Kontrak waktu: `kini` dinormalisasi pemanggil ke format baku (`kelas_dasar.ke_baku`) sebelum masuk ke `ks.status_dari`.
"""
from __future__ import annotations

from typing import Optional

import jadwal_anak_baca
import jadwal_anak_kartu
import kelas_dasar as dasar
import kelas_status as ks
import pesanan_dasar


def nama_anak(kon_belajar, siswa_id: int) -> str:
    baris = kon_belajar.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    return "" if baris is None else baris["nama"]


def order_lunas(kon, akun_id: str, siswa_id: int, kode_paket: str, kini: str):
    """Baris order lunas (AKTIF) terbaru untuk (akun, anak, paket), atau None. SELECT saja."""
    for baris in kon.execute("SELECT %s FROM kelas_order WHERE akun_id=? AND siswa_id=? AND paket=? "
                             "ORDER BY dibuat DESC,id DESC" % ks.KOLOM_ORDER, (akun_id, siswa_id, kode_paket)).fetchall():
        if ks.status_dari(baris, ks.fakta_order(kon, baris["id"]), kini) == dasar.STATUS_AKTIF:
            return baris
    return None


def guru_penempatan(kon_jadwal, order_id: str) -> Optional[str]:
    penempatan = jadwal_anak_baca._penempatan_order(kon_jadwal, order_id)
    return None if penempatan is None else penempatan["guru_id"]


def nama_guru(guru_id: Optional[str]) -> Optional[str]:
    return None if guru_id is None else jadwal_anak_kartu._nama_guru(guru_id)


def sesi_pertama(jadwal: dict) -> Optional[dict]:
    return next((sesi for sesi in jadwal["sesi"] if not sesi["dibatalkan"]), None)


def kode_berpenempatan_terbaru(kon, akun_id: str, siswa_id: int, kini: str) -> Optional[str]:
    """Kode paket order AKTIF terbaru milik (akun, anak) yang sudah berpenempatan, atau None. SELECT saja.

    Pemilihan order sama dengan kartu jadwal (`jadwal_anak_baca._penempatan_terbaru`), sehingga kode ini adalah paket
    dari kartu jadwal yang tampil di `/murid/paket`.
    """
    penempatan = jadwal_anak_baca._penempatan_terbaru(kon, akun_id, siswa_id, dasar.ke_baku(kini))
    if penempatan is None:
        return None
    baris = kon.execute("SELECT paket FROM kelas_order WHERE id=?", (penempatan["order_id"],)).fetchone()
    return None if baris is None else baris["paket"]


def peta_lunas(id_akun: str, siswa_id: int, kini: str) -> bool:
    """Impor malas: modul halaman orang tua menarik banyak modul lain; hanya dimuat saat dibutuhkan (pola `_pembeli`)."""
    import orang_tua_data
    return orang_tua_data.status_pesanan(id_akun, siswa_id, kini) == pesanan_dasar.STATUS_SUDAH_DIBAYAR

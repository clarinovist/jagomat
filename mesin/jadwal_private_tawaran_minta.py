"""Tawaran jam penuh (F2, 3 Des 2026): kode grid Private otomatis yang TIDAK penuh untuk permintaan "jam penuh" terbuka.

Kode = hari_a-hari_b-jam (oto.Pilihan.kode). Dihitung dengan perhitungan yang sama dengan halaman penempatan
(status bukan penuh, seperti admin_penempatan_http._pilihan_kasus). Pasangan hari mana pun. Kode asli permintaan orang tua
tidak disimpan: tawaran adalah alternatif. Tanpa guru dan tanpa tanggal; orang tua memilih jam itu sendiri di halaman
orang tua. Jam penuh tanpa kode yang tidak penuh tidak punya tawaran (tautan lama tetap, tidak tercatat).
"""
from __future__ import annotations

from typing import Optional, Tuple

import jadwal_dasar as jd
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_private_tawaran as jt
import jadwal_store as js

PESAN_BASI = "permintaan jam penuh sudah ditutup atau order sudah berjadwal"
PESAN_KODE = "jam itu tidak lagi kosong"


def kode_tidak_penuh(kon, order_id: str, kini: str) -> Tuple[str, ...]:
    """Kode grid (hari_a-hari_b-jam) yang statusnya belum penuh untuk order ini. Hanya membaca."""
    peta = oto._peta_di(kon, kini, order_id)
    pilihan = oto.hitung_pilihan(peta, js._batas_akses_order(kon, order_id), kini)
    return tuple(p.kode for p in pilihan if p.status != oto.STATUS_PENUH)


def order_minta_terbuka(kon_priv, minta_id: int) -> Optional[str]:
    """order_id permintaan jam penuh yang masih terbuka, atau None bila sudah ditutup / tidak ada."""
    baris = kon_priv.execute("SELECT order_id FROM private_minta_admin WHERE id=? AND jenis=? AND ditutup IS NULL",
                             (minta_id, oto.JENIS_JAM_PENUH)).fetchone()
    return None if baris is None else baris["order_id"]


def catat(kon_priv, kon_admin, *, minta_id: int, kode, oleh: str, kini: str) -> int:
    """Validasi ulang di server lalu catat tawaran. Galat domain tanpa tulis bila tidak sah.

    Pemanggil membuka transaksi tulis pada kon_priv (DB Private) dan koneksi baca admin-control (kon_admin).
    """
    order_id = order_minta_terbuka(kon_priv, minta_id)
    if order_id is None:
        raise jd.JadwalKonflik(PESAN_BASI)
    fakta = bc.fakta_order(kon_admin, order_id, kini)
    if not fakta.aktif or fakta.berjadwal:
        raise jd.JadwalKonflik(PESAN_BASI)
    if type(kode) is not str or kode not in kode_tidak_penuh(kon_admin, order_id, kini):
        raise jd.JadwalTidakSah(PESAN_KODE)
    return jt.catat(kon_priv, sumber=jt.SUMBER_MINTA, ref_id=minta_id, order_id=order_id, slot=kode,
                    tanggal=None, guru_id=None, oleh=oleh, kini=kini)

"""Riwayat pembayaran di halaman orang tua (mockup Daftar Kelas, langkah 4): pembayaran LUNAS milik (akun, anak) ini.

Hanya SELECT, baca-saja (dipakai juga jalur tautan tanpa login). Sumber: Peta Kemampuan (`pesanan_order`, hanya bila
status turunan sudah_dibayar), Paket Belajar (`kelas_*` dengan verifikasi setuju), Latihan Harian (`harian_*`),
dan Paket Lomba (`lombapaket_*`), keduanya di DB belajar dengan verifikasi setuju. Tiap sumber yang tak terbaca dilewati (bukan galat halaman). Keluaran tanpa id order,
kode unik terpisah, rekening, atau bukti: hanya nama produk, tanggal, nominal.
"""
from __future__ import annotations

import html
import logging
import sqlite3
from datetime import datetime, timedelta
from typing import List, Optional

import admin_store
import admin_store_core

_log = logging.getLogger(__name__)
MAKS_BARIS = 10
_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
_GALAT = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, RuntimeError, ValueError)
_SQL_KELAS = ("SELECT o.paket, MIN(v.dibuat) AS waktu, t.total_transfer AS rupiah FROM kelas_order o "
              "JOIN kelas_tagihan t ON t.order_id=o.id JOIN kelas_verifikasi v ON v.order_id=o.id AND v.keputusan='setuju' "
              "WHERE o.akun_id=? AND o.siswa_id=? GROUP BY o.id")
_SQL_PETA = "SELECT rupiah, dibuat AS waktu FROM pesanan_order WHERE akun_id=? AND siswa_id=?"
_SQL_HARIAN = ("SELECT o.paket, MIN(v.dibuat) AS waktu, t.nominal_transfer AS rupiah FROM harian_order o "
               "JOIN harian_tagihan t ON t.order_id=o.id JOIN harian_verifikasi v ON v.order_id=o.id "
               "AND v.keputusan='setuju' WHERE o.siswa_id=? GROUP BY o.id")
_SQL_LOMBA = ("SELECT e.nama, v.dibuat AS waktu, t.nominal_transfer AS rupiah FROM lombapaket_order o "
              "JOIN lombapaket_tagihan t ON t.order_id=o.id JOIN lomba_event e ON e.id=o.event_id "
              "JOIN lombapaket_verifikasi v ON v.order_id=o.id AND v.keputusan='setuju' WHERE o.siswa_id=? "
              "AND NOT EXISTS(SELECT 1 FROM lombapaket_refund r WHERE r.order_id=o.id)")
NAMA_KELAS = {"private": "Paket Belajar Private", "mini": "Paket Belajar Mini Class"}
NAMA_HARIAN = {"bulanan": "Latihan Harian Bulanan", "tahunan": "Latihan Harian Tahunan"}


def _admin(akun_id: str, siswa_id: int, peta_lunas: bool) -> List[dict]:
    hasil = []
    try:
        with admin_store.buka_baca(admin_store.BAWAAN) as kon:
            try:
                hasil += [{"nama": NAMA_KELAS.get(b[0], "Paket Belajar"), "waktu": b[1], "rupiah": b[2]}
                          for b in kon.execute(_SQL_KELAS, (akun_id, siswa_id)).fetchall()]
            except sqlite3.Error as galat:
                _log.warning("riwayat kelas dilewati: %s", type(galat).__name__)
            if peta_lunas:
                try:
                    hasil += [{"nama": "Peta Kemampuan", "waktu": b[1], "rupiah": b[0]}
                              for b in kon.execute(_SQL_PETA, (akun_id, siswa_id)).fetchall()]
                except sqlite3.Error as galat:
                    _log.warning("riwayat Peta dilewati: %s", type(galat).__name__)
    except _GALAT as galat:
        _log.warning("riwayat pembayaran admin dilewati: %s", type(galat).__name__)
    return hasil


def _harian(kon_belajar, siswa_id: int) -> List[dict]:
    try:
        return [{"nama": NAMA_HARIAN.get(b[0], "Latihan Harian"), "waktu": b[1], "rupiah": b[2]}
                for b in kon_belajar.execute(_SQL_HARIAN, (siswa_id,)).fetchall()]
    except sqlite3.Error as galat:  # tabel belum ada di DB lama = tanpa baris
        _log.warning("riwayat Latihan Harian dilewati: %s", type(galat).__name__)
        return []


def _lomba(kon_belajar, siswa_id: int) -> List[dict]:
    try:
        return [{"nama": "Paket Lomba %s" % b[0], "waktu": b[1], "rupiah": b[2]}
                for b in kon_belajar.execute(_SQL_LOMBA, (siswa_id,)).fetchall()]
    except sqlite3.Error as galat:  # tabel belum ada di DB lama = tanpa baris
        _log.warning("riwayat Paket Lomba dilewati: %s", type(galat).__name__)
        return []


def kumpulkan(kon_belajar, akun_id: Optional[str], siswa_id: int, peta_lunas: bool) -> List[dict]:
    """Baris lunas terbaru dulu, maksimal MAKS_BARIS."""
    baris = (_harian(kon_belajar, siswa_id) + _lomba(kon_belajar, siswa_id)
             + (_admin(akun_id, siswa_id, peta_lunas) if akun_id else []))
    sah = [b for b in baris if isinstance(b["rupiah"], int) and isinstance(b["waktu"], str)]
    return sorted(sah, key=lambda b: b["waktu"], reverse=True)[:MAKS_BARIS]


def _tanggal(baku: str) -> str:
    try:
        w = datetime.strptime(baku[:19], "%Y-%m-%dT%H:%M:%S") + timedelta(hours=7)
    except ValueError:
        return ""
    return "%d %s %d" % (w.day, _BULAN[w.month - 1], w.year)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def kartu_html(baris: List[dict], rupiah) -> str:
    """Kartu "Riwayat pembayaran"; '' bila belum ada pembayaran lunas."""
    if not baris:
        return ""
    isi = "".join('<li><span><b>%s</b><br><small>%s &middot; %s</small></span>'
                  '<span class="ceria-lencana ceria-lencana-hijau">Lunas</span></li>'
                  % (_e(b["nama"]), _e(_tanggal(b["waktu"])), _e(rupiah(b["rupiah"]))) for b in baris)
    return ('<section class="ortu-kartu-st" id="ortu-riwayat-bayar"><h2>Riwayat pembayaran</h2>'
            '<ul class="ortu-riwayat-bayar-st">%s</ul></section>' % isi)

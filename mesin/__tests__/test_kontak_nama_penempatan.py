"""Palang privasi: nama orang tua tampil samar di Penempatan Murid (admin) dan tidak masuk CSV log penempatan.

Data SINTETIS: nomor fiksi dan nama uji "Zelvarindo Qumastra".
"""
from __future__ import annotations

import kontak_akun
import kontak_nama
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from pesanan_http_kit import WA_SINTETIS
from test_sisa_mockup_admin_http import (  # noqa: F401
    PENEMPATAN, _aktif_private, _akun_order, _kunci_admin, admin, jam_tetap, minta_admin, siap,
)

NAMA = "Zelvarindo Qumastra"
NAMA_TAMPIL_AKHIR = NAMA + " · ••••7890"
WAKTU = "2026-11-18T09:00:00"


def test_nama_tampil_samar_di_penempatan_dan_tidak_masuk_csv(siap, admin, jam_tetap):
    oid = _aktif_private()
    akun = _akun_order(oid)
    with siap.buka() as koneksi:
        koneksi.execute("BEGIN IMMEDIATE")
        kontak_akun.simpan(koneksi, akun, WA_SINTETIS, WAKTU)
        kontak_nama.simpan(koneksi, akun, NAMA, WAKTU)
        koneksi.commit()
    _, antrean, _ = minta_admin(siap, PENEMPATAN, admin)
    assert NAMA_TAMPIL_AKHIR in antrean
    _kunci_admin(siap, admin, oid)

    _, cari, _ = minta_admin(siap, PENEMPATAN + "?q=7890", admin)
    kode, csv_isi, _ = minta_admin(siap, PENEMPATAN + "?csv=1", admin)

    assert NAMA_TAMPIL_AKHIR in cari
    assert kode == 200 and len(csv_isi.splitlines()) >= 2
    assert NAMA not in csv_isi and "••••" not in csv_isi

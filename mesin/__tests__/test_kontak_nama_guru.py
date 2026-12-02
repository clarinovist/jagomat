"""Palang privasi: nama orang tua tidak tampil di Panel Guru v2 (tabel murid dan profil murid).

Data SINTETIS: nomor fiksi dan nama uji "Zelvarindo Qumastra". Fixture dipinjam dari tes Panel Guru v2.
"""
from __future__ import annotations

import admin_store
import jadwal_store as js
import kontak_akun
import kontak_nama
from cek_http_kit import AKUN_A, server  # noqa: F401
from test_guru_murid_v2 import berkas_ekstra, jadwal, jam, v1_murid_hidup, v2_murid_hidup  # noqa: F401

NAMA = "Zelvarindo Qumastra"
NOMOR_NORMAL = "6281234567890"
WAKTU = "2026-11-18T09:00:00"
TAB_PROFIL = ("ringkasan", "profil", "hadir", "riwayat", "tugas", "diagnosis")


def _akun_pemesan(order_id: str) -> str:
    with js.buka(admin_store.BAWAAN) as kon:
        return kon.execute("SELECT akun_id FROM kelas_order WHERE id=?", (order_id,)).fetchone()[0]


def test_nama_ortu_tidak_tampil_di_panel_guru_v2(server, jadwal, jam, v2_murid_hidup):  # noqa: F811
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    akun = _akun_pemesan(ord_beta)
    with server.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        kontak_akun.simpan(kon, akun, NOMOR_NORMAL, WAKTU)
        kontak_nama.simpan(kon, akun, NAMA, WAKTU)
        kon.commit()

    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    assert kode == 200 and NAMA not in isi
    for tab in TAB_PROFIL:
        kode, isi, _ = server.minta("/guru/murid/%s?tab=%s" % (ord_beta, tab), auth=AKUN_A)
        assert kode == 200 and NAMA not in isi, tab

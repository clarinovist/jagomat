"""Aksi & pembacaan khusus Mini Class di luar `jadwal_store.py` (non-*store* agar kontrak recovery tetap).

Menyediakan:
- `daftar_kelompok(kon, sekarang)`: menambahkan `mulai_awal` dan `terakhir` pertemuan aktif pada hasil `jadwal_store.daftar_kelompok`.
- `tempatkan_mini(...)`: menempatkan order Mini aktif ke kelompok tanpa membatasi tanggal selesai terhadap `kelas_akses.berakhir` (#12).
- `ubah_pertemuan_kelompok(...)`: menggeser satu pertemuan kelompok Mini tanpa membatasi terhadap `kelas_akses.berakhir` anggota (#12).
"""
from __future__ import annotations

import sqlite3
from typing import List

import jadwal_dasar as jd
import jadwal_store as js
import kelas_dasar as dasar
import pesanan_dasar as d
import schema_jadwal


def daftar_kelompok(kon, sekarang) -> List[dict]:
    """Hasil `jadwal_store.daftar_kelompok` ditambah `mulai_awal` dan `terakhir` pertemuan aktif tiap kelompok."""
    daftar = js.daftar_kelompok(kon, sekarang)
    if not daftar:
        return daftar
    rentang = {
        b["kelompok_id"]: (b["mulai_awal"], b["terakhir"])
        for b in kon.execute(
            "SELECT kelompok_id, MIN(mulai) AS mulai_awal, MAX(mulai) AS terakhir "
            "FROM jadwal_pertemuan WHERE kelompok_id IS NOT NULL AND dibatalkan=0 GROUP BY kelompok_id"
        ).fetchall()
    }
    return [
        {**b, "mulai_awal": rentang.get(b["id"], (None, None))[0], "terakhir": rentang.get(b["id"], (None, None))[1]}
        for b in daftar
    ]


def tempatkan_mini(kon, admin_id, order_id, *, kelompok_id, sekarang) -> dict:
    """Tempatkan order Mini aktif ke kelompok (boleh selesai melewati masa akses order)."""
    d.periksa_koneksi(kon)
    aktor = d.periksa_pelaku(admin_id)
    order_id = dasar.periksa_order_id(order_id)
    kid = jd.periksa_kelompok_id(kelompok_id)
    kini = dasar.ke_baku(sekarang)
    with d.tulis(kon):
        order = js._order_aktif(kon, order_id, kini)
        if order["paket"] != schema_jadwal.KODE_PAKET_MINI:
            raise jd.JadwalTidakSah("penempatan ini hanya untuk Mini Class")
        kelompok = js._group(kon, kid)
        if kelompok is None:
            raise jd.JadwalTidakDitemukan()
        if js._pertemuan_mendatang(kon, kid, kini) is None:
            raise jd.JadwalKonflik("kelompok sudah selesai")
        if js._jumlah_sudah_mulai(kon, kid, kini) >= js.TUTUP_SETELAH_PERTEMUAN_MULAI:
            raise jd.JadwalKonflik(js.PESAN_DITUTUP)
        js._pensiunkan_penempatan_lama(kon, order_id, kini)
        if js._isi_kelompok(kon, kid) >= kelompok["kuota"]:
            raise jd.JadwalPenuh()
        try:
            kon.execute(
                "INSERT INTO jadwal_penempatan(order_id,kelompok_id,guru_id,lokasi,dibuat,diubah,"
                "dibuat_oleh,diubah_oleh) VALUES(?,?,NULL,NULL,?,?,?,?)",
                (order_id, kid, kini, kini, aktor, aktor),
            )
        except sqlite3.IntegrityError as galat:
            raise js._peta_integritas(galat) from None
        return {"jenis": "kelompok", "kelompok_id": kid, "guru_id": None, "sesi": []}


def ubah_pertemuan_kelompok(kon, admin_id, pertemuan_id, *, tanggal, jam, sekarang) -> None:
    """Geser satu pertemuan kelompok Mini tanpa dibatasi masa akses anggota."""
    d.periksa_koneksi(kon)
    aktor = d.periksa_pelaku(admin_id)
    pid = jd.periksa_pertemuan_id(pertemuan_id)
    mulai = jd.pertemuan_pertama(tanggal, jam, sekarang)
    kini = dasar.ke_baku(sekarang)
    with d.tulis(kon):
        sesi = js.pertemuan_dari(kon, pid)
        if sesi is None:
            raise jd.JadwalTidakDitemukan()
        if sesi["kelompok_id"] is None:
            raise jd.JadwalTidakSah("bukan pertemuan kelompok Mini Class")
        kon.execute(
            "UPDATE jadwal_pertemuan SET mulai=?,diubah=?,diubah_oleh=? WHERE id=?",
            (mulai, kini, aktor, pid),
        )

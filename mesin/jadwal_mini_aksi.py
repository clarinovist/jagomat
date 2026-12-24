"""Aksi & pembacaan khusus Mini Class di luar `jadwal_store.py` (non-*store* agar kontrak recovery tetap).

Menyediakan:
- `daftar_kelompok(kon, sekarang)`: menambahkan `mulai_awal` dan `terakhir` pertemuan aktif pada hasil `jadwal_store.daftar_kelompok`.
- `buat_kelompok_pola(...)`: buat kelompok Mini dengan pola dua hari bebas (hari 1 + hari 2); `js.buat_kelompok` (offset tetap) tetap untuk isian lama.
- `pindahkan_mini(...)`: memindah penempatan Mini ke kelompok lain dalam SATU transaksi (lepas + tempatkan; gagal = rollback).
- `versi_penempatan(...)`: peta order_id → `dibuat` penempatan sebuah kelompok (penjaga basi untuk form pindah).
- `tempatkan_mini(...)`: menempatkan order Mini aktif ke kelompok tanpa membatasi tanggal selesai terhadap `kelas_akses.berakhir` (#12).
- `ubah_pertemuan_kelompok(...)`: menggeser satu pertemuan kelompok Mini tanpa membatasi terhadap `kelas_akses.berakhir` anggota (#12).
"""
from __future__ import annotations

import sqlite3
from typing import List

import jadwal_bentrok_baca as bentrok_baca
import jadwal_dasar as jd
import jadwal_mini_pola as pola
import jadwal_store as js
import kelas_dasar as dasar
import paket_belajar_katalog as katalog
import pesanan_dasar as d
import schema_jadwal


def daftar_kelompok(kon, sekarang) -> List[dict]:
    """Hasil `jadwal_store.daftar_kelompok` ditambah `mulai_awal` dan `terakhir` pertemuan aktif tiap kelompok;
    `bentrok` dihitung ulang dengan guru efektif (`jadwal_bentrok_baca`)."""
    daftar = js.daftar_kelompok(kon, sekarang)
    if not daftar:
        return daftar
    daftar = bentrok_baca.tandai_kelompok(kon, daftar)
    rentang = {
        b["kelompok_id"]: (b["mulai_awal"], b["terakhir"], b["mulai_kedua"])
        for b in kon.execute(
            "SELECT kelompok_id, MIN(mulai) AS mulai_awal, MAX(mulai) AS terakhir, "
            "(SELECT s2.mulai FROM jadwal_pertemuan s2 WHERE s2.kelompok_id=s.kelompok_id AND s2.dibatalkan=0 "
            "ORDER BY s2.mulai LIMIT 1 OFFSET 1) AS mulai_kedua "
            "FROM jadwal_pertemuan s WHERE kelompok_id IS NOT NULL AND dibatalkan=0 GROUP BY kelompok_id"
        ).fetchall()
    }
    return [
        {**b, "mulai_awal": rentang.get(b["id"], (None, None, None))[0],
         "terakhir": rentang.get(b["id"], (None, None, None))[1],
         "mulai_kedua": rentang.get(b["id"], (None, None, None))[2]}
        for b in daftar
    ]


def buat_kelompok_pola(kon, admin_id, *, nama, lokasi, guru_id, kuota, tanggal, jam, hari1, hari2, sekarang) -> str:
    """Buat kelompok Mini + delapan pertemuan pada pola dua hari (atomik); kelompok kembar ditolak; mengembalikan id.

    Tanggal mulai harus jatuh pada hari 1 atau hari 2 (`jadwal_mini_pola.rencana`); tanpa itu JadwalTidakSah dan
    tidak ada yang ditulis.
    """
    d.periksa_koneksi(kon)
    aktor = d.periksa_pelaku(admin_id)
    nama = jd.periksa_teks(nama, "nama kelompok", 80)
    lokasi = jd.periksa_teks(lokasi, "lokasi", 200)
    guru = jd.periksa_guru_id(guru_id)
    kuota = jd.periksa_kuota(kuota)
    waktu = pola.rencana(tanggal, jam, hari1, hari2, sekarang)
    kid, kini = jd.id_kelompok_baru(), dasar.ke_baku(sekarang)
    menit = katalog.ambil(schema_jadwal.KODE_PAKET_MINI).menit
    with d.tulis(kon):
        js._tolak_kelompok_kembar(kon, nama, waktu[0])
        kon.execute(
            "INSERT INTO jadwal_kelompok(id,paket,nama,lokasi,guru_id,kuota,dibuat,diubah,"
            "dibuat_oleh,diubah_oleh) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (kid, schema_jadwal.KODE_PAKET_MINI, nama, lokasi, guru, kuota, kini, kini, aktor, aktor))
        for ke, mulai in enumerate(waktu, start=1):
            kon.execute(
                "INSERT INTO jadwal_pertemuan(kelompok_id,order_id,ke,mulai,menit,dibatalkan,diubah,diubah_oleh) "
                "VALUES(?,?,?,?,?,0,?,?)", (kid, None, ke, mulai, menit, kini, aktor))
    return kid


def _kelompok_terbuka(kon, kid: str, kini: str) -> dict:
    """Kelompok tujuan yang ada, belum selesai, dan belum ditutup (dua pertemuan pertama belum berlangsung)."""
    kelompok = js._group(kon, kid)
    if kelompok is None:
        raise jd.JadwalTidakDitemukan()
    if js._pertemuan_mendatang(kon, kid, kini) is None:
        raise jd.JadwalKonflik("kelompok sudah selesai")
    if js._jumlah_sudah_mulai(kon, kid, kini) >= js.TUTUP_SETELAH_PERTEMUAN_MULAI:
        raise jd.JadwalKonflik(js.PESAN_DITUTUP)
    return kelompok


def _sisipkan_penempatan(kon, order_id: str, kid: str, aktor, kini: str) -> None:
    try:
        kon.execute(
            "INSERT INTO jadwal_penempatan(order_id,kelompok_id,guru_id,lokasi,dibuat,diubah,"
            "dibuat_oleh,diubah_oleh) VALUES(?,?,NULL,NULL,?,?,?,?)",
            (order_id, kid, kini, kini, aktor, aktor),
        )
    except sqlite3.IntegrityError as galat:
        raise js._peta_integritas(galat) from None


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
        kelompok = _kelompok_terbuka(kon, kid, kini)
        js._pensiunkan_penempatan_lama(kon, order_id, kini)
        if js._isi_kelompok(kon, kid) >= kelompok["kuota"]:
            raise jd.JadwalPenuh()
        _sisipkan_penempatan(kon, order_id, kid, aktor, kini)
        return {"jenis": "kelompok", "kelompok_id": kid, "guru_id": None, "sesi": []}


def versi_penempatan(kon, kelompok_id) -> dict:
    """{order_id: dibuat} penempatan kelompok; `dibuat` dipakai sebagai versi form pindah (baca saja)."""
    d.periksa_koneksi(kon)
    kid = jd.periksa_kelompok_id(kelompok_id)
    return {b["order_id"]: b["dibuat"] for b in kon.execute(
        "SELECT order_id,dibuat FROM jadwal_penempatan WHERE kelompok_id=?", (kid,))}


def pindahkan_mini(kon, admin_id, order_id, *, dari_kelompok_id, kelompok_id, versi, sekarang) -> None:
    """Pindahkan penempatan Mini order dari `dari_kelompok_id` ke `kelompok_id`; atomik (gagal = tetap di kelompok asal).

    `versi` WAJIB sama dengan `dibuat` penempatan sekarang dan penempatan sekarang HARUS di kelompok asal yang
    ditandatangani: form basi (sudah pindah/dilepas) = JadwalKonflik tanpa efek. Kelompok tujuan harus beda, belum
    selesai, belum ditutup, dan masih punya kursi. Sesi kelompok tidak disentuh (milik kelompok).
    """
    d.periksa_koneksi(kon)
    aktor = d.periksa_pelaku(admin_id)
    order_id = dasar.periksa_order_id(order_id)
    asal = jd.periksa_kelompok_id(dari_kelompok_id)
    tujuan = jd.periksa_kelompok_id(kelompok_id)
    kini = dasar.ke_baku(sekarang)
    if asal == tujuan:
        raise jd.JadwalTidakSah("kelompok tujuan sama dengan kelompok asal")
    with d.tulis(kon):
        order = js._order_aktif(kon, order_id, kini)
        if order["paket"] != schema_jadwal.KODE_PAKET_MINI:
            raise jd.JadwalTidakSah("pindah kelompok hanya untuk Mini Class")
        ada = kon.execute("SELECT kelompok_id,dibuat FROM jadwal_penempatan WHERE order_id=?",
                          (order_id,)).fetchone()
        if ada is None:
            raise jd.JadwalTidakDitemukan()
        if type(versi) is not str or versi != ada["dibuat"] or ada["kelompok_id"] != asal:
            raise jd.JadwalKonflik(js.PESAN_VERSI_BASI)
        kelompok = _kelompok_terbuka(kon, tujuan, kini)
        if js._isi_kelompok(kon, tujuan) >= kelompok["kuota"]:
            raise jd.JadwalPenuh()
        kon.execute("DELETE FROM jadwal_penempatan WHERE order_id=?", (order_id,))
        _sisipkan_penempatan(kon, order_id, tujuan, aktor, kini)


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

"""Hitung jawaban beruntun Latihan Harian untuk pose maskot (tampilan saja) dan streak hari (E2).

Berkas ini sengaja bukan `*store*`: nama berkas berstem store/schema/database ikut sidik kontrak rilis,
dan pose maskot/streak tidak boleh menggeser kontrak. Hanya dipanggil setelah soal terjawab (umpan balik ada),
membaca hasil benar/salah jawaban anak itu sendiri dalam sesi yang sudah lolos pemeriksaan kepemilikan.

`hari` = hari WIB beruntun yang punya minimal satu soal dijawab, berakhir hari ini (atau kemarin bila hari ini belum
latihan: streak belum patah sampai hari berganti). Streak hanya menghitung hari; target harian dan bonus XP sejak
2 Des 2026 ada di `xp_bonus` dan tidak dihitung di sini.
"""
from __future__ import annotations

import sqlite3

import harian_waktu

DETIK_PER_HARI = 86_400
BATAS_HARI = 400


def hitung(kon, sesi_id: int, nomor: int, benar: bool) -> int:
    """Berapa jawaban terakhir (sampai soal `nomor`, dalam sesi ini) yang hasilnya sama dengan `benar`."""
    baris = kon.execute("SELECT benar FROM harian_jawaban WHERE sesi_id = ? AND nomor <= ? ORDER BY nomor DESC",
                        (sesi_id, nomor)).fetchall()
    jumlah = 0
    for b in baris:
        if bool(b["benar"]) != benar:
            break
        jumlah += 1
    return jumlah


def hari(kon, siswa_id: int, sekarang) -> int:
    """Jumlah hari WIB beruntun dengan soal dijawab (E2), 0 bila hari ini dan kemarin kosong. Hanya membaca.

    Galat DB (tabel belum ada/rusak) = 0; beranda tidak boleh jatuh karena kartu tampilan.
    """
    awal = harian_waktu.awal_hari_wib(sekarang) - BATAS_HARI * DETIK_PER_HARI
    akhir = harian_waktu.awal_hari_wib(sekarang) + DETIK_PER_HARI
    try:
        baris = kon.execute(
            "SELECT DISTINCT j.dijawab_epoch FROM harian_jawaban j JOIN harian_sesi s ON s.id = j.sesi_id "
            "WHERE s.siswa_id = ? AND j.dijawab_epoch >= ? AND j.dijawab_epoch < ?",
            (siswa_id, awal, akhir)).fetchall()
    except sqlite3.Error:
        return 0
    ada = {harian_waktu.tanggal_wib(int(b[0])) for b in baris}
    if harian_waktu.tanggal_wib(sekarang) in ada:
        titik = int(sekarang)
    elif harian_waktu.tanggal_wib(int(sekarang) - DETIK_PER_HARI) in ada:
        titik = int(sekarang) - DETIK_PER_HARI
    else:
        return 0
    jumlah = 0
    while harian_waktu.tanggal_wib(titik) in ada:
        jumlah += 1
        titik -= DETIK_PER_HARI
    return jumlah

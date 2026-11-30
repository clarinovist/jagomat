"""Sesi terdampak perubahan jadwal tetap (K2+K3 Pemilik 30 Nov 2026): fungsi murni `hitung` dan kalimat ringkas.

Data sintetis. Tanpa DB, tanpa data anak.
"""
from __future__ import annotations

from datetime import date

import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dampak as dampak
import kapasitas

LAMA = aturan.urai_blok("1@960-1080;5@960-1080")  # Senin dan Jumat 16.00-18.00
TANPA_JUMAT = aturan.urai_blok("1@960-1080")
MULAI = date(2027, 1, 4)  # Senin


def _sesi(tanggal: date, menit_wib: int, kelompok=None, nama=None, menit=60):
    return {"mulai": kapasitas.ke_baku_wib(tanggal, menit_wib), "menit": menit, "kelompok_id": kelompok,
            "nama_kelompok": nama}


def test_sesi_di_dalam_jadwal_lama_dan_di_luar_baru_terdampak():
    sesi = [_sesi(date(2027, 1, 8), 960, "klp_x", "Kelompok Data"), _sesi(date(2027, 1, 4), 960)]

    hasil = dampak.hitung(((None, LAMA),), TANPA_JUMAT, MULAI, sesi, ())

    assert [x["label"] for x in hasil] == ["Kelompok Data (Jumat 16.00)"]


def test_menambah_jam_tidak_pernah_terdampak_walau_ada_sesi_di_luar_jadwal():
    luar = _sesi(date(2027, 1, 6), 600)  # Rabu 10.00: sudah di luar jadwal lama
    tambah = aturan.urai_blok("1@960-1080;5@960-1080;6@540-720")

    assert dampak.hitung(((None, LAMA),), tambah, MULAI, [luar], ()) == []
    assert dampak.hitung(((None, LAMA),), TANPA_JUMAT, MULAI, [luar], ()) == []


def test_guru_tanpa_jadwal_yang_berlaku_tidak_pernah_terdampak():
    sesi = [_sesi(date(2027, 1, 8), 960)]
    assert dampak.hitung((), TANPA_JUMAT, MULAI, sesi, ()) == []
    assert dampak.hitung(((date(2027, 2, 1), LAMA),), TANPA_JUMAT, MULAI, sesi, ()) == []


def test_hanya_jendela_delapan_minggu_sejak_tanggal_mulai():
    sebelum = _sesi(date(2027, 1, 1), 960)  # Jumat sebelum mulai
    akhir = _sesi(date(2027, 2, 26), 960)  # Jumat minggu ke-8 (masih di dalam)
    lewat = _sesi(date(2027, 3, 5), 960)  # Jumat sesudah 8 minggu

    hasil = dampak.hitung(((None, LAMA),), TANPA_JUMAT, MULAI, [sebelum, akhir, lewat], ())

    assert [x["mulai"] for x in hasil] == [akhir["mulai"]]


def test_slot_private_ditawarkan_dihitung_per_pertemuan():
    slot = [(kapasitas.ke_baku_wib(date(2027, 1, 4), 960), 60)]  # Senin, pola 2x seminggu: Senin dan Kamis
    lama = aturan.urai_blok("1@960-1080;4@960-1080")

    hasil = dampak.hitung(((None, lama),), aturan.urai_blok("1@960-1080"), MULAI, [], slot)

    assert len(hasil) == 4 and {x["label"] for x in hasil} == {"Slot Private ditawarkan (Kamis 16.00)"}


def test_kalimat_ringkas_jumlah_dan_label_unik():
    hasil = [{"mulai": "a", "label": "Private (Jumat 16.00)"}, {"mulai": "b", "label": "Private (Jumat 16.00)"}]
    assert dampak.kalimat(hasil).startswith("2 sesi terdampak: Private (Jumat 16.00). Setujui setelah")
    assert dampak.kalimat([]) == ""

"""Tingkat kesulitan tugas guru (keputusan Pemilik 3 Des 2026): pemetaan murni, POST Buat tugas v2, dan label
di tabel Semua tugas. Label relatif hanya untuk panel guru; palang sisi anak ada di test_guru_tugas_kesulitan_anak.py.
"""
from __future__ import annotations

import sqlite3

import pytest

import guru_tugas_penilaian_http as tp_http
import guru_tugas_dasar as tugas_dasar
import guru_tugas_http as gth
import guru_tugas_kesulitan as gtk
import admin_store
import jadwal_store as js
import kelas_kit  # noqa: F401
from cek_http_kit import AKUN_A, AKUN_B, server, tambah_anak  # noqa: F401
from harian_kit import jam  # noqa: F401
from kesulitan_kit import (jumlah_soal, keadaan, kirim_buat, set_tingkat, sesi_anak, token_buat, topik_dengan,
                           topik_tanpa)
from test_guru_tugas_http import KOORDINATOR, _akun_anak, _tempatkan_mini
from test_guru_tugas_penilaian_v2 import berkas_ekstra, jadwal, v1_hidup, v2_hidup  # noqa: F401

KINI = "2026-11-24T01:55:00"
PESAN_KESULITAN_TIDAK_TERSEDIA = "Tingkat kesulitan ini tidak tersedia untuk kelas anak."
PESAN_KESULITAN_TAK_SAH = "Pilih tingkat kesulitan Mudah, Sedang, atau Sulit."


# --- pemetaan murni ----------------------------------------------------------------------------

def test_level_target_mudah_dan_sulit_geser_satu_level_dari_kelas_anak():
    # Arrange: kelas anak P3

    # Act / Assert
    assert gtk.level_target("P3", "mudah") == "P2"
    assert gtk.level_target("P3", "sedang") == "P3"
    assert gtk.level_target("P3", "sulit") == "P4"


def test_level_target_tidak_ada_di_ujung_urutan_level():
    assert gtk.level_target("P1", "mudah") is None
    assert gtk.level_target("P6", "sulit") is None
    assert gtk.level_target("P6", "sedang") == "P6"


@pytest.mark.parametrize("tingkat, kode", [(None, "sedang"), ("P9", "sulit"), ("P3", "campur"), ("P3", "")])
def test_level_target_tingkat_atau_kode_asing_tidak_dipetakan(tingkat, kode):
    assert gtk.level_target(tingkat, kode) is None


def test_label_relatif_tiga_arah_terhadap_kelas_anak():
    assert gtk.label_relatif("P2", "P3") == "Di bawah kelasnya"
    assert gtk.label_relatif("P3", "P3") == "Sesuai kelas"
    assert gtk.label_relatif("P4", "P3") == "Di atas kelasnya"


@pytest.mark.parametrize("level_sesi, tingkat", [("P5", "P3"), ("P1", "P3"), ("P3", None), (None, "P3"), ("X", "P3")])
def test_label_relatif_selisih_lain_atau_tak_dikenal_tidak_dikarang(level_sesi, tingkat):
    assert gtk.label_relatif(level_sesi, tingkat) is None


# --- POST Buat tugas v2 ------------------------------------------------------------------------

def test_sulit_untuk_anak_p4_membuat_sesi_level_p5(server, jadwal, jam, v2_hidup):
    # Arrange
    jam.nilai = KINI
    beta = jadwal["beta"]
    set_tingkat(server, beta, "P4")
    token = token_buat(server)

    # Act
    kode, isi, _ = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                                              "topik": topik_dengan("P5"), "jumlah": "5", "kesulitan": "sulit"})

    # Assert: sesi tercatat tepat di level P5 dan berisi 5 soal
    assert kode == 200 and "Tugas berhasil dibuat." in isi
    sesi = sesi_anak(server, beta)
    assert [level for _id, level in sesi] == ["P5"]
    assert jumlah_soal(server, sesi[0][0]) == 5


def test_mudah_untuk_anak_p3_membuat_sesi_level_p2(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    beta = jadwal["beta"]
    token = token_buat(server)

    kode, isi, _ = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                                              "topik": topik_dengan("P2"), "jumlah": "8", "kesulitan": "mudah"})

    assert kode == 200 and "Tugas berhasil dibuat." in isi
    assert [level for _id, level in sesi_anak(server, beta)] == ["P2"]


def test_form_tanpa_kesulitan_dan_sedang_tetap_jalur_lama_level_kelas_anak(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    beta = jadwal["beta"]
    token = token_buat(server)
    topik = topik_dengan("P3")

    # Form lama tanpa kolom kesulitan
    kode_lama, isi_lama, _ = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                                                        "topik": topik, "jumlah": "5"})
    # Form v2 dengan pilihan Sedang
    kode_baru, isi_baru, _ = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                                                        "topik": topik, "jumlah": "5", "kesulitan": "sedang"})

    assert kode_lama == 200 and "Tugas berhasil dibuat." in isi_lama
    assert kode_baru == 200 and "Tugas berhasil dibuat." in isi_baru
    assert [level for _id, level in sesi_anak(server, beta)] == ["P3", "P3"]


def test_sulit_untuk_anak_p6_ditolak_tanpa_efek(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    beta = jadwal["beta"]
    set_tingkat(server, beta, "P6")
    token = token_buat(server)
    sebelum = keadaan()

    kode, isi, _ = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                                              "topik": topik_dengan("P5"), "jumlah": "5", "kesulitan": "sulit"})

    assert kode == 400 and PESAN_KESULITAN_TIDAK_TERSEDIA in isi
    assert sesi_anak(server, beta) == [] and keadaan() == sebelum


@pytest.mark.parametrize("kesulitan", ["campur", "", "SULIT"])
def test_kesulitan_di_luar_tiga_kode_ditolak_tanpa_efek(server, jadwal, jam, v2_hidup, kesulitan):
    jam.nilai = KINI
    token = token_buat(server)
    sebelum = keadaan()

    kode, isi, _ = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                                              "topik": topik_dengan("P3"), "jumlah": "5", "kesulitan": kesulitan})

    assert kode == 400 and PESAN_KESULITAN_TAK_SAH in isi
    assert sesi_anak(server, jadwal["beta"]) == [] and keadaan() == sebelum


def test_topik_tanpa_level_target_ditolak_tanpa_efek(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    beta = jadwal["beta"]
    token = token_buat(server)
    sebelum = keadaan()

    # Anak P3 mudah -> P2; topik ini tidak punya soal P2
    kode, isi, _ = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                                              "topik": topik_tanpa("P2"), "jumlah": "5", "kesulitan": "mudah"})

    assert kode == 400 and gth.TEKS_TOPIK_TIDAK_SAH in isi
    assert sesi_anak(server, beta) == [] and keadaan() == sebelum


def test_kelompok_satu_anak_di_batas_menggagalkan_semua_tanpa_efek(server, jadwal, jam, v2_hidup):
    """Satu anak berkelas P6 di kelompok dua anak: sulit tidak tersedia untuk dia, jadi tidak ada tugas untuk siapa pun.

    Urutan anggota kelompok mengikuti order_id (acak), bukan id anak, sehingga anak batas tidak selalu di posisi kedua.
    """
    jam.nilai = KINI
    alfa = jadwal["alfa"]
    epsilon = tambah_anak(server, "Anak Sintetis Epsilon", KOORDINATOR, None)
    set_tingkat(server, epsilon, "P6")
    akun_epsilon = _akun_anak("anak-epsilon", epsilon)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        _tempatkan_mini(kon, jadwal["kid_a"], epsilon, akun_epsilon, n=5)
        kon.commit()
    token = token_buat(server)
    sebelum = keadaan()

    kode, isi, _ = kirim_buat(server, token, {"untuk": "kelompok:" + jadwal["kid_a"],
                                              "topik": topik_dengan("P4"), "jumlah": "5", "kesulitan": "sulit"})

    assert kode == 400 and PESAN_KESULITAN_TIDAK_TERSEDIA in isi
    assert sesi_anak(server, alfa) == [] and sesi_anak(server, epsilon) == []
    assert tugas_dasar.daftar_siswa(alfa) == [] and tugas_dasar.daftar_siswa(epsilon) == []
    assert keadaan() == sebelum


def test_target_guru_lain_dengan_kesulitan_asing_tetap_404_identik(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    token = token_buat(server)
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)

    hasil = kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_delta"],
                                       "topik": topik_dengan("P3"), "jumlah": "5", "kesulitan": "asing"})

    assert hasil[:2] == acuan[:2]


# --- label di tabel Semua tugas ----------------------------------------------------------------

def test_tab_semua_menampilkan_label_relatif_tugas_sulit(server, jadwal, jam, v2_hidup):
    jam.nilai = KINI
    set_tingkat(server, jadwal["beta"], "P4")
    token = token_buat(server)
    kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                               "topik": topik_dengan("P5"), "jumlah": "5", "kesulitan": "sulit"})

    kode, isi, _ = server.minta("/guru/tugas-penilaian?tab=semua", auth=AKUN_A)

    assert kode == 200 and "Anak Sintetis Beta" in isi
    assert "Di atas kelasnya" in isi


def test_label_gagal_baca_tabel_tetap_tampil_tanpa_label(server, jadwal, jam, v2_hidup, monkeypatch):
    jam.nilai = KINI
    set_tingkat(server, jadwal["beta"], "P4")
    token = token_buat(server)
    kirim_buat(server, token, {"untuk": "privat:" + jadwal["ord_beta"],
                               "topik": topik_dengan("P5"), "jumlah": "5", "kesulitan": "sulit"})

    def _gagal(_sesi_ids):
        raise sqlite3.OperationalError("uji galat baca")

    monkeypatch.setattr(tp_http, "_level_sesi_banyak", _gagal)
    kode, isi, _ = server.minta("/guru/tugas-penilaian?tab=semua", auth=AKUN_A)

    assert kode == 200 and "Anak Sintetis Beta" in isi
    assert "Di atas kelasnya" not in isi

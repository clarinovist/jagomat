"""Pesan WhatsApp admin dari kartu les (keputusan Pemilik 3 Des 2026): kode murid, kelas, dan nama paket.

Pesan tidak memuat nama anak, nama guru, atau nomor WhatsApp. Dua anak sintetis dalam satu akun membuktikan kelas
dibaca dari anak yang sedang dibuka. Tanpa jaringan; nomor dan nama semuanya sintetis.
"""
from __future__ import annotations

import dataclasses
import html as html_lib
import re
import urllib.parse

import pytest

import admin_store
import database
import orang_tua_data as data_modul
import orang_tua_kartu_les as kartu
import orang_tua_kartu_les_baca as baca_modul
import orang_tua_pages as halaman

ID_AKUN = "akun_" + "2" * 32
SEKARANG = "2026-12-01T10:00:00"
NOMOR_ADMIN = "https://wa.me/6281200000001"
KODE = "JM-K7P-4QX"
NAMA_ANAK = "Raka Sintetis"
NAMA_ANAK_LAIN = "Dina Sintetis"
NAMA_GURU = "Bu Guru Sintetis"
LABEL_MINI = "Ganti ke Mini Class dengan admin"
LABEL_JEDA = "Jeda atau berhenti dulu dengan admin"
LABEL_PINDAH_MINI = "Pindah kelompok atau jam dengan admin"
LABEL_PINDAH_PRIVAT = "Pindah jam private dengan admin"
LABEL_GANTI_GURU = "Minta ganti guru"


def _les(kode: str, nama: str, **ganti) -> baca_modul.Les:
    dasar = dict(paket_kode=kode, paket_nama=nama, mode="online", sesi_selesai=3, total=8, jadwal_rutin="",
                 kelompok="Kelompok Bilangan" if kode == "mini" else None, berikutnya=None)
    return baca_modul.Les(**{**dasar, **ganti})


def _href(isi: str, label: str) -> str:
    cocok = re.search(r'<a [^>]*href="([^"]+)"[^>]*>' + re.escape(label) + " →</a>", isi)
    assert cocok, "tautan %r tidak ada" % label
    return html_lib.unescape(cocok.group(1))


def _teks(href: str) -> str:
    return urllib.parse.unquote(href.split("?text=", 1)[1])


def test_pesan_ganti_mini_memuat_kode_kelas_dan_nama_paket():
    # Arrange
    les = _les("private", "Private")
    # Act
    isi = kartu.blok(les, None, NAMA_ANAK, pilihan_lain=True, kelas=4, nomor_wa=NOMOR_ADMIN, kode_murid=KODE)
    # Assert
    assert _teks(_href(isi, LABEL_MINI)) == (
        "Halo Admin Jagomat, saya ingin ganti ke Mini Class untuk anak dengan kode murid JM-K7P-4QX "
        "(Kelas 4, paket Private).")


def test_pesan_jeda_pindah_dan_ganti_guru_membawa_kelas_dan_nama_paket_mini():
    # Arrange
    les = _les("mini", "Mini Class")
    # Act
    isi = kartu.blok(les, None, NAMA_ANAK, pilihan_lain=True, kelas=2, nomor_wa=NOMOR_ADMIN, kode_murid=KODE)
    # Assert
    rincian = " (Kelas 2, paket Mini Class)."
    assert _teks(_href(isi, LABEL_JEDA)) == (
        "Halo Admin Jagomat, saya ingin jeda atau berhenti dulu untuk anak dengan kode murid JM-K7P-4QX" + rincian)
    assert _teks(_href(isi, LABEL_PINDAH_MINI)) == (
        "Halo Admin Jagomat, saya ingin pindah kelompok/jam Mini Class untuk anak dengan kode murid JM-K7P-4QX"
        + rincian)
    assert _teks(_href(isi, LABEL_GANTI_GURU)) == (
        "Halo Admin Jagomat, saya ingin minta ganti guru untuk anak dengan kode murid JM-K7P-4QX" + rincian)


def test_pesan_pindah_private_memuat_kelas_dan_nama_paket():
    isi = kartu.blok(_les("private", "Private"), None, NAMA_ANAK, pilihan_lain=False, kelas=6,
                     nomor_wa=NOMOR_ADMIN, kode_murid=KODE)
    assert _teks(_href(isi, LABEL_PINDAH_PRIVAT)) == (
        "Halo Admin Jagomat, saya ingin pindah jam Private untuk anak dengan kode murid JM-K7P-4QX"
        " (Kelas 6, paket Private).")


def test_kelas_kosong_pesan_tanpa_kata_kelas():
    isi = kartu.blok(_les("private", "Private"), None, NAMA_ANAK, pilihan_lain=True, kelas=None,
                     nomor_wa=NOMOR_ADMIN, kode_murid=KODE)
    teks = _teks(_href(isi, LABEL_MINI))
    assert teks.endswith("kode murid JM-K7P-4QX (paket Private).")
    assert "Kelas" not in teks


def test_kelas_dan_nama_paket_kosong_pesan_hanya_kode_murid():
    isi = kartu.blok(_les("private", ""), None, NAMA_ANAK, pilihan_lain=True, kelas=None,
                     nomor_wa=NOMOR_ADMIN, kode_murid=KODE)
    assert _teks(_href(isi, LABEL_MINI)).endswith("untuk anak dengan kode murid JM-K7P-4QX.")


def test_pesan_tidak_memuat_nama_anak_nama_guru_atau_nomor_admin():
    # Arrange: nama guru tampil di kartu sebagai kontrol positif, tetapi tidak boleh masuk pesan
    les = _les("private", "Private", guru=NAMA_GURU)
    # Act
    isi = kartu.blok(les, None, NAMA_ANAK, pilihan_lain=True, kelas=4, nomor_wa=NOMOR_ADMIN, kode_murid=KODE)
    # Assert
    assert NAMA_GURU in isi
    for label in (LABEL_MINI, LABEL_JEDA, LABEL_PINDAH_PRIVAT, LABEL_GANTI_GURU):
        teks = _teks(_href(isi, label))
        assert "Raka" not in teks and "Sintetis" not in teks and NAMA_GURU not in teks
        assert "6281200000001" not in teks


def _siapkan_dua_anak(tmp_path, monkeypatch):
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    monkeypatch.setattr(database, "BAWAAN", utama)
    monkeypatch.setattr(admin_store, "BAWAAN", tmp_path / "ledger-belum-dipasang.db")
    with database.buka(utama) as kon:
        anak_a = database.tambah_siswa(kon, NAMA_ANAK, pemilik="guru-uji")
        anak_b = database.tambah_siswa(kon, NAMA_ANAK_LAIN, pemilik="guru-uji")
        kon.execute("INSERT INTO profil_belajar (siswa_id, kelas_sekolah, revisi) VALUES (?, ?, 1)", (anak_a, 4))
        kon.execute("INSERT INTO profil_belajar (siswa_id, kelas_sekolah, revisi) VALUES (?, ?, 1)", (anak_b, 2))
        kon.commit()
    return utama, anak_a, anak_b


def test_kumpulkan_membaca_kelas_setiap_anak_dari_sesinya(tmp_path, monkeypatch):
    # Arrange
    utama, anak_a, anak_b = _siapkan_dua_anak(tmp_path, monkeypatch)
    # Act
    with database.buka(utama) as kon:
        data_a = data_modul.kumpulkan(kon, ID_AKUN, anak_a, SEKARANG, baca_saja=True)
        data_b = data_modul.kumpulkan(kon, ID_AKUN, anak_b, SEKARANG, baca_saja=True)
    # Assert
    assert (data_a.kelas, data_b.kelas) == (4, 2)


def test_halaman_anak_a_hanya_memuat_kelas_dan_paket_anak_a(tmp_path, monkeypatch):
    # Arrange: anak B kelas 2, anak A kelas 4; halaman dibuka untuk anak A
    utama, anak_a, _anak_b = _siapkan_dua_anak(tmp_path, monkeypatch)
    with database.buka(utama) as kon:
        data_a = data_modul.kumpulkan(kon, ID_AKUN, anak_a, SEKARANG, baca_saja=True)
    data_a = dataclasses.replace(data_a, nama_anak=NAMA_ANAK, kode_murid=KODE)
    # Act
    isi = halaman.halaman_isi(data_a, False, tautan_paket=True, les=_les("private", "Private"),
                              nomor_wa=NOMOR_ADMIN, pilihan_lain=True, baca_saja=False).decode("utf-8")
    # Assert
    teks = _teks(_href(isi, LABEL_MINI))
    assert "(Kelas 4, paket Private)" in teks and "Kelas 2" not in teks

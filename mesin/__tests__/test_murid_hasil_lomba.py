"""Riwayat hasil resmi di halaman awal Latihan Lomba murid (7f): hanya milik anak sendiri, tanpa catatan Guru.

Memakai fixture `server` dan `jam` dari `test_contest_http` (feby = anak satu yang sudah ditugaskan ke event,
budi-uji = anak dua). Hasil dicatat lewat `lomba_hasil_resmi.catat`, data sintetis di tmp_path.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest  # noqa: F401 - fixture server/jam dipakai lewat import di bawah

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lomba_hasil_resmi as hasil_resmi  # noqa: E402
from test_contest_http import MURID_DUA, MURID_SATU, T0, _get, jam, server  # noqa: E402,F401

EVENT = "corexis_l1_matematika"
JUDUL_HASIL = "Hasil resmi"
CATATAN_GURU = "Catatan khusus Guru untuk orang tua"


def _catat(uji, siswa_id, hasil="perak", catatan=None):
    with uji.buka() as kon:
        hasil_resmi.catat(kon, EVENT, siswa_id, hasil, catatan, "guru-uji", T0)


def test_hasil_resmi_anak_sendiri_tampil_dengan_nama_pendek_dan_hasil(server):
    _catat(server, server.anak_satu, hasil="perak", catatan=CATATAN_GURU)

    respons = _get(server, "/murid/lomba", pengguna=MURID_SATU)
    teks = respons.isi.decode("utf-8")

    assert respons.kode == 200 and JUDUL_HASIL in teks
    assert "Grand Final Corexis · Medali perak" in teks


def test_catatan_guru_tidak_tampil_di_sisi_murid(server):
    _catat(server, server.anak_satu, catatan=CATATAN_GURU)

    teks = _get(server, "/murid/lomba", pengguna=MURID_SATU).isi.decode("utf-8")

    assert JUDUL_HASIL in teks and CATATAN_GURU not in teks


def test_hasil_anak_lain_tidak_tampil_di_halaman_murid_ini(server):
    _catat(server, server.anak_dua, hasil="emas")

    teks = _get(server, "/murid/lomba", pengguna=MURID_SATU).isi.decode("utf-8")

    assert JUDUL_HASIL not in teks and "Medali emas" not in teks


def test_bagian_hasil_tidak_tampil_bila_anak_belum_punya_hasil(server):
    teks = _get(server, "/murid/lomba", pengguna=MURID_DUA).isi.decode("utf-8")

    assert JUDUL_HASIL not in teks


KETERANGAN_UJI = "Penyelenggara uji sintetis"


def test_hasil_tidak_ikut_dan_catatannya_tidak_tampil_di_sisi_murid(server):
    _catat(server, server.anak_satu, hasil="tidak_ikut", catatan=CATATAN_GURU)

    teks = _get(server, "/murid/lomba", pengguna=MURID_SATU).isi.decode("utf-8")

    assert JUDUL_HASIL not in teks and CATATAN_GURU not in teks and "Tidak ikut" not in teks


def test_keterangan_event_tidak_tampil_di_sisi_murid(server):
    _catat(server, server.anak_satu, hasil="perak")
    with server.buka() as kon:
        kon.execute("UPDATE lomba_event SET keterangan = ? WHERE id = ?", (KETERANGAN_UJI, EVENT))

    teks = _get(server, "/murid/lomba", pengguna=MURID_SATU).isi.decode("utf-8")

    assert JUDUL_HASIL in teks and KETERANGAN_UJI not in teks

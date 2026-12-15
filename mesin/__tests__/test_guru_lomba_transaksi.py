"""Lomba guru (Low #3, 4 Des 2026): cek `guru_akses` POST Catat hasil berada di transaksi tulis yang sama.

Spy pada `guru_akses.boleh_siswa` mencatat, di setiap cek selama POST, apakah koneksi sudah di dalam transaksi dan apakah
koneksi lain masih bisa mengambil kunci tulis. Bila cek terjadi sebelum BEGIN IMMEDIATE, anak yang dipindah guru di antara cek
dan tulis bisa ikut tertulis. Data sintetis dari fixture `s` test_guru_lomba_v2.
"""
from __future__ import annotations

import sqlite3

from test_guru_lomba_v2 import (  # noqa: F401 - `s` adalah fixture 7d, dipakai ulang
    _aktifkan, raw, s,
)
from test_guru_lomba_panel import ARSIP, RUTE_HASIL, _hasil_tersimpan, _tambah_event, _token_hasil
import database  # noqa: E402
import guru_akses  # noqa: E402


def _pasang_spy(monkeypatch) -> list:
    """Ganti `boleh_siswa` dengan spy yang mencatat (in_transaction, koneksi lain bisa menulis) lalu meneruskan."""
    catatan = []
    asli = guru_akses.boleh_siswa

    def spy(kon, principal, siswa_id):
        lain = sqlite3.connect(str(database.BAWAAN), timeout=0, isolation_level=None)
        try:
            lain.execute("BEGIN IMMEDIATE")
            lain.execute("ROLLBACK")
            bisa_menulis = True
        except sqlite3.OperationalError:
            bisa_menulis = False
        finally:
            lain.close()
        catatan.append((kon.in_transaction, bisa_menulis))
        return asli(kon, principal, siswa_id)

    monkeypatch.setattr(guru_akses, "boleh_siswa", spy)
    return catatan


def test_catat_hasil_cek_akses_di_dalam_transaksi_tulis(s, monkeypatch):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)
    token = _token_hasil(s, ARSIP)
    catatan = _pasang_spy(monkeypatch)

    kode, header, _ = raw(s, RUTE_HASIL, data=[
        ("token", token), ("event", ARSIP), ("siswa", str(s.a1)), ("hasil", "perak")])

    assert kode == 303 and "hasil=dicatat" in header["location"]
    assert catatan and all(c == (True, False) for c in catatan), catatan
    assert _hasil_tersimpan(s) == [(ARSIP, s.a1, "perak")]


def test_akses_gagal_di_dalam_transaksi_404_dan_tanpa_tulis(s, monkeypatch):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)
    token = _token_hasil(s, ARSIP)
    asli = guru_akses.boleh_siswa
    panggilan = []

    def dipindah_setelah_daftar(kon, principal, siswa_id):
        """Anak masih milik guru saat daftar event dibaca, lalu sudah dipindah saat cek akhir sebelum tulis."""
        panggilan.append(siswa_id)
        return panggilan.count(s.a1) == 1 and asli(kon, principal, siswa_id)

    monkeypatch.setattr(guru_akses, "boleh_siswa", dipindah_setelah_daftar)

    kode, _, _ = raw(s, RUTE_HASIL, data=[
        ("token", token), ("event", ARSIP), ("siswa", str(s.a1)), ("hasil", "perak")])

    assert kode == 404 and panggilan.count(s.a1) == 2
    assert _hasil_tersimpan(s) == []

"""Halaman Laporan sesi di Panel Guru: pesan hasil simpan, keadaan hanya-dibaca, dan daftar laporan yang tertunda.

Di Panel Guru ketiganya pernah hilang: guru yang baru menekan "Simpan dan kirim" tidak melihat pesan apa pun, pertemuan
yang tidak bisa diisi tetap menampilkan form yang pasti ditolak, dan laporan tertunda tampil sebagai "Anak, Pertemuan 0".
Server HTTP sungguhan, data sintetis.
"""
from __future__ import annotations

import re

import pytest

from cek_http_kit import AKUN_A, server  # noqa: F401
from form_serial_kit import serialisasi_form
from harian_kit import jam  # noqa: F401
from test_guru_pertemuan_http import (  # noqa: F401  (fixture dan helper dari tes rute pertemuan)
    _form_dari_halaman,
    _halaman,
    _jalur,
    _kirim,
    berkas_catatan,
    jadwal,
)

PESAN = '<span class="v2-chip v2-c-hijau v2-chip-bungkus" role="status">%s</span>'
SETELAH_JENDELA = "2026-12-20T14:00:00"  # lebih dari 7 hari sesudah pertemuan 1 selesai
SETELAH_TIGA_SESI = "2026-11-28T14:00:00"  # Mini ke-3 dan Private ke-2 sudah lewat; jendela Mini ke-1 sudah tutup


def _badan(isi: str) -> str:
    return isi[isi.index("<main"):]


def _isian_peramban(isi: str) -> dict:
    """Semua isian form ala peramban, dengan topik dan kehadiran yang dipilih."""
    badan = _badan(isi)
    return {**dict(serialisasi_form(badan[badan.index('<form class="pertemuan-form-st"'):])), **_form_dari_halaman(isi)}


def _kartu_tertunda(isi: str) -> str:
    badan = _badan(isi)
    awal = badan.index("<h3>Laporan yang belum dikirim</h3>")
    return badan[awal:badan.index("</ul>", awal)]


@pytest.mark.parametrize("aksi,pesan", [("draf", "Catatan tersimpan."), ("kirim", "Catatan terkirim ke orang tua.")])
def test_pesan_hasil_simpan_tampil_setelah_dialihkan(server, jadwal, aksi, pesan):
    isian = _isian_peramban(_halaman(server, jadwal["mini_a1"]))
    catatan = {nama: "Sudah lancar." for nama in isian if nama.startswith("catatan")}  # tiap anak dan kelompok
    form = {**isian, **catatan, "aksi": aksi, "materi": "Pecahan senilai"}

    kode, isi, tajuk = _kirim(server, jadwal["mini_a1"], form)
    assert kode == 303, isi[:400]
    _kode, isi, _ = server.minta(tajuk["Location"], auth=AKUN_A)

    assert PESAN % pesan in isi
    assert 'name="aksi"' not in _badan(isi)
    assert ("Edit laporan" if aksi == "kirim" else "Lanjutkan mengisi") in isi
    assert "Pecahan senilai" in isi


def test_tambahan_ikut_laporan_dan_bisa_diedit(server, jadwal):
    import guru_pertemuan_aturan as aturan
    pid = jadwal["mini_a1"]
    isian = _isian_peramban(_halaman(server, pid))
    opsi = aturan.daftar_topik_jurnal()
    catatan = {k: "Lancar." for k in isian if k.startswith("catatan")}
    form = {**isian, **catatan, "aksi": "kirim", "materi": "Nilai tempat",
            "tambahan_1": opsi[1], "tambahan_2": opsi[2]}
    for buruk in (opsi[0], opsi[2], "asing"):
        assert _kirim(server, pid, {**form, "tambahan_1": buruk})[0] == 400
    assert _kirim(server, pid, form)[0] == 303
    isi = _halaman(server, pid)
    assert "Edit laporan" in isi and aturan.label_topik(opsi[2]) in isi
    _, edit, _ = server.minta(_jalur(pid) + "?edit=1", auth=AKUN_A)
    ulang = _isian_peramban(edit)
    assert ulang["tambahan_1"] == opsi[1] and ulang["tambahan_2"] == opsi[2]
    assert ulang["materi"] == "Nilai tempat"


def test_lewat_batas_isi_hanya_dibaca_dengan_isian_terakhir(server, jadwal, jam):
    isi = _halaman(server, jadwal["mini_a1"])
    assert _kirim(server, jadwal["mini_a1"], _form_dari_halaman(isi, status="izin"))[0] == 303
    jam.nilai = SETELAH_JENDELA

    badan = _badan(_halaman(server, jadwal["mini_a1"]))

    assert "<h3>Hanya dibaca</h3>" in badan and "Jendela pencatatan sudah ditutup" in badan
    assert "Topik: " in badan and "Status: Izin" in badan
    assert "<textarea" not in badan and 'name="token"' not in badan and "Simpan dan kirim" not in badan


def test_laporan_tertunda_menyebut_nama_dan_menaut_ke_isiannya(server, jadwal, jam):
    jam.nilai = SETELAH_TIGA_SESI

    kartu = _kartu_tertunda(_halaman(server, jadwal["mini_a2"]))

    tautan = dict(re.findall(r'href="(/guru/pertemuan/\d+)">([^<]+)</a>', kartu))
    assert sorted(tautan.values()) == ["Anak Sintetis Beta", "Anak Sintetis Beta", "Mini Alfa"]
    assert tautan[_jalur(jadwal["privat_a1"])] == "Anak Sintetis Beta"
    assert _jalur(jadwal["mini_a2"]) not in tautan, "pertemuan yang sedang dibuka tidak perlu ditawarkan lagi"
    assert "Private · Rabu, 25 Nov · pertemuan 1" in kartu and "Mini Class · Sabtu, 28 Nov · pertemuan 3" in kartu
    assert "Pertemuan 0" not in kartu


def test_tanpa_laporan_tertunda_menyebut_semua_sudah_dikirim(server, jadwal):
    assert "Semua laporan sudah dikirim." in _kartu_tertunda(_halaman(server, jadwal["mini_a1"]))


def test_pratinjau_orang_tua_satu_judul_saja(server, jadwal):
    badan = _badan(_halaman(server, jadwal["mini_a1"]))

    assert badan.count("Yang dilihat orang tua") == 1

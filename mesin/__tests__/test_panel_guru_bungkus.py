"""Halaman guru selain beranda memakai bungkus Panel Guru yang sama: menu samping, menu aktif, dan lencana hitungan.

Termasuk layar sesi setelah guru menyimpan koreksi atau konfirmasinya ditolak; dua keadaan itu pernah kembali ke tampilan
lama tanpa menu."""
from __future__ import annotations

import re

import pytest

import admin_store
import database
import guru_jadwal_tetap_dasar as tetap
import guru_pertemuan_dasar as dasar
import schema_jadwal
import schema_tagihan_catatan
import teacher_pages
from cek_http_kit import AKUN_A, minta_mentah, server, tambah_anak  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_jadwal_http import _isi_contoh
from test_teacher_corrections import FormKoreksi


@pytest.fixture(autouse=True)
def berkas_catatan(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(tetap.ENV_DB, str(tmp_path / "guru-jadwal-tetap-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def sesi_selesai(server) -> int:  # noqa: F811
    """Sesi diagnosis milik guru A: dua soal dijawab benar, satu soal salah tanpa kode."""
    anak = tambah_anak(server, "Anak Sintetis", "guru", None)
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, anak, seed=71, level="P3", jumlah_soal=3)
        isi = {}
        for n, b in enumerate(database.isi_sesi(kon, sesi)):
            sid = b["sesi_soal_id"]
            isi.update({"jwb_%d" % sid: b["kunci"] if n else "999999", "cara_%d" % sid: "Menghitung satu per satu.", "kode_%d" % sid: ""})
        teacher_pages.simpan_sesi(kon, sesi, isi)
        database.tandai_selesai(kon, sesi)
    return sesi


def _menu_aktif(isi: str) -> str:
    cocok = re.search(r'<a href="([^"]+)"(?: class="[^"]*")? aria-current="page">', isi)
    return cocok.group(1) if cocok else ""


@pytest.mark.parametrize("jalur,menu_aktif", (
    ("/guru/periksa", "/guru/tugas-penilaian"), ("/guru/jadwal-tetap", "/guru/jadwal-tetap"), ("/guru/murid", "/guru/murid")))
def test_halaman_memakai_panel_dan_menu(server, jadwal, jalur, menu_aktif):
    kode, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert kode == 200
    assert _menu_aktif(isi) == menu_aktif


def test_lencana_tak_muncul_bila_tidak_ada_antrean(server, jadwal, jam):
    jam.nilai = "2026-11-20T01:55:00"  # sebelum pertemuan pertama: belum ada catatan yang tertunggak
    _, isi, _ = server.minta("/guru/periksa", auth=AKUN_A)
    assert 'class="v2-badge"' not in isi


def test_simpan_koreksi_sesi_tetap_di_panel(server, sesi_selesai):
    _, awal, _ = server.minta("/sesi/%d" % sesi_selesai, auth=AKUN_A)

    kode, isi, _ = minta_mentah(server, "/sesi/%d" % sesi_selesai, AKUN_A, FormKoreksi(awal, sesi_selesai).data)

    assert kode == 200
    assert _menu_aktif(awal) == _menu_aktif(isi) == "/guru/murid"


def test_konfirmasi_belum_lengkap_tetap_di_panel(server, sesi_selesai):
    _, awal, _ = server.minta("/sesi/%d" % sesi_selesai, auth=AKUN_A)

    kode, isi, _ = minta_mentah(server, "/sesi/%d/konfirmasi" % sesi_selesai, AKUN_A, FormKoreksi(awal, sesi_selesai).data)

    assert kode == 400 and "soal yang perlu ditinjau" in isi
    assert _menu_aktif(isi) == "/guru/murid"

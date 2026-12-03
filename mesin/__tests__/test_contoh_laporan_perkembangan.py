"""Contoh publik Laporan Perkembangan (`/contoh-laporan-perkembangan`): data sintetis, tanpa DB.

Server nyata (`ServerUji`) untuk GET dan POST anonim. Tautan ajakan di layar cek ulang anak diuji lewat
`cek_ulang_http._halaman_status`, sehingga gerbang cek ulang tidak perlu menyala.
"""
from __future__ import annotations

import base64
import hashlib
import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_store  # noqa: E402
import cek_gratis_skor  # noqa: E402
import laporan_perkembangan_materi as lpm  # noqa: E402
import cek_ulang  # noqa: E402
import cek_ulang_http  # noqa: E402
import contoh_laporan_perkembangan as contoh  # noqa: E402
import database  # noqa: E402
from http_test_kit import ServerUji  # noqa: E402

PENANDA = "Contoh dengan data sintetis"
POLA_KODE_TUNGGAL = re.compile(r">\s*[BKHETN]\s*<")
POLA_SKRIP = re.compile(rb"<script>(.*?)</script>", re.S)


def _hash(badan: bytes) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(badan).digest()).decode("ascii") + "'"


def _script_src(csp: str) -> list:
    for bagian in csp.split(";"):
        potong = bagian.split()
        if potong and potong[0] == "script-src":
            return potong[1:]
    return []


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.delenv("FUNNEL_AKTIF", raising=False)
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        yield uji
    finally:
        uji.berhenti()


def test_contoh_laporan_terbuka_tanpa_login_dan_memuat_penanda_sintetis(server):
    # Act
    kode, isi, _ = server.minta(contoh.JALUR)

    # Assert
    assert kode == 200
    assert PENANDA in isi
    assert "Contoh Anak" in isi


def test_contoh_laporan_tidak_membuka_db_dan_tetap_200(server, monkeypatch):
    # Arrange: setiap upaya membuka DB dicatat. Pembaca dukungan/profil menelan galat DB,
    # jadi galat saja tidak cukup membuktikan tidak ada pembukaan.
    panggilan = []

    def _catat(*args, **_kwargs):
        panggilan.append(args)
        raise AssertionError("halaman contoh tidak boleh membuka DB")

    monkeypatch.setattr(sqlite3, "connect", _catat)
    monkeypatch.setattr(database, "buka", _catat)
    monkeypatch.setattr(admin_store, "buka_baca", _catat)
    monkeypatch.setattr(admin_store, "buka", _catat, raising=False)

    # Act
    kode, isi, _ = server.minta(contoh.JALUR)

    # Assert
    assert panggilan == []
    assert kode == 200
    assert PENANDA in isi


def test_sufiks_dan_post_contoh_laporan_bukan_200(server):
    # Act
    kode_sufiks, _, _ = server.minta(contoh.JALUR + "/x")
    kode_post, _, _ = server.minta(contoh.JALUR, method="POST")

    # Assert
    assert kode_sufiks != 200
    assert kode_post != 200


def test_header_csp_berhash_untuk_semua_skrip_inline_halaman(server):
    # Act
    kode, isi, tajuk = server.minta(contoh.JALUR, biner=True)

    # Assert: skrip kartu (cetak) dan skrip kerangka publik ikut ter-hash
    skrip = POLA_SKRIP.findall(isi)
    assert kode == 200 and skrip
    assert sorted(set(_script_src(tajuk["Content-Security-Policy"]))) == sorted({_hash(b) for b in skrip})


def test_kartu_contoh_memuat_tanggal_perubahan_dan_per_materi(server):
    # Act
    kode, isi, _ = server.minta(contoh.JALUR)

    # Assert: kartu dari renderer orang tua, bukan halaman kosong
    assert kode == 200
    assert 'id="judul-perkembangan"' in isi
    assert "Cek 2 Nov → cek ulang 30 Nov" in isi
    assert "Perubahan per materi" in isi
    assert "Guru Contoh" in isi


def test_data_contoh_skor_dan_baris_per_materi_sesuai_angka_tabel():
    # Arrange / Act
    data = contoh.bangun_data()
    baris = {b["materi"]: (b["awal"], b["akhir"], b["total"]) for b in data["per_materi"]["baris"]}

    # Assert
    assert data["awal"]["skor"] == cek_gratis_skor.hitung_skor(11, 20)
    assert data["akhir"]["skor"] == cek_gratis_skor.hitung_skor(16, 20)
    assert baris["Pecahan"] == (1, 3, 4)
    assert baris["Geometri"] == (2, 4, 4)


def test_ringkasan_kuat_sama_dengan_materi_dikuasai_di_baris_per_materi():
    # Arrange / Act: ringkasan atas dan baris per materi tidak boleh saling bertentangan di contoh publik
    data = contoh.bangun_data()
    akhir = data["akhir"]["ringkasan"]
    dikuasai = {b["materi"] for b in data["per_materi"]["baris"] if b["status"] == lpm.STATUS_DIKUASAI}

    # Assert
    assert set(akhir["kuat"]) == dikuasai == {"Bilangan dasar", "Geometri"}
    assert akhir["perlu"] == ["Pecahan", "Pengukuran", "Data & diagram"]
    assert data["awal"]["ringkasan"]["kuat"] == []


def test_isi_contoh_tidak_memuat_kode_diagnosis_atau_kode_murid():
    # Act
    isi = contoh.halaman_contoh_laporan().decode("utf-8")

    # Assert
    for kata in ("malrule", "kode_final", "Kode murid"):
        assert kata not in isi
    assert POLA_KODE_TUNGGAL.search(isi) is None


@pytest.mark.parametrize("keadaan", [cek_ulang.BELUM, cek_ulang.BERJALAN])
def test_tautan_contoh_tampil_di_layar_cek_ulang_sebelum_laporan_ada(keadaan):
    # Act
    isi = cek_ulang_http._halaman_status(keadaan, {}).decode("utf-8")

    # Assert
    assert f'<a href="{contoh.JALUR}">{contoh.COPY_TAUTAN}</a>' in isi


def test_tautan_contoh_tidak_tampil_saat_cek_ulang_sudah_selesai():
    # Act
    isi = cek_ulang_http._halaman_status(cek_ulang.SELESAI).decode("utf-8")

    # Assert
    assert contoh.JALUR not in isi

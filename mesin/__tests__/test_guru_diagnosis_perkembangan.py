"""Kartu "Perkembangan Peta Kemampuan" di tab Latihan & Diagnosis (T4a-5): baca saja dari laporan Peta terbit."""
from __future__ import annotations

import logging

import pytest

import database
import guru_diagnosis_baca as diag
import guru_diagnosis_pages as halaman
import peta_laporan_store
from cek_http_kit import AKUN_A, server  # noqa: F401
from harian_kit import jam  # noqa: F401
import learning_cycle_http
from test_guru_anak_v2 import _jalur, berkas_ekstra, dunia, v2_hidup  # noqa: F401

_PER_MATERI = [
    {"materi": "Pecahan", "benar": 0, "total": 4},
    {"materi": "Bilangan cacah", "benar": 4, "total": 4},
    {"materi": "Perkalian", "benar": 2, "total": 3},
]
_LAPORAN = {"isi": {"per_materi": _PER_MATERI}, "catatan": "catatan", "diterbitkan": "2026-11-20T10:00:00"}


@pytest.fixture(autouse=True)
def laju_lega(monkeypatch):
    monkeypatch.setattr(learning_cycle_http, "_riwayat", {})


def _baca(tmp_path, siswa_id=7):
    path = tmp_path / "uji-perkembangan.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        sebelum = kon.total_changes
        hasil = diag.perkembangan_peta(kon, siswa_id)
        assert kon.total_changes == sebelum  # baca saja
    return hasil


def test_perkembangan_memakai_status_peta_v3_dan_urut_paling_perlu(tmp_path, monkeypatch):
    monkeypatch.setattr(peta_laporan_store, "terbit_terakhir", lambda kon, sid: _LAPORAN)

    daftar, terbit, terbaca = _baca(tmp_path)

    assert terbaca is True and terbit == "2026-11-20T10:00:00"
    assert daftar == [
        {"materi": "Pecahan", "status": "Belum dikuasai", "persen": 0},
        {"materi": "Perkalian", "status": "Perlu diperkuat", "persen": 67},
        {"materi": "Bilangan cacah", "status": "Dikuasai", "persen": 100},
    ]


def test_tanpa_laporan_terbit_kosong_dan_terbaca(tmp_path):
    assert _baca(tmp_path) == ([], None, True)


def test_isi_rusak_menjadi_tak_terbaca_dan_dicatat_tanpa_data(tmp_path, monkeypatch, caplog):
    def rusak(kon, sid):
        raise ValueError("isi laporan peta rusak Budi")
    monkeypatch.setattr(peta_laporan_store, "terbit_terakhir", rusak)

    with caplog.at_level(logging.WARNING):
        hasil = _baca(tmp_path)

    assert hasil == ([], None, False)
    assert "ValueError" in caplog.text and "Budi" not in caplog.text


def test_kartu_menampilkan_chip_tanggal_dan_tautan_laporan():
    isi = halaman._kartu_perkembangan({
        "siswa_id": 5, "peta_terbaca": True, "peta_terbit": "2026-11-20T10:00:00",
        "peta": [{"materi": "Pecahan <b>", "status": "Belum dikuasai", "persen": 0},
                 {"materi": "Perkalian", "status": "Dikuasai", "persen": 140}],
    })

    assert ">Perkembangan<" in isi and ">Peta Kemampuan</a>" in isi
    assert "Pecahan &lt;b&gt;" in isi and "<b>Pecahan" not in isi
    assert 'class="v2-koral" style="width:0%"' in isi and ">Belum dikuasai<" in isi
    assert 'class="v2-hijau" style="width:100%"' in isi and ">Dikuasai<" in isi  # persen dibatasi 0..100
    assert "terbit 20 November 2026" in isi
    assert 'href="/anak/5/peta"' in isi


def test_kartu_kosong_dan_tak_terbaca_tanpa_tautan():
    kosong = halaman._kartu_perkembangan({"siswa_id": 5, "peta": [], "peta_terbaca": True})
    gagal = halaman._kartu_perkembangan({"siswa_id": 5, "peta": [], "peta_terbaca": False})

    assert "Belum ada laporan Peta Kemampuan yang terbit" in kosong and "/anak/5/peta" not in kosong
    assert "belum bisa dibaca sekarang" in gagal and "/anak/5/peta" not in gagal


def test_tab_diagnosis_http_memuat_kartu_dari_laporan_terbit(server, dunia, monkeypatch):
    monkeypatch.setattr(peta_laporan_store, "terbit_terakhir",
                        lambda kon, sid: _LAPORAN if sid == dunia.rumah else None)

    kode, isi, _ = server.minta(_jalur(dunia.rumah) + "?tab=diagnosis", auth=AKUN_A)

    assert kode == 200
    assert ">Perkembangan<" in isi and ">Peta Kemampuan</a>" in isi
    assert "Bilangan cacah" in isi and "Belum dikuasai" in isi


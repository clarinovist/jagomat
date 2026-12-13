"""Bank Simulasi SASMO dibaca lewat sakelar admin `OSN_LOMBA_SASMO`; env hanya fallback (keputusan Pemilik 14 Des 2026).

(1) tanpa berkas DB, env dibaca persis seperti sebelumnya (hanya "1" menyalakan, nilai lain mati tanpa galat);
(2) baris DB menang atas env ke dua arah; (3) DB rusak mematikan walau env=1; (4) registri dan halaman admin memuat
sakelar ini di kelompok belajar di bawah Latihan Lomba. Semua DB uji di tmp_path lewat SAKELAR_BERKAS_DB; data sintetis.
"""
from __future__ import annotations

import os

import pytest

import admin_sakelar_pages as halaman
import contest_bank as B
import contest_core as C
import feature_switch as fs
import sakelar_registry as reg
import sasmo_gate

NAMA = "OSN_LOMBA_SASMO"
SEED_KOSONG = {nama: False for nama in fs.NAMA_SAKELAR}
SASMO = C.BANK_SASMO_KELAS[0]


@pytest.fixture(autouse=True)
def lingkungan_bersih(monkeypatch):
    monkeypatch.delenv(NAMA, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


@pytest.fixture
def berkas(tmp_path, monkeypatch):
    path = tmp_path / "sakelar.db"
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(path))
    return path


def _atur(path, aktif, revisi=1):
    return fs.ubah(NAMA, aktif, actor_id="uji", revisi_diharapkan=revisi, seed=SEED_KOSONG, path=path)


@pytest.mark.parametrize("nilai,aktif", [(None, False), ("0", False), ("1", True), (" 1 ", True),
                                         ("", False), ("true", False), ("2", False)])
def test_tanpa_db_env_dibaca_seperti_sebelumnya(nilai, aktif, berkas, monkeypatch):
    if nilai is not None:
        monkeypatch.setenv(NAMA, nilai)
    assert not berkas.exists()
    assert B.sasmo_aktif() is aktif
    assert B.bank_sah(SASMO) is aktif
    assert (SASMO in B.daftar_bank()) is aktif


def test_baris_db_hidup_menang_atas_env_kosong(berkas):
    _atur(berkas, True)
    assert B.sasmo_aktif() is True
    assert B.bank_sah(SASMO) and set(C.BANK_SASMO_KELAS) <= set(B.daftar_bank())


def test_baris_db_mati_menang_atas_env_satu(berkas, monkeypatch):
    monkeypatch.setenv(NAMA, "1")
    _atur(berkas, True)
    _atur(berkas, False, revisi=2)
    assert B.sasmo_aktif() is False
    assert not B.bank_sah(SASMO) and SASMO not in B.daftar_bank()
    assert os.environ[NAMA] == "1"  # env tidak disentuh


def test_db_rusak_mematikan_walau_env_satu(berkas, monkeypatch):
    berkas.write_bytes(b"bukan sqlite" * 64)
    monkeypatch.setenv(NAMA, "1")
    assert B.sasmo_aktif() is False


def test_bank_lain_tidak_bergantung_sakelar_sasmo(berkas):
    assert {"lomba_level_1", "lomba_level_2", "osn_k", "osn_p"} <= set(B.daftar_bank())
    _atur(berkas, True)
    assert {"lomba_level_1", "lomba_level_2", "osn_k", "osn_p"} <= set(B.daftar_bank())


def test_registri_dan_gerbang_memakai_nama_yang_sama():
    assert sasmo_gate.NAMA_SAKELAR == B.SAKELAR_SASMO == NAMA
    assert fs.NAMA_SAKELAR[-1] == NAMA
    info = reg.info(NAMA)
    assert info.kelompok == reg.KELOMPOK_BELAJAR and info.dari_env is sasmo_gate.dari_env
    assert "SASMO" in info.label and info.akibat_mati


def test_halaman_admin_menaruhnya_di_bawah_latihan_lomba():
    belajar = dict((kunci, nama) for kunci, _judul, nama in halaman.AREA)["belajar"]
    assert NAMA in belajar and belajar.index(NAMA) > belajar.index("OSN_LOMBA")
    assert halaman.INDUK[NAMA] == "OSN_LOMBA"

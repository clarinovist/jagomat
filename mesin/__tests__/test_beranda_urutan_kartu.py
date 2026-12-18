"""Urutan kartu beranda anak (mockup Ruang Anak): "Latihan lainnya" tepat sesudah latihan utama dan sebelum Latihan Harian
(tanpa paket les), serta kartu Mode Lomba di atas Latihan Harian (dengan paket les). Data sintetis."""
import pytest

import database
import student_pages

HARIAN = '<section id="uji-harian"></section>'
LOMBA = '<section id="uji-lomba"></section>'
CEK = '<section id="uji-cek"></section>'
PROMO = '<section id="uji-promo"></section>'


@pytest.fixture()
def db(tmp_path, monkeypatch):
    jalur = tmp_path / "urutan.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _halaman(db, monkeypatch, *, tugas_lain: bool, **varian) -> str:
    monkeypatch.setattr(student_pages, "_kartu_lomba", lambda *a, **k: LOMBA)
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, "Anak Sintetis", "P4", pemilik="guru")
        for seed in range(1, 3 if tugas_lain else 2):
            database.buat_sesi(kon, siswa, seed, level="P4")
        return student_pages.halaman_daftar_sesi_baru(
            kon, siswa, "Anak Sintetis", kartu_harian=HARIAN, **varian).decode()


def test_tanpa_paket_latihan_lainnya_tepat_sesudah_latihan_utama_dan_sebelum_latihan_harian(db, monkeypatch):
    isi = _halaman(db, monkeypatch, tugas_lain=True, kartu_cek=CEK, promo_langganan=PROMO, lomba_aktif=True)

    assert isi.count('id="judul-lain"') == 1
    assert isi.index('id="uji-cek"') < isi.index('id="judul-lain"') < isi.index('id="uji-harian"')
    assert isi.index('id="uji-harian"') < isi.index('id="uji-promo"') < isi.index('id="uji-lomba"')  # promo dan Lomba tetap di bawah


def test_tanpa_paket_dan_tanpa_latihan_lain_tidak_ada_bagian_latihan_lainnya(db, monkeypatch):
    isi = _halaman(db, monkeypatch, tugas_lain=False, lomba_aktif=True)

    assert 'id="judul-lain"' not in isi and isi.count('id="uji-lomba"') == 1
    assert isi.index('id="uji-harian"') < isi.index('id="uji-lomba"')  # tanpa paket: Lomba tetap di posisi lama


def test_dengan_paket_kartu_lomba_tepat_di_atas_latihan_harian_dan_tidak_ganda(db, monkeypatch):
    isi = _halaman(db, monkeypatch, tugas_lain=True, ada_paket=True, lomba_aktif=True, kartu_cek=CEK,
                   promo_langganan=PROMO)

    assert isi.count('id="uji-lomba"') == 1 and 'id="judul-lain"' not in isi  # K1: tanpa "Latihan lainnya"
    assert isi.index('id="uji-cek"') < isi.index('id="uji-lomba"') < isi.index('id="uji-harian"')
    assert isi.index('id="uji-harian"') < isi.index('id="uji-promo"')


def test_dengan_paket_tanpa_lomba_aktif_tidak_ada_kartu_lomba(db, monkeypatch):
    isi = _halaman(db, monkeypatch, tugas_lain=False, ada_paket=True, lomba_aktif=False)

    assert 'id="uji-lomba"' not in isi and 'id="uji-harian"' in isi

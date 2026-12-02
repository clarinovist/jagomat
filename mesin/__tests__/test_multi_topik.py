"""Poin 4 tahap 2 — sesi CUSTOM lintas beberapa topik pilihan guru.

Sudah ada "campuran" (semua topik sekaligus) dan topik tunggal. Yang
belum: guru memilih SEBAGIAN topik, misalnya "geometri datar + pengukuran
saja" untuk anak yang lemah di dua itu.

Kontrak yang dikunci:
  1. `topics.gabungan([...])` membuat paket sintetis di memori — TIDAK
     mendaftarkan apa pun ke registri global (paket ad-hoc per permintaan,
     bukan state yang bocor antar-request).
  2. Komposisinya interleave antar-topik terpilih, seperti campuran.
  3. Satu topik saja -> sama dengan topik itu sendiri (tidak bikin paket).
  4. Topik tak dikenal -> ditolak, bukan diam-diam dilewati.
  5. Sesi tersimpan membawa daftar topiknya sehingga bisa direplay.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
import topics  # noqa: E402
from http_test_kit import SANDI_GURU, ServerUji  # noqa: E402


@pytest.fixture()
def db(tmp_path, monkeypatch):
    p = tmp_path / "uji.db"
    database.siapkan(p)
    monkeypatch.setattr(database, "BAWAAN", p)
    return p


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    yield s
    s.berhenti()


# ── 1. topics.gabungan ────────────────────────────────────────────────


def test_gabungan_dua_topik_isinya_dari_keduanya():
    paket = topics.gabungan(["geometri-datar", "pengukuran"])
    a = set(topics.ambil("geometri-datar").templates)
    b = set(topics.ambil("pengukuran").templates)
    assert set(paket.templates) == a | b
    komp = set(paket.komposisi_untuk("P5"))
    assert komp & a, "template geometri tidak ikut"
    assert komp & b, "template pengukuran tidak ikut"


def test_gabungan_tidak_mengotori_registri_global():
    """Paket ad-hoc tidak boleh jadi state global.

    Kalau ia terdaftar, dropdown topik akan penuh paket sekali-pakai dan
    dua permintaan berbeda bisa saling menimpa.
    """
    sebelum = set(topics.daftar_topik())
    topics.gabungan(["logika", "teori-bilangan"])
    assert set(topics.daftar_topik()) == sebelum


def test_gabungan_satu_topik_sama_dengan_topik_itu():
    paket = topics.gabungan(["logika"])
    assert paket.id == "logika"


def test_gabungan_topik_asing_ditolak():
    with pytest.raises(KeyError):
        topics.gabungan(["geometri-datar", "topik-hantu"])


def test_gabungan_kosong_ditolak():
    with pytest.raises(ValueError):
        topics.gabungan([])


def test_gabungan_buang_duplikat():
    paket = topics.gabungan(["logika", "logika"])
    assert paket.id == "logika"


def test_gabungan_bisa_membangkitkan_lembar():
    """Bukti paket sintetis benar-benar hidup, bukan cuma struktur."""
    import generator

    lembar = generator.buat_lembar(
        seed=11, level="P5", topik=topics.gabungan(["geometri-datar", "logika"]),
        jumlah_soal=8,
    )
    assert len(lembar.soal) == 8
    assert all(s.pembahasan for s in lembar.soal)


# ── 2. Sesi gabungan di DB ────────────────────────────────────────────


def test_buat_sesi_gabungan_menyimpan_id_topik(db):
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "AnakGab", pemilik="guru")
        ses = database.buat_sesi_gabungan(
            kon, sid, seed=31, topik_ids=["geometri-datar", "logika"],
            level="P5", jumlah_soal=8,
        )
        baris = kon.execute("SELECT topik FROM sesi WHERE id = ?", (ses,)).fetchone()
        isi = database.isi_sesi(kon, ses)
    assert baris["topik"] == "gabungan:geometri-datar,logika"
    assert len(isi) == 8


def test_sesi_gabungan_soalnya_dari_kedua_topik(db):
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "AnakGab2", pemilik="guru")
        ses = database.buat_sesi_gabungan(
            kon, sid, seed=77, topik_ids=["geometri-datar", "logika"],
            level="P5", jumlah_soal=12,
        )
        dipakai = {b["template_id"] for b in database.isi_sesi(kon, ses)}
    a = set(topics.ambil("geometri-datar").templates)
    b = set(topics.ambil("logika").templates)
    assert dipakai & a, "tidak ada soal geometri"
    assert dipakai & b, "tidak ada soal logika"


def test_sesi_gabungan_bisa_dibaca_ulang_dari_kolom_topik(db):
    """Replay: sesi lama harus tetap tahu paket gabungannya."""
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, "AnakGab3", pemilik="guru")
        ses = database.buat_sesi_gabungan(
            kon, sid, seed=5, topik_ids=["logika", "pengukuran"],
            level="P5", jumlah_soal=6,
        )
        nilai = kon.execute(
            "SELECT topik FROM sesi WHERE id = ?", (ses,)
        ).fetchone()["topik"]
    paket = topics.dari_sesi(nilai)
    assert paket.id == "gabungan:logika,pengukuran"


def test_dari_sesi_gabungan_rusak_jatuh_ke_bawaan():
    """Topik hilang tidak boleh membuat halaman sesi lama gagal."""
    paket = topics.dari_sesi("gabungan:logika,topik-yang-sudah-dihapus")
    assert paket.id == topics.TOPIK_BAWAAN


# ── 3. UI + rute HTTP ─────────────────────────────────────────────────



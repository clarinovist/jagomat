"""Integritas Ganti koordinator lembaga (butir F): data sintetis, tanpa jaringan.

Satu transaksi, semua prasyarat dicek sebelum menulis; penolakan dibuktikan
dengan membandingkan isi tabel sebelum/sesudah.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import database  # noqa: E402
import lembaga_koordinator as K  # noqa: E402
import lembaga_store as L  # noqa: E402
from test_admin_http_c import SANDI_ADMIN, server  # noqa: E402,F401

SANDI = "sandi-uji-koordinator-123"
LAMA, BARU, LUAR = "koor-lama-uji", "guru-baru-uji", "guru-luar-uji"
ADMIN_ID = "admin-uji-id"


@pytest.fixture()
def basis(server):
    for nama in (LAMA, BARU, LUAR):
        auth.tambah_akun(nama, SANDI + nama, "guru")
    with server.buka() as kon:
        lid = L.buat_lembaga(kon, nama="Les Koordinator Uji", pemilik=LAMA)
        L.tambah_anggota(kon, lembaga_id=lid, guru=BARU)
        anak = {
            "a": database.tambah_siswa(kon, "Anak Uji Satu", "P3", pemilik=LAMA),
            "b": database.tambah_siswa(kon, "Anak Uji Dua", "P4", pemilik=LAMA),
            "luar": database.tambah_siswa(kon, "Anak Di Luar", "P3", pemilik=LUAR),
        }
    server.lembaga_id, server.anak = lid, anak
    return server


def _keadaan(server):
    with server.buka() as kon:
        return tuple(
            tuple(tuple(r) for r in kon.execute(sql))
            for sql in (
                "SELECT id,nama,pemilik FROM lembaga ORDER BY id",
                "SELECT lembaga_id,guru FROM anggota_lembaga ORDER BY lembaga_id,guru",
                "SELECT id,nama,pemilik FROM siswa ORDER BY id",
                "SELECT siswa_id,lembaga_id,dari,ke,oleh FROM pindah_siswa ORDER BY id",
            )
        )


def _ganti(server, baru=BARU):
    with server.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        hasil = K.ganti(kon, server.lembaga_id, baru, ADMIN_ID)
        kon.commit()
    return hasil


def _tolak_tanpa_efek(server, baru=BARU, pengecualian=K.GantiKoordinatorDitolak):
    sebelum = _keadaan(server)
    with pytest.raises(pengecualian):
        _ganti(server, baru)
    assert _keadaan(server) == sebelum


def test_sukses_memindah_pemilik_dan_anak_serta_jejak(basis):
    hasil = _ganti(basis)
    assert hasil.status == K.STATUS_OK and hasil.jumlah_anak == 2
    with basis.buka() as kon:
        baris = L.lembaga_milik(kon, BARU)
        assert baris is not None and int(baris["id"]) == basis.lembaga_id
        assert L.anggota(kon, basis.lembaga_id) == (LAMA,)
        pemilik = {int(r[0]): r[1] for r in kon.execute("SELECT id,pemilik FROM siswa")}
        assert pemilik[basis.anak["a"]] == BARU
        assert pemilik[basis.anak["b"]] == BARU
        assert pemilik[basis.anak["luar"]] == LUAR
        jejak = kon.execute("SELECT dari,ke,oleh FROM pindah_siswa ORDER BY id").fetchall()
        assert len(jejak) == 2
        assert all(tuple(r) == (LAMA, BARU, ADMIN_ID) for r in jejak)


def test_idempoten_tanpa_tulisan(basis):
    sebelum = _keadaan(basis)
    hasil = _ganti(basis, LAMA)
    assert hasil.status == K.STATUS_SAMA and hasil.jumlah_anak == 0
    assert _keadaan(basis) == sebelum


def test_calon_bukan_anggota_ditolak(basis):
    with basis.buka() as kon:
        kon.execute("DELETE FROM anggota_lembaga WHERE guru=?", (BARU,))
    _tolak_tanpa_efek(basis)


def test_calon_nonaktif_ditolak(basis, monkeypatch):
    asli = auth.cari_akun
    monkeypatch.setattr(auth, "cari_akun", lambda n, *a, **k: (
        {**asli(n, *a, **k), "dinonaktifkan": True} if n == BARU else asli(n, *a, **k)))
    _tolak_tanpa_efek(basis)


def test_calon_peran_bukan_guru_ditolak(basis, monkeypatch):
    asli = auth.cari_akun
    monkeypatch.setattr(auth, "cari_akun", lambda n, *a, **k: (
        {**asli(n, *a, **k), "peran": "admin"} if n == BARU else asli(n, *a, **k)))
    _tolak_tanpa_efek(basis)


def test_calon_pemilik_lembaga_lain_ditolak(basis, monkeypatch):
    asli = L.lembaga_milik
    monkeypatch.setattr(L, "lembaga_milik", lambda kon, guru: (
        {"id": 999, "nama": "Lain", "pemilik": guru} if guru == BARU else asli(kon, guru)))
    _tolak_tanpa_efek(basis)


def test_calon_terikat_lembaga_lain_ditolak(basis, monkeypatch):
    asli = L.lembaga_dari_anggota
    monkeypatch.setattr(L, "lembaga_dari_anggota", lambda kon, guru: (
        {"id": 999, "nama": "Lain", "pemilik": LAMA} if guru == BARU else asli(kon, guru)))
    _tolak_tanpa_efek(basis)


def test_sesi_berjalan_ditolak_seperti_lepas_anggota(basis):
    with basis.buka() as kon:
        kon.execute(
            "INSERT INTO sesi(siswa_id,seed,tanggal,mulai) VALUES(?,?,?,?)",
            (basis.anak["a"], 1234, "2026-12-02", "2026-12-02T09:00:00"),
        )
    _tolak_tanpa_efek(basis, pengecualian=K.SesiBerjalan)


def test_pemulihan_terikat_ditolak(basis, monkeypatch):
    monkeypatch.setattr(K, "pemulihan_terikat", lambda kon, nama: True)
    _tolak_tanpa_efek(basis, pengecualian=K.PemulihanTertunda)


def test_intent_registrasi_pending_asli_mengikat_koordinator_lama(basis):
    """Bukan hanya monkeypatch: intent mode anak yang benar-benar tertunda tetap terdeteksi."""
    import json
    import admin_registration as reg
    akun_lama = auth.cari_akun(LAMA)
    mentah = auth.muat_sandi()
    mentah["registrasi_profil"] = {
        "op_" + "a" * 32: {
            "versi": 1, "target_id": "candidate_" + "b" * 32,
            "akun_id": akun_lama["id_akun"], "siswa_id": basis.anak["a"],
            "sequence_awal": 0, "sidik_perintah": "0" * 64,
            "alias_sidik": "1" * 64, "profil_sidik": "2" * 64,
            "pemilik_sidik": reg._sidik_registrasi(LAMA.casefold()),
            "status": "pending", "dibuat": 1,
            "kredensial": auth.buat_hash("sandi-anak-sintetis-123"),
        }
    }
    auth.BERKAS_SANDI.write_text(json.dumps(mentah))
    with basis.buka() as kon:
        assert K.pemulihan_terikat(kon, LAMA) is True
        assert K.pemulihan_terikat(kon, BARU) is False
    _tolak_tanpa_efek(basis, pengecualian=K.PemulihanTertunda)


def test_galat_di_tengah_menggulirkan_seluruh_transaksi(basis, monkeypatch):
    asli = L._tulis_pindah
    panggilan = {"n": 0}

    def gagal_di_kedua(*args, **kwargs):
        panggilan["n"] += 1
        if panggilan["n"] == 2:
            raise sqlite3.OperationalError("tulisan kedua gagal")
        return asli(*args, **kwargs)

    monkeypatch.setattr(L, "_tulis_pindah", gagal_di_kedua)
    sebelum = _keadaan(basis)
    # Tanpa transaksi luar: SAVEPOINT modul sendiri yang harus menjaga atomicitas.
    kon = sqlite3.connect(str(basis.db))
    kon.row_factory = sqlite3.Row
    try:
        with pytest.raises(sqlite3.OperationalError):
            K.ganti(kon, basis.lembaga_id, BARU, ADMIN_ID)
        kon.commit()
    finally:
        kon.close()
    assert panggilan["n"] == 2
    assert _keadaan(basis) == sebelum


def test_lembaga_tidak_ada_ditolak(basis):
    dengan = basis.lembaga_id
    basis.lembaga_id = 987654
    _tolak_tanpa_efek(basis)
    basis.lembaga_id = dengan


def test_nama_kembar_diberi_pembeda_di_koordinator_baru(basis):
    with basis.buka() as kon:
        database.tambah_siswa(kon, "Anak Uji Satu", "P3", pemilik=BARU)
    assert _ganti(basis).berubah
    with basis.buka() as kon:
        nama = sorted(r[0] for r in kon.execute("SELECT nama FROM siswa WHERE pemilik=?", (BARU,)))
    assert nama == ["Anak Uji Dua", "Anak Uji Satu", "Anak Uji Satu (2)"]


@pytest.mark.parametrize("isi", ["bukan json {", "[1, 2, 3]"])
def test_data_pendaftaran_tak_terbaca_gagal_tertutup(basis, isi):
    """Review keamanan 2 Des: berkas auth rusak/bukan dict -> ganti koordinator ditolak, bukan diloloskan."""
    asli = auth.BERKAS_SANDI.read_text()
    try:
        auth.BERKAS_SANDI.write_text(isi)
        with basis.buka() as kon:
            with pytest.raises(K.PemulihanTertunda):
                K.pemulihan_terikat(kon, LAMA)
    finally:
        auth.BERKAS_SANDI.write_text(asli)

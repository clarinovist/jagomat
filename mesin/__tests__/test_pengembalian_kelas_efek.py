"""Efek refund kelas (paket dicabut otomatis) pada status, akses, daftar, dan jadwal.

Skenario sintetis: order Private lunas, ditempatkan ke guru fiktif (8 pertemuan). Refund dicatat pada REFUND, sesudah
sesi ke-1 dimulai (lampau, tidak disentuh). Pertemuan mendatang dibatalkan; honor sesi yang sudah diajar tetap.
"""
from __future__ import annotations

import json

import pytest

import admin_hari_ini
import auth
import guru_akses
import guru_catatan_dasar as catatan_sesi
import guru_honor_dasar as hd
import guru_honor_hitung as ghh
import guru_pengganti
import guru_pertemuan_dasar as hadir_db
import jadwal_anak_baca
import jadwal_dasar as jd
import jadwal_store as js
import kelas_dasar as kd
import kelas_masa
import kelas_peserta
import kelas_putusan
import kelas_status as ks
import kelas_store
import kelas_tunggakan as kt
import pengembalian_kelas as pk
import pesanan
from kelas_kit import ADMIN, AKUN_A, lunas
from pengembalian_kelas_kit import (
    GURU, JAM, OPERASI, REFUND, SEBELUM_REFUND, SESUDAH_REFUND, TANGGAL, geser_hari, pertemuan,
    privat_berjalan, siapkan_db_refund,
)

PERIODE_UJI = "2026-11"
PERSEN_PRIVATE = 50


@pytest.fixture
def berjalan(tmp_path):
    path = siapkan_db_refund(tmp_path)
    with pesanan.buka(path, tulis_data=True) as kon:
        yield path, kon, privat_berjalan(kon)


def catat(kon, oid):
    return pk.catat_refund_kelas(kon, oid, OPERASI, ADMIN, "kebijakan", REFUND)


def status(kon, oid, kini):
    return ks.status_dari(ks.baris_order(kon, oid), ks.fakta_order(kon, oid), kini)


def ada_peserta(kon, oid, kini):
    return any(p.order_id == oid for p in kelas_peserta.daftar_peserta_aktif(kon, kini))


def ada_tunggakan(kon, kini):
    return any(t.siswa_id == 1 for t in kt.daftar_tunggakan(kon, kini))


def pasang_honor_sintetis(monkeypatch, oid, mulai_diajar):
    """Honor sintetis: hanya sesi yang sudah diajar (hadir + catatan terkirim); sesi lain tanpa catatan."""
    monkeypatch.setattr(hd, "aturan_aktif", lambda path=None: {
        "persen_private": PERSEN_PRIVATE, "persen_mini": 40, "tanggal_bayar": 5})
    monkeypatch.setattr(hd, "semua_rekening", lambda path=None: {})
    monkeypatch.setattr(hd, "status_bayar_periode", lambda periode, path=None: {})
    monkeypatch.setattr(guru_pengganti, "peta", lambda: {})
    monkeypatch.setattr(auth, "muat_akun", lambda path=None: [])
    monkeypatch.setattr(hadir_db, "terkini", lambda kunci, mulai, path=None: (
        {"hadir": {oid: "hadir"}} if mulai == mulai_diajar else {"hadir": {}}))
    monkeypatch.setattr(catatan_sesi, "terkini_per_siswa", lambda kunci, mulai, siswa_ids, path=None: (
        {sid: {"id": 1, "status": "terkirim", "guru_akun": GURU} for sid in siswa_ids}
        if mulai == mulai_diajar else {}))


def test_status_direfund_berlaku_sejak_waktu_refund(berjalan):
    _, kon, oid = berjalan
    catat(kon, oid)

    assert status(kon, oid, SEBELUM_REFUND) == kd.STATUS_AKTIF
    assert status(kon, oid, SESUDAH_REFUND) == kd.STATUS_DIREFUND


def test_pertemuan_mendatang_dibatalkan_dan_sesi_lampau_tetap(berjalan):
    _, kon, oid = berjalan
    sebelum = pertemuan(kon, oid)
    mendatang = [p for p in sebelum if p[1] >= REFUND]

    hasil = catat(kon, oid)

    sesudah = pertemuan(kon, oid)
    assert hasil["pertemuan_dibatalkan"] == len(mendatang) == 7
    assert [p for p in sesudah if p[2] == 1] == [(p[0], p[1], 1) for p in mendatang]
    assert sesudah[0] == sebelum[0]


def test_akses_harian_anak_berhenti_setelah_refund(berjalan):
    _, kon, oid = berjalan
    assert jadwal_anak_baca.ada_order_aktif_siswa(kon, 1, SEBELUM_REFUND) is True

    catat(kon, oid)

    assert jadwal_anak_baca.ada_order_aktif_siswa(kon, 1, SESUDAH_REFUND) is False


def test_akses_guru_berakhir_pada_waktu_refund(berjalan):
    _, kon, oid = berjalan
    assert guru_akses._akses_habis(kon, oid, SEBELUM_REFUND) is False

    catat(kon, oid)

    assert guru_akses._akses_habis(kon, oid, SESUDAH_REFUND) is True


def test_daftar_peserta_dan_berakhir_aktif_mengabaikan_paket_direfund(berjalan):
    _, kon, oid = berjalan
    assert ada_peserta(kon, oid, SEBELUM_REFUND)
    assert kelas_store.berakhir_aktif(kon, AKUN_A, 1, "private", SEBELUM_REFUND) is not None

    catat(kon, oid)

    assert not ada_peserta(kon, oid, SESUDAH_REFUND)
    assert kelas_store.berakhir_aktif(kon, AKUN_A, 1, "private", SESUDAH_REFUND) is None


def test_tunggakan_tidak_muncul_untuk_paket_yang_direfund(berjalan):
    _, kon, oid = berjalan
    berakhir = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE order_id=?", (oid,)).fetchone()[0]
    kini = geser_hari(berakhir, kt.HARI_TUNGGAKAN_MIN + 5)
    assert ada_tunggakan(kon, kini)

    catat(kon, oid)

    assert not ada_tunggakan(kon, kini)


def test_rantai_perpanjangan_mengabaikan_paket_direfund(berjalan):
    _, kon, oid = berjalan
    assert kelas_putusan._rantai_akses(kon, 1, "private", SEBELUM_REFUND)[2] > 0

    catat(kon, oid)

    assert kelas_putusan._rantai_akses(kon, 1, "private", SESUDAH_REFUND) == (SESUDAH_REFUND, SESUDAH_REFUND, 0)


def test_ringkasan_hari_ini_tidak_memuat_paket_direfund(berjalan):
    path, kon, oid = berjalan
    assert "private" in [paket for paket, _ in admin_hari_ini._baca_paket(path)]

    catat(kon, oid)

    assert "private" not in [paket for paket, _ in admin_hari_ini._baca_paket(path)]


def test_pertemuan_tidak_bisa_diubah_atau_dipulihkan_setelah_refund(berjalan):
    _, kon, oid = berjalan
    mendatang = next(p[0] for p in pertemuan(kon, oid) if p[1] >= REFUND)
    catat(kon, oid)

    with pytest.raises(jd.JadwalKonflik):
        js.batalkan_pertemuan(kon, ADMIN, mendatang, batal=False, sekarang=SESUDAH_REFUND)
    with pytest.raises(jd.JadwalKonflik):
        js.ubah_pertemuan(kon, ADMIN, mendatang, tanggal="2026-12-07", jam=JAM, sekarang=SESUDAH_REFUND)
    assert [p[2] for p in pertemuan(kon, oid) if p[0] == mendatang] == [1]


def test_penempatan_baru_ditolak_untuk_order_direfund(berjalan):
    _, kon, _ = berjalan
    kedua = lunas(kon, siswa=2, paket="private", n=2).order_id
    pk.catat_refund_kelas(kon, kedua, "op-sintetis-0002", ADMIN, "kebijakan", REFUND)

    with pytest.raises(jd.JadwalKonflik):
        js.tempatkan(kon, ADMIN, kedua, guru_id=GURU, tanggal="2026-12-07", jam=JAM, sekarang=SESUDAH_REFUND)


def test_masa_paket_anak_tidak_memuat_paket_direfund(berjalan):
    _, kon, oid = berjalan
    sebelum = kelas_masa.masa_paket_anak(kon, AKUN_A, 1, SEBELUM_REFUND)
    assert [m.kode_paket for m in sebelum] == ["private"]

    catat(kon, oid)

    assert kelas_masa.masa_paket_anak(kon, AKUN_A, 1, SESUDAH_REFUND) == ()


def test_honor_sesi_yang_sudah_diajar_tidak_berubah_oleh_refund(berjalan, monkeypatch):
    _, kon, oid = berjalan
    pasang_honor_sintetis(monkeypatch, oid, pertemuan(kon, oid)[0][1])
    sebelum = ghh.hitung_semua(kon, kon, PERIODE_UJI)

    catat(kon, oid)

    sesudah = ghh.hitung_semua(kon, kon, PERIODE_UJI)
    assert sebelum[GURU]["jumlah_sesi"] == 1 and sebelum[GURU]["total_rupiah"] > 0
    assert json.dumps(sesudah, sort_keys=True) == json.dumps(sebelum, sort_keys=True)

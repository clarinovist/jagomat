"""Momen WA dari penanganan jadwal (tindak lanjut P9-4): tiap cara di sesi_pengganti punya momen yang sesuai maksudnya.

- pengganti (izin guru, admin memilih guru pengganti) -> 'ganti' (Guru pengganti)
- jadwal_ulang (izin, jadwal diatur ulang dengan orang tua) -> 'ulang'
- ganti_guru (admin memindahkan murid permanen, izin_id kosong) -> TIDAK ADA momen: bukan guru berhalangan
- pengganti yang mengembalikan sesi ke guru asal (batal tawaran) -> TIDAK ADA momen
Data sintetis.
"""
from __future__ import annotations

import pytest

import guru_izin
import guru_izin_aturan
import wa_antrean
import test_admin_guru_serah as T
from test_admin_guru_serah import admin, siap  # noqa: F401
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401

KINI = T.KINI


@pytest.fixture(autouse=True)
def _izin_hidup(monkeypatch):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)


def _momen() -> list:
    with T.admin_store_buka() as kon:
        return wa_antrean._momen_izin(kon, KINI)


def _jenis() -> set:
    return {m["momen"] for m in _momen()}


def _sesi(siap, admin):
    oid = T._tempatkan(siap, admin)
    return oid, [p[0] for p in T._item(oid=oid).pertemuan]


def _tangani(pid: int, cara: str, guru, izin: bool = True) -> None:
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=cara, guru_id=guru, oleh=T._id(T.AKUN_ADMIN[0]), kini=KINI)


def test_ganti_guru_admin_tidak_jadi_momen_apa_pun(siap, admin):
    oid, _ = _sesi(siap, admin)
    T._jadwal_tetap("guru-x")
    T._pindah(oid, T._id("guru-x"))
    assert len(T._baris_ganti()) == 8 and _momen() == []


def test_pengganti_izin_jadi_momen_ganti_satu_per_anak(siap, admin):
    _, sesi = _sesi(siap, admin)
    _tangani(sesi[0], guru_izin.CARA_PENGGANTI, T._id("guru-x"))
    momen = _momen()
    assert [(m["momen"], m["ke"]) for m in momen] == [(wa_antrean.GANTI, 1)]


def test_jadwal_ulang_jadi_momen_ulang(siap, admin):
    _, sesi = _sesi(siap, admin)
    _tangani(sesi[1], guru_izin.CARA_JADWAL_ULANG, None)
    assert [m["momen"] for m in _momen()] == [wa_antrean.ULANG]


def test_pengganti_yang_mengembalikan_ke_guru_asal_bukan_momen(siap, admin):
    _, sesi = _sesi(siap, admin)
    _tangani(sesi[0], guru_izin.CARA_PENGGANTI, T._id("guru-b"))        # guru-b = guru asal sesi itu
    assert _momen() == []


def test_ganti_guru_sesudah_pengganti_menutup_momen_pengganti(siap, admin):
    oid, sesi = _sesi(siap, admin)
    _tangani(sesi[0], guru_izin.CARA_PENGGANTI, T._id("guru-x"))
    T._jadwal_tetap("guru-y")
    T._pindah(oid, T._id("guru-y"))
    assert _momen() == []


def test_pengganti_sesudah_ganti_guru_tetap_momen_ganti(siap, admin):
    oid, sesi = _sesi(siap, admin)
    T._jadwal_tetap("guru-y")
    T._pindah(oid, T._id("guru-y"))
    _tangani(sesi[0], guru_izin.CARA_PENGGANTI, T._id("guru-x"))
    assert [(m["momen"], m["ke"]) for m in _momen()] == [(wa_antrean.GANTI, 1)]


def test_pengganti_guru_asal_setelah_ganti_guru_tetap_momen_ganti(siap, admin):
    oid, sesi = _sesi(siap, admin)
    T._jadwal_tetap("guru-y")
    T._pindah(oid, T._id("guru-y"))                                   # pemegang sekarang guru-y; guru-b = guru asal dasar
    _tangani(sesi[0], guru_izin.CARA_PENGGANTI, T._id("guru-b"))
    assert [(m["momen"], m["ke"]) for m in _momen()] == [(wa_antrean.GANTI, 1)]


def test_pengembalian_ke_pemegang_hasil_ganti_guru_bukan_momen(siap, admin):
    oid, sesi = _sesi(siap, admin)
    T._jadwal_tetap("guru-y")
    T._pindah(oid, T._id("guru-y"))
    _tangani(sesi[0], guru_izin.CARA_PENGGANTI, T._id("guru-y"))      # pemegang sebelum baris ini = guru-y, bukan guru-b
    assert _momen() == []


def test_campuran_tiap_sesi_dengan_caranya_sendiri(siap, admin):
    oid, sesi = _sesi(siap, admin)
    _tangani(sesi[0], guru_izin.CARA_PENGGANTI, T._id("guru-x"))
    _tangani(sesi[1], guru_izin.CARA_JADWAL_ULANG, None)
    _tangani(sesi[2], guru_izin.CARA_GANTI_GURU, T._id("guru-y"))
    assert sorted((m["momen"], m["ke"]) for m in _momen()) == [(wa_antrean.GANTI, 1), (wa_antrean.ULANG, 2)]


def test_cara_tak_dikenal_tidak_menghasilkan_momen(siap, admin, monkeypatch):
    _, sesi = _sesi(siap, admin)
    monkeypatch.setattr(guru_izin, "penanganan", lambda **k: {sesi[0]: {"cara": "baru_nanti", "guru_id": None,
                                                                         "izin_id": None, "dibuat": KINI}})
    assert _momen() == []


def test_sakelar_izin_mati_tidak_ada_momen(siap, admin, monkeypatch):
    _, sesi = _sesi(siap, admin)
    _tangani(sesi[0], guru_izin.CARA_JADWAL_ULANG, None)
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: False)
    assert _momen() == []

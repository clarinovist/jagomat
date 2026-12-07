"""Momen WA "guru baru" (ganti guru permanen admin, Private): satu momen per anak per batch, dalam jendela. Data sintetis.

Batch = satu transaksi `tetapkan_banyak` (satu baris per pertemuan mendatang). Cara pengganti (izin sementara) tetap momen
'ganti'; sakelar izin tidak ikut menentukan momen ini.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import database
import guru_catatan_dasar as catatan
import guru_izin
import guru_izin_aturan
import wa_antrean
import wa_tanda
import test_admin_guru_serah as T
from harian_mutasi_kit import uji_mutasi
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_admin_guru_serah import admin, siap  # noqa: F401

KINI = T.KINI
KINI_LAMA = "2026-10-01T09:00:00"  # jauh di luar jendela 14 hari dari KINI
URL = "https://jagomat.id/ortu/tok-sintetis"
NAMA_ANAK = "Anak Alfa"
TES_JENDELA = "test_batch_di_luar_jendela_tidak_menghasilkan_momen"
TES_SATU_PER_BATCH = "test_batch_banyak_pertemuan_jadi_satu_momen_per_anak"


@pytest.fixture(autouse=True)
def _izin_hidup_dan_catatan(monkeypatch, tmp_path):
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))


@pytest.fixture()
def belajar(tmp_path):
    """DB belajar sintetis dengan satu anak (id 1, sama dengan order anak di fixture admin)."""
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        siswa = database.tambah_siswa(kon, NAMA_ANAK, tingkat="P4", pemilik="guru")
    assert siswa == 1
    return jalur


@pytest.fixture()
def url_stub(monkeypatch):
    monkeypatch.setattr(wa_antrean, "_url_tautan", lambda siswa_id: URL)


def _oid_anak(siap, admin) -> str:
    return T._tempatkan(siap, admin, siswa=1)


def _pertemuan(oid: str) -> list:
    return [p[0] for p in T._item(oid=oid).pertemuan]


def _batch(pids: list, guru: str, kini: str = KINI) -> None:
    guru_izin.tetapkan_banyak(pids, cara=guru_izin.CARA_GANTI_GURU, guru_id=T._id(guru),
                              oleh=T._id(T.AKUN_ADMIN[0]), kini=kini)


def _momen_di(kini: str = KINI) -> list:
    with T.admin_store_buka() as kon:
        return wa_antrean._momen_guru_baru(kon, kini)


def _berkas_salin() -> tuple:
    kit = sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))
    return tuple(kit) + ("conftest.py", "test_admin_guru_serah.py", "test_sisa_mockup_admin_http.py", Path(__file__).name)


def test_batch_banyak_pertemuan_jadi_satu_momen_per_anak(siap, admin):
    # Arrange
    pids = _pertemuan(_oid_anak(siap, admin))
    # Act
    _batch(pids, "guru-x")
    # Assert
    assert len(T._baris_ganti()) >= 3
    assert [m["momen"] for m in _momen_di()] == [wa_antrean.GURU_BARU]


def test_sakelar_izin_mati_tidak_menghilangkan_momen_guru_baru(siap, admin, monkeypatch):
    _batch(_pertemuan(_oid_anak(siap, admin)), "guru-x")
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: False)
    assert len(_momen_di()) == 1


def test_setelah_ditandai_terkirim_momen_guru_baru_hilang(siap, admin, belajar, url_stub):
    _batch(_pertemuan(_oid_anak(siap, admin)), "guru-x")
    with T.admin_store_buka() as kon, database.buka(belajar) as kb:
        awal = [m for m in wa_antrean.antrean(kb, kon, KINI) if m["momen"] == wa_antrean.GURU_BARU]
        assert len(awal) == 1 and wa_tanda.kunci_sah(awal[0]["kunci"])
        wa_tanda.tandai(kb, awal[0]["kunci"], awal[0]["siswa_id"], T._id(T.AKUN_ADMIN[0]), KINI)
        sesudah = [m for m in wa_antrean.antrean(kb, kon, KINI) if m["momen"] == wa_antrean.GURU_BARU]
    assert sesudah == []


def test_batch_di_luar_jendela_tidak_menghasilkan_momen(siap, admin):
    pids = _pertemuan(_oid_anak(siap, admin))
    _batch(pids, "guru-x", kini=KINI_LAMA)
    assert _momen_di(KINI) == []
    assert len(_momen_di(KINI_LAMA)) == 1  # pembanding: di jendela kini lama, batch yang sama memang punya momen


def test_cara_pengganti_izin_tetap_momen_ganti_bukan_guru_baru(siap, admin):
    pid = _pertemuan(_oid_anak(siap, admin))[0]
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=T._id("guru-x"),
                                 oleh=T._id(T.AKUN_ADMIN[0]), kini=KINI)
    assert _momen_di() == []
    with T.admin_store_buka() as kon:
        assert [m["momen"] for m in wa_antrean._momen_izin(kon, KINI)] == [wa_antrean.GANTI]


def test_teks_memuat_nama_guru_baru_bukan_guru_lama(siap, admin, belajar, url_stub):
    _batch(_pertemuan(_oid_anak(siap, admin)), "guru-x")
    with T.admin_store_buka() as kon, database.buka(belajar) as kb:
        item = wa_antrean._lengkapi(kb, _momen_di()[0], wa_antrean.TEMPLAT)
    assert "guru-x" in item["teks"]
    assert "guru-b" not in item["teks"]
    assert URL in item["teks"] and NAMA_ANAK in item["teks"]


def test_dua_batch_beda_waktu_menghasilkan_dua_momen(siap, admin):
    pids = _pertemuan(_oid_anak(siap, admin))
    _batch(pids, "guru-x", kini="2026-11-18T09:00:00")
    _batch(pids, "guru-y", kini="2026-11-19T09:00:00")
    momen = _momen_di()
    assert len(momen) == 2
    assert len({m["kunci"] for m in momen}) == 2


def test_mutasi_jendela_harus_merah_lalu_hijau_setelah_dipulihkan(tmp_path):
    ganti = [("guru_izin.ganti_guru_sejak(_batas(kini))", 'guru_izin.ganti_guru_sejak("0000")')]
    uji_mutasi(tmp_path, "wa_antrean.py", ganti, Path(__file__).name, TES_JENDELA, _berkas_salin())


def test_mutasi_dedupe_batch_harus_merah_lalu_hijau_setelah_dipulihkan(tmp_path):
    ganti = [("if order is None or (order[0], dibuat) in sudah:", "if order is None:")]
    uji_mutasi(tmp_path, "wa_antrean.py", ganti, Path(__file__).name, TES_SATU_PER_BATCH, _berkas_salin())

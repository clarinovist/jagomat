"""Asal tugas guru (RA-3a): tabel aditif `tugas_sumber`, default bank, DB lama tanpa tabel, dan pemilihan Peta/bank."""
from __future__ import annotations

import sqlite3

import pytest

import guru_panel_sesi
import guru_pertemuan_tugas as tugas
import guru_tugas_buat as gtb
import guru_tugas_dasar as dasar
import pengaturan_les

GURU = "akun_" + "a" * 32
TOPIK = "pola-bilangan"
DIBUAT = "2026-12-01T09:00:00"


@pytest.fixture(autouse=True)
def berkas_sintetis(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))


def _catat(sesi_id=1, siswa_id=1, sumber=dasar.SUMBER_BANK, path=None):
    return dasar.catat(sesi_id=sesi_id, siswa_id=siswa_id, guru_akun=GURU, topik=TOPIK,
                       tenggat=None, dibuat=DIBUAT, sumber=sumber, path=path)


def test_sumber_peta_dan_bank_tertulis_dan_terbaca():
    _catat(1, 1, sumber=dasar.SUMBER_PETA)
    _catat(2, 2, sumber=dasar.SUMBER_BANK)
    assert [r["sumber"] for r in dasar.daftar_siswa(1)] == ["peta"]
    assert [r["sumber"] for r in dasar.daftar_siswa(2)] == ["bank"]
    assert [r["sumber"] for r in dasar.daftar_guru(GURU)] == ["bank", "peta"]


def test_sumber_dikunci_sesi_id_bukan_id_baris():
    """Regresi: sesi_id (bersama semua sesi) berbeda dari id baris tugas_guru; sumber harus ikut sesinya."""
    baris_pertama = _catat(501, 1, sumber=dasar.SUMBER_BANK)
    _catat(1, 2, sumber=dasar.SUMBER_BANK)
    _catat(7, 3, sumber=dasar.SUMBER_PETA)
    assert baris_pertama == 1
    assert dasar.daftar_siswa(1)[0]["sumber"] == "bank"
    assert dasar.daftar_siswa(2)[0]["sumber"] == "bank"
    assert dasar.daftar_siswa(3)[0]["sumber"] == "peta"


def test_default_bank_dan_sumber_tak_sah_ditolak_tanpa_berkas(tmp_path):
    path = tmp_path / "baru.db"
    _catat(1, 1, path=path)
    assert dasar.daftar_siswa(1, path=path)[0]["sumber"] == "bank"

    path2 = tmp_path / "tidak-ada.db"
    with pytest.raises(ValueError):
        _catat(1, 1, sumber="tebakan", path=path2)
    assert not path2.exists()


def test_db_lama_tanpa_tabel_sumber_terbaca_bank(tmp_path):
    path = tmp_path / "lama.db"
    kon = sqlite3.connect(path)
    kon.execute("CREATE TABLE tugas_guru (id INTEGER PRIMARY KEY AUTOINCREMENT, sesi_id INTEGER, siswa_id INTEGER, "
                "guru_akun TEXT, topik TEXT, tenggat TEXT, dibuat TEXT)")
    kon.execute("INSERT INTO tugas_guru (sesi_id,siswa_id,guru_akun,topik,tenggat,dibuat) VALUES (1,1,?,?,?,?)",
                (GURU, TOPIK, None, DIBUAT))
    kon.execute("PRAGMA user_version=1")
    kon.commit()
    kon.close()

    assert dasar.daftar_siswa(1, path=path)[0]["sumber"] == "bank"


def test_sumber_append_only_dan_unik():
    _catat(1, 1, sumber=dasar.SUMBER_PETA)
    with sqlite3.connect(dasar._path_db(None)) as kon:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("INSERT INTO tugas_sumber (sesi_id,sumber,dibuat) VALUES (1,'peta',?)", (DIBUAT,))
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("UPDATE tugas_sumber SET sumber='bank' WHERE sesi_id=1")
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("DELETE FROM tugas_sumber WHERE sesi_id=1")


class _Principal:
    id_akun = GURU


def _sumber(monkeypatch, topik, panel=True, saran=("pola-bilangan",)):
    monkeypatch.setattr(pengaturan_les, "nilai", lambda kunci: True if panel and kunci == "panel_guru_aktif" else False)
    monkeypatch.setattr(guru_panel_sesi, "disarankan", lambda *a: list(saran))
    return tugas._sumber(_Principal(), {}, topik, [(TOPIK, "Pola bilangan")])


def test_asal_peta_hanya_bila_panel_hidup_dan_topik_disarankan(monkeypatch):
    assert _sumber(monkeypatch, TOPIK) == dasar.SUMBER_PETA
    assert _sumber(monkeypatch, "kombinatorik") == dasar.SUMBER_BANK
    assert _sumber(monkeypatch, TOPIK, panel=False) == dasar.SUMBER_BANK


def test_asal_bank_bila_saran_gagal(monkeypatch):
    monkeypatch.setattr(pengaturan_les, "nilai", lambda kunci: True)

    def gagal(*a):
        raise ValueError("peta rusak")
    monkeypatch.setattr(guru_panel_sesi, "disarankan", gagal)
    assert tugas._sumber(_Principal(), {}, TOPIK, [(TOPIK, "Pola bilangan")]) == dasar.SUMBER_BANK


def test_buat_meneruskan_sumber_dari_rencana(monkeypatch):
    diterima = []
    monkeypatch.setattr(gtb, "cek_batas", lambda *a, **k: None)
    monkeypatch.setattr(gtb, "buat_untuk_pertemuan", lambda *a, **k: diterima.append(k.get("sumber")))
    dasar_rencana = {"topik": TOPIK, "siswa_ids": (1,),
                     "pertemuan": {"pertemuan_ref": "klp_" + "e" * 32, "mulai": "2026-12-08T09:00:00",
                                   "pertemuan_ke": 3, "tenggat": None}}
    tugas.buat(_Principal(), {**dasar_rencana, "sumber": dasar.SUMBER_PETA}, DIBUAT)
    tugas.buat(_Principal(), dasar_rencana, DIBUAT)
    assert diterima == [dasar.SUMBER_PETA, dasar.SUMBER_BANK]


def test_buat_untuk_pertemuan_meneruskan_sumber(monkeypatch):
    monkeypatch.setattr(gtb, "tautan_pertemuan", lambda *a: None)
    monkeypatch.setattr(gtb, "cek_batas", lambda *a, **k: None)
    tangkap = {}

    def catat(*a, **k):
        tangkap.update(k)
        return 7
    monkeypatch.setattr(gtb, "buat_sesi_dan_catat", catat)
    pertemuan = {"pertemuan_ref": "klp_" + "e" * 32, "mulai": "2026-12-08T09:00:00",
                 "pertemuan_ke": 3, "tenggat": None}
    assert gtb.buat_untuk_pertemuan(GURU, 1, TOPIK, pertemuan, "2026-12-01T09:00:00",
                                    sumber=dasar.SUMBER_PETA) == 7
    assert tangkap["sumber"] == dasar.SUMBER_PETA

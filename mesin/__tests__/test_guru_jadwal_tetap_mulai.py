"""Tanggal mulai berlaku jadwal tetap guru (F3, K1 Pemilik 30 Nov 2026): aturan murni, tabel aditif, linimasa.

Data sintetis di tmp_path. Tanpa jaringan, tanpa data anak.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import date

import pytest

import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as D
import guru_jadwal_tetap_peringatan as pr
import kapasitas
import kapasitas_baca as kb

ID_GURU = "akun_" + "a" * 32
ID_ADMIN = "akun_" + "c" * 32
KINI = "2026-11-30T03:00:00"  # Senin 30 Nov 2026 10.00 WIB
HARI_INI = date(2026, 11, 30)
BLOK_SENIN = "1@900-1020"  # Senin 15.00-17.00
BLOK_SELASA = "2@900-1020"  # Selasa 15.00-17.00
SENIN_LAMA = date(2026, 12, 28)
SENIN_BARU = date(2027, 1, 4)


@pytest.fixture()
def berkas(tmp_path):
    return tmp_path / "guru-jadwal-tetap.db"


def _tabel(berkas):
    with closing(sqlite3.connect(berkas.resolve().as_uri() + "?mode=ro", uri=True)) as kon:
        return {b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _versi_db(berkas):
    with closing(sqlite3.connect(berkas.resolve().as_uri() + "?mode=ro", uri=True)) as kon:
        return kon.execute("PRAGMA user_version").fetchone()[0]


def _setujui(berkas, usulan_id):
    D.putus(usulan_id=usulan_id, putusan="setuju", admin_akun=ID_ADMIN, dibuat=KINI, path=berkas)


# --- aturan murni ---------------------------------------------------------------------------

def test_senin_berlaku_mulai_senin_pertama_setelah_h_plus_7():
    pilihan = aturan.senin_berlaku(HARI_INI)
    assert pilihan[0] == date(2026, 12, 7)
    assert all(t.weekday() == 0 for t in pilihan)
    assert len(pilihan) == aturan.MINGGU_MULAI_MAKS
    # Selasa: H+7 = Selasa berikutnya, jadi Senin sesudahnya
    assert aturan.senin_berlaku(date(2026, 12, 1))[0] == date(2026, 12, 14)


@pytest.mark.parametrize("teks", [
    "2026-12-08",  # Selasa
    "2026-11-30",  # hari ini
    "2026-12-01",
    "2027-12-27",  # terlalu jauh
    "2026-12-7",
    "2026-02-30",
    "",
    None,
    7,
])
def test_periksa_mulai_menolak_bukan_senin_terlalu_cepat_jauh_atau_cacat(teks):
    with pytest.raises(ValueError):
        aturan.periksa_mulai(teks, HARI_INI)


def test_periksa_mulai_menerima_senin_h_plus_7():
    assert aturan.periksa_mulai("2026-12-07", HARI_INI) == date(2026, 12, 7)


def test_berlaku_pada_putusan_terakhir_sejak_tanggal_mulainya():
    lama = aturan.urai_blok(BLOK_SENIN)
    baru = aturan.urai_blok(BLOK_SELASA)
    lini = ((None, lama), (SENIN_BARU, baru))
    assert aturan.berlaku_pada(lini, SENIN_LAMA) == lama
    assert aturan.berlaku_pada(lini, SENIN_BARU) == baru
    assert aturan.berlaku_pada(((SENIN_BARU, baru),), SENIN_LAMA) is None
    assert aturan.blok_terjadwal(lini, SENIN_LAMA) == (SENIN_BARU, baru)
    assert aturan.blok_terjadwal(lini, SENIN_BARU) is None


def test_ketetapan_admin_yang_lebih_baru_menggantikan_perubahan_terjadwal():
    lama, baru, admin = (aturan.urai_blok(t) for t in (BLOK_SENIN, BLOK_SELASA, "3@900-1020"))
    lini = ((None, lama), (SENIN_BARU, baru), (None, admin))
    assert aturan.berlaku_pada(lini, SENIN_LAMA) == admin
    assert aturan.berlaku_pada(lini, SENIN_BARU) == admin
    assert aturan.blok_terjadwal(lini, SENIN_LAMA) is None


# --- dasar: tabel aditif ---------------------------------------------------------------------

def test_usul_dengan_mulai_menulis_tabel_aditif_tanpa_menaikkan_versi(berkas):
    D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai=SENIN_BARU.isoformat(), path=berkas)

    assert _versi_db(berkas) == D.VERSI_SKEMA == 1
    assert "tetap_mulai" in _tabel(berkas)
    assert D.menunggu(ID_GURU, path=berkas)["mulai"] == "2027-01-04"
    _setujui(berkas, 1)
    assert D.versi(ID_GURU, path=berkas) == [{"usulan_id": 1, "blok": BLOK_SELASA, "mulai": "2027-01-04"}]
    assert D.riwayat(ID_GURU, path=berkas)[0]["mulai"] == "2027-01-04"


def test_berkas_lama_tanpa_tabel_mulai_tetap_terbaca_lalu_tabel_dipasang_saat_tulis(berkas):
    with closing(sqlite3.connect(str(berkas))) as kon, kon:
        for ddl in D.DDL_SKEMA:
            kon.execute(ddl)
        kon.execute("PRAGMA user_version = 1")
        kon.execute("INSERT INTO tetap_usulan (guru_akun, blok, asal, oleh, dibuat) VALUES (?,?,?,?,?)",
                    (ID_GURU, BLOK_SENIN, "admin", ID_ADMIN, KINI))
        kon.execute("INSERT INTO tetap_putusan (usulan_id, putusan, oleh, dibuat) VALUES (1,'setuju',?,?)",
                    (ID_ADMIN, KINI))
    assert "tetap_mulai" not in _tabel(berkas)

    assert D.versi(ID_GURU, path=berkas) == [{"usulan_id": 1, "blok": BLOK_SENIN, "mulai": None}]
    assert "tetap_mulai" not in _tabel(berkas)  # baca tidak mengubah berkas

    D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai="2027-01-04", path=berkas)
    assert "tetap_mulai" in _tabel(berkas)
    assert _versi_db(berkas) == 1


@pytest.mark.parametrize("sql", ["UPDATE tetap_mulai SET mulai='2027-01-11'", "DELETE FROM tetap_mulai"])
def test_tetap_mulai_append_only(berkas, sql):
    D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai="2027-01-04", path=berkas)
    with closing(sqlite3.connect(str(berkas))) as kon:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(sql)


@pytest.mark.parametrize("mulai", ["2027-1-04", "2027-02-30", "besok", 20270104])
def test_usul_mulai_cacat_ditolak_tanpa_tulis(berkas, mulai):
    with pytest.raises(ValueError):
        D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai=mulai, path=berkas)
    assert not berkas.exists()


def test_usul_ulang_identik_no_op_tapi_mulai_beda_menjadi_usulan_baru(berkas):
    assert D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai="2027-01-04", path=berkas)
    assert not D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai="2027-01-04", path=berkas)
    assert D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai="2027-01-11", path=berkas)
    assert D.menunggu(ID_GURU, path=berkas)["mulai"] == "2027-01-11"


# --- pembaca: kapasitas dan peringatan per tanggal -------------------------------------------

def _peta_batas(sesi=()):
    lini = ((None, aturan.urai_blok(BLOK_SENIN)), (SENIN_BARU, aturan.urai_blok(BLOK_SELASA)))
    return kapasitas.bangun({ID_GURU: lini[0][1]}, sesi, (), {ID_GURU: lini})


def test_kapasitas_memakai_blok_yang_berlaku_pada_tanggal_sesi():
    peta = _peta_batas()
    senin_lama = kapasitas.ke_baku_wib(SENIN_LAMA, 900)
    senin_baru = kapasitas.ke_baku_wib(SENIN_BARU, 900)
    selasa_lama = kapasitas.ke_baku_wib(date(2026, 12, 29), 900)
    selasa_baru = kapasitas.ke_baku_wib(date(2027, 1, 5), 900)
    assert kapasitas.kosong(peta, ID_GURU, senin_lama, 60)
    assert not kapasitas.kosong(peta, ID_GURU, senin_baru, 60)
    assert not kapasitas.kosong(peta, ID_GURU, selasa_lama, 60)
    assert kapasitas.kosong(peta, ID_GURU, selasa_baru, 60)


def test_pilih_guru_tidak_memilih_guru_bila_batas_versi_jatuh_di_tengah_rencana():
    peta = _peta_batas()
    rencana = [kapasitas.ke_baku_wib(date(2026, 12, 21), 900), kapasitas.ke_baku_wib(SENIN_LAMA, 900),
               kapasitas.ke_baku_wib(SENIN_BARU, 900)]
    assert kapasitas.pilih_guru(peta, rencana[:2], 60) == ID_GURU
    assert kapasitas.pilih_guru(peta, rencana, 60) is None


def test_ruas_menit_dan_peta_pekan_per_minggu():
    peta = _peta_batas()
    assert kapasitas.ruas_hari(peta, ID_GURU, SENIN_LAMA) == [(900, 1020, "kosong")]
    assert kapasitas.ruas_hari(peta, ID_GURU, SENIN_BARU) == []
    assert kapasitas.ruas_hari(peta, ID_GURU, date(2027, 1, 5)) == [(900, 1020, "kosong")]
    assert kapasitas.menit_pekan(peta, ID_GURU, SENIN_LAMA) == (120, 0)
    assert set(kapasitas.peta_pekan(peta, SENIN_BARU)) == {(2, 900), (2, 930), (2, 960)}


def test_peringatan_membandingkan_sesi_dengan_jadwal_pada_tanggalnya():
    lini = pr.Linimasa(((None, aturan.urai_blok(BLOK_SENIN)), (SENIN_BARU, aturan.urai_blok(BLOK_SELASA))))
    sesi = [{"mulai": kapasitas.ke_baku_wib(SENIN_LAMA, 900), "menit": 60},
            {"mulai": kapasitas.ke_baku_wib(SENIN_BARU, 900), "menit": 60}]
    hasil = pr.tandai_dengan_blok(sesi, lini)
    assert [s[pr.KUNCI_LUAR_JAM] for s in hasil] == [False, True]


def test_kapasitas_baca_linimasa_dan_blok_per_tanggal(berkas, monkeypatch):
    monkeypatch.setenv(D.ENV_DB, str(berkas))
    D.tetapkan_admin(guru_akun=ID_GURU, blok=BLOK_SENIN, admin_akun=ID_ADMIN, dibuat=KINI)
    D.usul(guru_akun=ID_GURU, blok=BLOK_SELASA, dibuat=KINI, mulai=SENIN_BARU.isoformat())
    _setujui(None, 2)

    lini = kb.linimasa_guru([ID_GURU])[ID_GURU]
    assert lini == ((None, aturan.urai_blok(BLOK_SENIN)), (SENIN_BARU, aturan.urai_blok(BLOK_SELASA)))
    assert kb.blok_guru([ID_GURU], SENIN_LAMA) == {ID_GURU: aturan.urai_blok(BLOK_SENIN)}
    assert kb.blok_guru([ID_GURU], SENIN_BARU) == {ID_GURU: aturan.urai_blok(BLOK_SELASA)}

"""Penyimpanan tautan orang tua: DB terpisah, satu tautan aktif per anak, putar, dan trigger anti-hapus (data sintetis)."""

import os
import sqlite3
import stat
import threading

import pytest

import tautan_ortu_dasar as dasar
import tautan_ortu_token as tok

KUNCI_HEX = "ab" * 32
KUNCI_LAIN_HEX = "cd" * 32
SISWA = 7
SISWA_LAIN = 8
OLEH = "akun_" + "0" * 32
KINI = "2026-11-28T10:00:00"
KINI_BERIKUT = "2026-11-28T11:00:00"


@pytest.fixture
def berkas(tmp_path, monkeypatch):
    path = tmp_path / "tautan-ortu.db"
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    monkeypatch.setenv(dasar.ENV_DB, str(path))
    return path


def _sql_mentah(path, sql, parameter=()):
    kon = sqlite3.connect(str(path))
    try:
        hasil = kon.execute(sql, parameter).fetchall()
        kon.commit()
        return hasil
    finally:
        kon.close()


def test_baca_tidak_membuat_berkas_db(berkas):
    # Arrange: berkas belum ada
    token = "a" * 32 + "." + "b" * 32

    # Act
    hasil = dasar.siswa_dari_token(token)
    aktif = dasar.tautan_aktif(SISWA)

    # Assert
    assert hasil is None and aktif is None
    assert not berkas.exists()


def test_pastikan_membuat_tautan_pertama_dan_idempoten(berkas):
    # Arrange / Act
    pertama = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    kedua = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI_BERIKUT)

    # Assert
    assert pertama == kedua
    assert dasar.siswa_dari_token(pertama) == SISWA
    assert len(_sql_mentah(berkas, "SELECT id FROM tautan_ortu WHERE dicabut IS NULL")) == 1


def test_berkas_baru_dibuat_dengan_izin_privat(berkas):
    # Act
    dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)

    # Assert
    assert stat.S_IMODE(os.stat(berkas).st_mode) == 0o600


def test_tautan_aktif_membentuk_ulang_token_yang_sama_tanpa_menyimpannya(berkas):
    # Arrange
    token = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)

    # Act
    dibentuk_ulang = dasar.tautan_aktif(SISWA)

    # Assert
    assert dibentuk_ulang == token


def test_tautan_aktif_none_bila_belum_pernah_dibuat(berkas):
    # Arrange
    dasar.pastikan_tautan(SISWA_LAIN, OLEH, kini=KINI)

    # Act / Assert
    assert dasar.tautan_aktif(SISWA) is None


def test_token_mentah_tidak_tersimpan_di_basis_data(berkas):
    # Arrange
    token = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    handle, mac = tok.pecah_token(token)

    # Act
    isi_mentah = berkas.read_bytes()

    # Assert
    assert token.encode() not in isi_mentah
    assert mac.encode() not in isi_mentah
    assert handle.encode() in isi_mentah


def test_putar_mematikan_tautan_lama_dan_tautan_baru_bekerja(berkas):
    # Arrange
    lama = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)

    # Act
    baru = dasar.putar_tautan(SISWA, OLEH, kini=KINI_BERIKUT)

    # Assert
    assert baru != lama
    assert dasar.siswa_dari_token(lama) is None
    assert dasar.siswa_dari_token(baru) == SISWA
    assert dasar.tautan_aktif(SISWA) == baru


def test_putar_menaikkan_versi_dan_menyimpan_jejak_pencabutan(berkas):
    # Arrange
    dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)

    # Act
    dasar.putar_tautan(SISWA, OLEH, kini=KINI_BERIKUT)

    # Assert
    rows = _sql_mentah(berkas, "SELECT versi, dicabut, dicabut_oleh FROM tautan_ortu WHERE siswa_id=? ORDER BY versi",
                       (SISWA,))
    assert [r[0] for r in rows] == [1, 2]
    assert rows[0][1] == KINI_BERIKUT and rows[0][2] == OLEH
    assert rows[1][1] is None


def test_putar_tanpa_tautan_sebelumnya_membuat_yang_pertama(berkas):
    # Act
    token = dasar.putar_tautan(SISWA, OLEH, kini=KINI)

    # Assert
    assert dasar.siswa_dari_token(token) == SISWA


def test_token_dengan_mac_rusak_atau_handle_tak_dikenal_ditolak(berkas):
    # Arrange
    token = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    handle, mac = tok.pecah_token(token)
    mac_rusak = mac[:-1] + ("0" if mac[-1] != "0" else "1")

    # Act / Assert
    assert dasar.siswa_dari_token(handle + "." + mac_rusak) is None
    assert dasar.siswa_dari_token("0" * 32 + "." + mac) is None


def test_token_dibuat_dengan_kunci_lain_ditolak(berkas, monkeypatch):
    # Arrange
    token = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_LAIN_HEX)

    # Act / Assert
    assert dasar.siswa_dari_token(token) is None


def test_kunci_hilang_gagal_tertutup_tanpa_membuat_berkas(berkas, monkeypatch):
    # Arrange
    monkeypatch.delenv(tok.ENV_KUNCI, raising=False)

    # Act / Assert
    with pytest.raises(tok.KunciTidakAda):
        dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    with pytest.raises(tok.KunciTidakAda):
        dasar.putar_tautan(SISWA, OLEH, kini=KINI)
    with pytest.raises(tok.KunciTidakAda):
        dasar.tautan_aktif(SISWA)
    assert not berkas.exists()


@pytest.mark.parametrize("siswa_id", [0, -1, "7", None, True])
def test_siswa_id_tak_sah_ditolak(berkas, siswa_id):
    # Act / Assert
    with pytest.raises(ValueError):
        dasar.pastikan_tautan(siswa_id, OLEH, kini=KINI)


@pytest.mark.parametrize("oleh", ["", "x" * 65, None, 5])
def test_pencatat_tak_sah_ditolak(berkas, oleh):
    # Act / Assert
    with pytest.raises(ValueError):
        dasar.putar_tautan(SISWA, oleh, kini=KINI)


def test_hapus_baris_ditolak_trigger(berkas):
    # Arrange
    dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)

    # Act / Assert
    with pytest.raises(sqlite3.IntegrityError):
        _sql_mentah(berkas, "DELETE FROM tautan_ortu")


def test_ubah_handle_atau_versi_ditolak_trigger(berkas):
    # Arrange
    dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)

    # Act / Assert
    with pytest.raises(sqlite3.IntegrityError):
        _sql_mentah(berkas, "UPDATE tautan_ortu SET handle = ?", ("f" * 32,))
    with pytest.raises(sqlite3.IntegrityError):
        _sql_mentah(berkas, "UPDATE tautan_ortu SET versi = 9")


def test_pencabutan_hanya_sekali_dan_tidak_bisa_dibalik(berkas):
    # Arrange
    dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    _sql_mentah(berkas, "UPDATE tautan_ortu SET dicabut=?, dicabut_oleh=?", (KINI, OLEH))

    # Act / Assert
    with pytest.raises(sqlite3.IntegrityError):
        _sql_mentah(berkas, "UPDATE tautan_ortu SET dicabut=?", (KINI_BERIKUT,))
    with pytest.raises(sqlite3.IntegrityError):
        _sql_mentah(berkas, "UPDATE tautan_ortu SET dicabut=NULL, dicabut_oleh=NULL")


def test_indeks_unik_menolak_dua_tautan_aktif_untuk_satu_anak(berkas):
    # Arrange
    dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)

    # Act / Assert
    with pytest.raises(sqlite3.IntegrityError):
        _sql_mentah(berkas,
                    "INSERT INTO tautan_ortu (siswa_id, versi, handle, dibuat, dibuat_oleh) "
                    "VALUES (?, 9, ?, ?, ?)", (SISWA, "e" * 32, KINI, OLEH))


def test_dua_putar_bersamaan_menyisakan_tepat_satu_baris_aktif(berkas):
    # Arrange
    dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    galat = []

    def putar():
        try:
            dasar.putar_tautan(SISWA, OLEH, kini=KINI_BERIKUT)
        except Exception as kesalahan:  # dikumpulkan lalu diperiksa di bawah
            galat.append(kesalahan)

    utas = [threading.Thread(target=putar) for _ in range(4)]

    # Act
    for t in utas:
        t.start()
    for t in utas:
        t.join(60)

    # Assert
    assert galat == []
    assert _sql_mentah(berkas, "SELECT COUNT(*) FROM tautan_ortu WHERE siswa_id = ? AND dicabut IS NULL",
                       (SISWA,)) == [(1,)]
    assert _sql_mentah(berkas, "SELECT COUNT(*) FROM tautan_ortu WHERE siswa_id = ?", (SISWA,)) == [(5,)]


def test_mac_token_sah_tanpa_menyentuh_basis_data(berkas, monkeypatch):
    # Arrange
    token = dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)
    dipanggil = []
    monkeypatch.setattr(dasar, "_buka_baca", lambda path=None: dipanggil.append(path))
    handle, mac = tok.pecah_token(token)

    # Act / Assert
    assert dasar.mac_token_sah(token) is True
    assert dasar.mac_token_sah(handle + "." + ("0" * 32 if mac != "0" * 32 else "1" * 32)) is False
    assert dipanggil == []

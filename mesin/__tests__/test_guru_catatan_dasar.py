"""DB catatan sesi guru (D1): append-only, versi terbaru, draf tidak terkirim, batas, dan berkas. Data sintetis."""
from __future__ import annotations

import os
import sqlite3
import stat
from pathlib import Path

import pytest

import guru_catatan_dasar as dasar
from guru_catatan_bentuk import VERSI_SKEMA

KUNCI = "klp_" + "a" * 32 + ":4"
MULAI = "2026-12-10T09:00:00"
DIBUAT = "2026-12-10T10:00:00"
GURU = "akun_" + "b" * 32
PESAN_TOLAK_UBAH = "hanya boleh ditambah"


@pytest.fixture()
def berkas(tmp_path, monkeypatch):
    """Berkas catatan sesi sementara; belum ada sampai tulis pertama."""
    tujuan = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(dasar.ENV_DB, str(tujuan))
    return tujuan


def _baris(siswa_id=1, status="terkirim", catatan="Sudah bisa membandingkan.", materi=("Pembulatan",),
           kelompok=None, mulai=MULAI, ke=4, dibuat=DIBUAT, kunci=KUNCI):
    return dasar.bentuk_baris(pertemuan_ref=kunci, mulai=mulai, pertemuan_ke=ke, guru_akun=GURU,
                              materi=list(materi), catatan_anak_ortu={siswa_id: catatan},
                              catatan_kelompok=kelompok, status=status, dibuat=dibuat)


def _kon(path):
    return sqlite3.connect(str(path))


def _hitung(path, tabel="catatan_sesi"):
    kon = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return kon.execute(f"SELECT COUNT(*) FROM {tabel}").fetchone()[0]
    finally:
        kon.close()


# --- validasi sebelum berkas dibuat -----------------------------------------------------------

def test_bentuk_baris_menolak_terkirim_tanpa_isi_dan_tidak_membuat_berkas(berkas):
    with pytest.raises(ValueError):
        _baris(status="terkirim", catatan="")
    assert not berkas.exists()


def test_bentuk_baris_menolak_catatan_terlalu_panjang():
    with pytest.raises(ValueError):
        _baris(catatan="x" * 1001)


def test_bentuk_baris_menolak_karakter_nol_dalam_catatan():
    with pytest.raises(ValueError):
        _baris(catatan="ada\x00nol")


def test_bentuk_baris_menolak_pertemuan_ke_di_luar_satu_sampai_delapan():
    with pytest.raises(ValueError):
        _baris(ke=9)


def test_bentuk_baris_menolak_kunci_dan_akun_tidak_sah():
    with pytest.raises(ValueError):
        _baris(kunci="kunci-salah")
    with pytest.raises(ValueError):
        dasar.bentuk_baris(pertemuan_ref=KUNCI, mulai=MULAI, pertemuan_ke=4, guru_akun="bukan-akun",
                           materi=["Pembulatan"], catatan_anak_ortu={1: "catatan"}, catatan_kelompok=None,
                           status="draf", dibuat=DIBUAT)


def test_bentuk_baris_menolak_status_asing():
    with pytest.raises(ValueError):
        _baris(status="hapus")


# --- tulis dan berkas -------------------------------------------------------------------------

def test_catat_membuat_berkas_privat_dan_skema_pada_tulis_pertama(berkas):
    dasar.catat(_baris())

    assert berkas.exists()
    assert stat.S_IMODE(os.stat(berkas).st_mode) == 0o600
    kon = _kon(berkas)
    try:
        assert kon.execute("PRAGMA user_version").fetchone()[0] == VERSI_SKEMA
    finally:
        kon.close()


def test_catat_mengembalikan_siswa_yang_menjadi_terkirim_dan_kirim_ulang_identik_nol(berkas):
    # Arrange
    dua_anak = dasar.bentuk_baris(pertemuan_ref=KUNCI, mulai=MULAI, pertemuan_ke=4, guru_akun=GURU,
                                  materi=["Pembulatan"], catatan_anak_ortu={1: "Catatan A", 2: "Catatan B"},
                                  catatan_kelompok="Materi kelompok", status="terkirim", dibuat=DIBUAT)

    # Act
    pertama = dasar.catat(dua_anak)
    kedua = dasar.catat(dua_anak)

    # Assert
    assert sorted(pertama) == [1, 2]
    assert kedua == []
    assert _hitung(berkas) == 2


def test_draf_tidak_dihitung_sebagai_terkirim(berkas):
    assert dasar.catat(_baris(status="draf", catatan="")) == []
    assert _hitung(berkas) == 1


def test_update_dan_delete_ditolak_pada_catatan_sesi(berkas):
    dasar.catat(_baris())
    kon = _kon(berkas)
    try:
        with pytest.raises(sqlite3.IntegrityError, match=PESAN_TOLAK_UBAH):
            kon.execute("UPDATE catatan_sesi SET catatan_anak_ortu = 'diubah'")
        with pytest.raises(sqlite3.IntegrityError, match=PESAN_TOLAK_UBAH):
            kon.execute("DELETE FROM catatan_sesi")
    finally:
        kon.close()


def test_galat_tulis_dibungkus_dan_tidak_meninggalkan_berkas_kosong(tmp_path, monkeypatch):
    tujuan = tmp_path / "tidak-ada" / "guru-catatan.db"
    monkeypatch.setenv(dasar.ENV_DB, str(tujuan))

    with pytest.raises(dasar.GalatCatatanSesi):
        dasar.catat(_baris())

    assert not tujuan.exists()


def test_materi_disimpan_sebagai_daftar_dan_terbaca_utuh(berkas):
    dasar.catat(_baris(materi=("Membandingkan bilangan", "Pembulatan")))

    keadaan = dasar.terkini_per_siswa(KUNCI, MULAI, [1])

    assert keadaan[1]["materi"] == ["Membandingkan bilangan", "Pembulatan"]


def test_mini_satu_baris_per_anak_dengan_catatan_kelompok_sama(berkas):
    dua_anak = dasar.bentuk_baris(pertemuan_ref=KUNCI, mulai=MULAI, pertemuan_ke=4, guru_akun=GURU,
                                  materi=["Nilai tempat"], catatan_anak_ortu={1: "A", 2: "B"},
                                  catatan_kelompok="Kelompok", status="draf", dibuat=DIBUAT)

    dasar.catat(dua_anak)

    kelompok = {keadaan["catatan_kelompok"] for keadaan in dasar.terkini_per_siswa(KUNCI, MULAI, [1, 2]).values()}
    assert kelompok == {"Kelompok"}
    assert _hitung(berkas) == 2


# --- baca: keadaan terkini dan terkirim -------------------------------------------------------

def test_terkini_per_siswa_mengambil_versi_terakhir_termasuk_draf(berkas):
    dasar.catat(_baris(status="terkirim", catatan="versi satu"))
    dasar.catat(_baris(status="draf", catatan="versi dua"))

    keadaan = dasar.terkini_per_siswa(KUNCI, MULAI, [1])

    assert keadaan[1]["status"] == "draf"
    assert keadaan[1]["catatan_anak_ortu"] == "versi dua"


def test_terkini_per_siswa_tanpa_berkas_tidak_membuat_berkas(berkas):
    assert dasar.terkini_per_siswa(KUNCI, MULAI, [1]) == {}
    assert not berkas.exists()


def test_terkirim_terakhir_tanpa_berkas_none_dan_tidak_membuat_berkas(berkas):
    assert dasar.terkirim_terakhir(1) is None
    assert not berkas.exists()


def test_terkirim_terakhir_mengabaikan_draf_dan_mengambil_terkirim_terbaru(berkas):
    dasar.catat(_baris(status="terkirim", catatan="A"))
    dasar.catat(_baris(status="draf", catatan="B"))
    assert dasar.terkirim_terakhir(1)["catatan_anak_ortu"] == "A"

    dasar.catat(_baris(status="terkirim", catatan="C"))
    assert dasar.terkirim_terakhir(1)["catatan_anak_ortu"] == "C"


def test_terkirim_terakhir_urut_mulai_lalu_id_bukan_id_saja(berkas):
    # Pertemuan 4 dikirim lebih dulu; pertemuan 3 dikirim belakangan (id lebih besar) tetap kalah urutan mulai.
    dasar.catat(_baris(ke=4, mulai="2026-12-10T09:00:00", catatan="pertemuan empat"))
    dasar.catat(_baris(ke=3, mulai="2026-12-08T09:00:00", catatan="pertemuan tiga",
                       kunci="klp_" + "a" * 32 + ":3"))

    assert dasar.terkirim_terakhir(1)["pertemuan_ke"] == 4


def test_terkirim_terakhir_hanya_baris_anak_itu_dan_tanpa_id(berkas):
    dua_anak = dasar.bentuk_baris(pertemuan_ref=KUNCI, mulai=MULAI, pertemuan_ke=4, guru_akun=GURU,
                                  materi=["Pembulatan"], catatan_anak_ortu={1: "Catatan Alfa", 2: "Catatan Beta"},
                                  catatan_kelompok="Materi", status="terkirim", dibuat=DIBUAT)
    dasar.catat(dua_anak)

    hasil = dasar.terkirim_terakhir(1)

    assert hasil["catatan_anak_ortu"] == "Catatan Alfa"
    assert "Catatan Beta" not in str(hasil)
    assert not {"id", "siswa_id", "guru_akun", "pertemuan_ref"} & set(hasil)


def test_versi_skema_asing_ditolak_saat_baca(berkas):
    dasar.catat(_baris())
    kon = _kon(berkas)
    try:
        kon.execute("PRAGMA user_version = 99")
        kon.commit()
    finally:
        kon.close()

    with pytest.raises(dasar.GalatCatatanSesi):
        dasar.terkini_per_siswa(KUNCI, MULAI, [1])


def test_terkini_per_siswa_menyertakan_id_dan_penulis_versi_terkini(berkas):
    dasar.catat(_baris(status="terkirim", catatan="versi satu"))
    dasar.catat(_baris(status="draf", catatan="versi dua"))

    keadaan = dasar.terkini_per_siswa(KUNCI, MULAI, [1])

    assert keadaan[1]["id"] == 2
    assert keadaan[1]["guru_akun"] == GURU

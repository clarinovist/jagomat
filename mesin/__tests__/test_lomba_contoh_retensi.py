"""Retensi berkas contoh soal Lomba (P7g-3c): jatuh tempo 180 hari, menunggu keputusan, ambang, dan jalur CLI.

DB dan folder contoh berada di tmp_path lewat env `LOMBA_CONTOH_DB` dan `OSN_DIREKTORI_CONTOH_LOMBA`. Data sintetis.
"""
import hashlib
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import lomba_contoh_bentuk as B
import lomba_contoh_berkas as berkas
import lomba_contoh_dasar as dasar
import lomba_contoh_peta as peta
import lomba_contoh_retensi as retensi
import pesanan_retensi as pr
import pesanan_transfer as tf
import transfer_kit as tk
from bukti_kit import JPEG

UNGGAH = datetime(2026, 6, 1, tzinfo=timezone.utc)
UNGGAH_TEKS = UNGGAH.isoformat(timespec="seconds")
FORMAT = "%Y-%m-%dT%H:%M:%S"
SEKARANG_CLI = "2026-12-18T12:00:00"


def _hari(n):
    """Waktu naif UTC `n` hari sesudah unggah, format yang dipakai `pesanan_retensi.main`."""
    return (UNGGAH + timedelta(days=n)).strftime(FORMAT)


def _detik(n):
    """Waktu ledger (epoch) `n` hari sesudah unggah, untuk pemetaan, kiriman, dan putusan."""
    return int((UNGGAH + timedelta(days=n)).timestamp())


def _id(n):
    return f"{n:032x}"


@pytest.fixture()
def contoh(tmp_path, monkeypatch):
    lokasi = tmp_path / "contoh-lomba"
    lokasi.mkdir()
    db = tmp_path / "lomba-contoh.db"
    monkeypatch.setenv(B.ENV_DB, str(db))
    monkeypatch.setenv(B.ENV_FOLDER, str(lokasi))
    return SimpleNamespace(db=db, folder=lokasi, tmp=tmp_path)


def _siapkan(contoh, n, diunggah=UNGGAH_TEKS, *, tulis=True):
    """Satu berkas aktif sintetis: baris DB dan, kecuali `tulis=False`, berkas di folder."""
    berkas_id = _id(n)
    dasar.simpan_banyak([{
        "id": berkas_id, "nama_tampil": "OMK 2025.pdf", "mime": "application/pdf", "ukuran": 1234,
        "sha256": hashlib.sha256(berkas_id.encode()).hexdigest(), "sumber": "OSN 2025",
        "kelas_sasaran": "3-4", "bank_tujuan": "lomba_level_1", "format_beda": 0, "format_lomba": None,
        "diunggah": diunggah, "oleh": "admin",
    }])
    if tulis:
        (contoh.folder / berkas_id).write_bytes(b"sintetis")
    return berkas_id


def _usul(nomor, status_baris="baru", jenis=None, ringkas="Soal cerita pecahan"):
    return {"nomor": nomor, "ringkas": ringkas, "topik": "bilangan", "status": status_baris, "jenis_id": jenis}


def _jenis():
    return peta.katalog_jenis()[0][0]


def _kueri(contoh, sql, parameter=()):
    kon = sqlite3.connect(contoh.db)
    try:
        return kon.execute(sql, parameter).fetchall()
    finally:
        kon.close()


def _hapus_tercatat(contoh, berkas_id):
    return _kueri(contoh, "SELECT oleh, alasan FROM contoh_hapus WHERE berkas_id = ?", (berkas_id,))


def _kirim_dan_putuskan(berkas_id, nomor=1, *, hari_kirim=1, hari_putus=10):
    peta.simpan_pemetaan(berkas_id, [_usul(nomor)], "admin", _detik(hari_kirim))
    peta.kirim(berkas_id, "admin", _detik(hari_kirim))
    peta.simpan_putusan(berkas_id, {nomor: "buat"}, "admin", _detik(hari_putus))


# --- jatuh tempo tanpa pemetaan dan dengan pemetaan ---------------------------------------

def test_berkas_tanpa_pemetaan_belum_dihapus_pada_hari_ke_179(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)

    # Act
    hasil = retensi.sapu(_hari(179))

    # Assert
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.gagal) == (0, 0, 0)
    assert (contoh.folder / berkas_id).exists()
    assert _hapus_tercatat(contoh, berkas_id) == []


def test_berkas_tanpa_pemetaan_dihapus_dan_ditandai_retensi_pada_hari_ke_180(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.gagal) == (1, 1, 0)
    assert not (contoh.folder / berkas_id).exists()
    assert _hapus_tercatat(contoh, berkas_id) == [("retensi", "retensi")]


def test_pemetaan_hanya_ada_dan_luar_dihitung_dari_unggah(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    peta.simpan_pemetaan(berkas_id, [_usul(1, "ada", _jenis()), _usul(2, "luar")], "admin", _detik(1))

    # Act
    sebelum = retensi.sapu(_hari(179))
    sesudah = retensi.sapu(_hari(180))

    # Assert
    assert (sebelum.ditandai, sesudah.ditandai, sesudah.menunggu) == (0, 1, 0)


def test_pemetaan_baru_belum_terkirim_tidak_dihapus_walau_lewat_180_hari(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    peta.simpan_pemetaan(berkas_id, [_usul(1)], "admin", _detik(1))

    # Act
    hasil = retensi.sapu(_hari(400))

    # Assert
    assert (hasil.ditandai, hasil.menunggu) == (0, 1)
    assert (contoh.folder / berkas_id).exists()


def test_pemetaan_terkirim_tanpa_putusan_tidak_dihapus_walau_lewat_180_hari(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    peta.simpan_pemetaan(berkas_id, [_usul(1)], "admin", _detik(1))
    peta.kirim(berkas_id, "admin", _detik(1))

    # Act
    hasil = retensi.sapu(_hari(400))

    # Assert
    assert (hasil.ditandai, hasil.menunggu) == (0, 1)
    assert (contoh.folder / berkas_id).exists()


def test_jatuh_tempo_dihitung_dari_putusan_berlaku_bukan_dari_unggah(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    _kirim_dan_putuskan(berkas_id, hari_putus=200)

    # Act
    sebelum = retensi.sapu(_hari(379))
    sesudah = retensi.sapu(_hari(380))

    # Assert
    assert sebelum.ditandai == 0  # sudah 379 hari sejak unggah, tapi baru 179 hari sejak putusan
    assert sesudah.ditandai == 1


def test_pemetaan_diubah_setelah_putusan_membuat_berkas_menunggu_lagi(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    _kirim_dan_putuskan(berkas_id, hari_putus=10)
    peta.simpan_pemetaan(berkas_id, [_usul(1, ringkas="Soal lain")], "admin", _detik(20))

    # Act
    hasil = retensi.sapu(_hari(500))

    # Assert
    assert (hasil.ditandai, hasil.menunggu) == (0, 1)
    assert (contoh.folder / berkas_id).exists()


# --- berkas di folder dan galat -------------------------------------------------------------

def test_berkas_lain_di_folder_tidak_disentuh(contoh):
    # Arrange
    _siapkan(contoh, 1)
    lain = contoh.folder / "catatan-lain.txt"
    lain.write_bytes(b"x")
    sementara = contoh.folder / (".tmp-" + "d" * 32)
    sementara.write_bytes(b"x")
    luar = contoh.tmp / "luar.bin"
    luar.write_bytes(b"x")
    tautan = contoh.folder / ("e" * 32)
    os.symlink(luar, tautan)

    # Act
    retensi.sapu(_hari(180))

    # Assert
    assert lain.exists() and sementara.exists() and luar.exists()
    assert tautan.is_symlink()


def test_folder_tidak_ada_tidak_menandai_apa_pun_dan_dihitung_gagal(contoh, monkeypatch):
    # Arrange
    berkas_id = _siapkan(contoh, 1, tulis=False)
    monkeypatch.setenv(B.ENV_FOLDER, str(contoh.tmp / "tidak-ada"))

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.gagal) == (0, 1)
    assert _hapus_tercatat(contoh, berkas_id) == []
    assert not (contoh.tmp / "tidak-ada").exists()


def test_folder_berupa_symlink_ditolak_tanpa_menandai_apa_pun(contoh, monkeypatch):
    # Arrange
    asli = contoh.tmp / "asli"
    asli.mkdir()
    tautan = contoh.tmp / "tautan"
    os.symlink(asli, tautan)
    berkas_id = _siapkan(contoh, 1, tulis=False)
    (asli / berkas_id).write_bytes(b"x")
    monkeypatch.setenv(B.ENV_FOLDER, str(tautan))

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.gagal) == (0, 1)
    assert (asli / berkas_id).exists()
    assert _hapus_tercatat(contoh, berkas_id) == []


def test_berkas_sudah_hilang_di_cakram_tetap_ditandai_dan_dihitung_sudah_hilang(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1, tulis=False)

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.berkas_sudah_hilang, hasil.gagal) == (1, 0, 1, 0)
    assert _hapus_tercatat(contoh, berkas_id) == [("retensi", "retensi")]


def test_semua_jatuh_tempo_hilang_di_folder_dianggap_folder_salah_tanpa_tanda(contoh):
    # Arrange: dua berkas tercatat tapi folder (env salah) tidak memuat satu pun
    pertama, kedua = _siapkan(contoh, 1, tulis=False), _siapkan(contoh, 2, tulis=False)

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.berkas_sudah_hilang, hasil.gagal) == (0, 0, 2)
    assert hasil.folder_mencurigakan
    assert _hapus_tercatat(contoh, pertama) == [] and _hapus_tercatat(contoh, kedua) == []
    assert "OSN_DIREKTORI_CONTOH_LOMBA" in retensi.peringatan(hasil)


def test_sebagian_hilang_tetap_disapu_normal(contoh):
    # Arrange
    ada, hilang = _siapkan(contoh, 1), _siapkan(contoh, 2, tulis=False)

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.berkas_sudah_hilang, hasil.gagal) == (2, 1, 1, 0)
    assert not (contoh.folder / ada).exists()
    assert _hapus_tercatat(contoh, hilang) == [("retensi", "retensi")]


def test_galat_hapus_satu_berkas_tidak_menandainya_dan_tidak_menghentikan_yang_lain(contoh, monkeypatch):
    # Arrange
    rusak, sehat = _siapkan(contoh, 1), _siapkan(contoh, 2)
    hapus_asli = berkas.hapus

    def hapus_selektif(nama, lokasi=None):
        if nama == rusak:
            raise PermissionError("izin ditolak")
        return hapus_asli(nama, lokasi)

    monkeypatch.setattr(berkas, "hapus", hapus_selektif)

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.gagal) == (1, 1)
    assert _hapus_tercatat(contoh, rusak) == []
    assert _hapus_tercatat(contoh, sehat) == [("retensi", "retensi")]
    assert (contoh.folder / rusak).exists()


def test_sapu_kedua_tanpa_perubahan_menghasilkan_nol(contoh):
    # Arrange
    _siapkan(contoh, 1)
    retensi.sapu(_hari(180))

    # Act
    hasil = retensi.sapu(_hari(181))

    # Assert
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.berkas_sudah_hilang, hasil.gagal) == (0, 0, 0, 0)


# --- ambang penghapusan massal ----------------------------------------------------------------

def test_dua_puluh_lima_berkas_jatuh_tempo_semua_dihapus(contoh):
    # Arrange
    ids = [_siapkan(contoh, n) for n in range(1, 26)]

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.gagal, hasil.melebihi_ambang) == (25, 25, 0, False)
    assert not any((contoh.folder / berkas_id).exists() for berkas_id in ids)


def test_dua_puluh_enam_berkas_jatuh_tempo_tidak_ada_yang_dihapus_atau_ditandai(contoh):
    # Arrange
    ids = [_siapkan(contoh, n) for n in range(1, 27)]

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.ditandai, hasil.berkas_dihapus, hasil.gagal, hasil.melebihi_ambang) == (0, 0, 26, True)
    assert all((contoh.folder / berkas_id).exists() for berkas_id in ids)
    assert _kueri(contoh, "SELECT COUNT(*) FROM contoh_hapus") == [(0,)]
    assert retensi.peringatan(hasil) == (
        "26 berkas jatuh tempo melebihi ambang 25; tidak ada yang dihapus, periksa jam/DB.")


# --- DB contoh belum siap ---------------------------------------------------------------------

def test_db_contoh_belum_ada_dilewati_tanpa_menyentuh_folder(contoh):
    # Arrange
    sisa = contoh.folder / ("f" * 32)
    sisa.write_bytes(b"x")

    # Act
    hasil = retensi.sapu(_hari(400))

    # Assert
    assert hasil.dilewati and (hasil.ditandai, hasil.gagal) == (0, 0)
    assert sisa.exists() and not contoh.db.exists()


def test_db_versi_2_tetap_disapu_dan_tidak_dilewati(contoh):
    # Arrange
    _siapkan(contoh, 1)
    kon = sqlite3.connect(contoh.db)
    kon.execute("PRAGMA user_version = 2")
    kon.close()

    # Act
    hasil = retensi.sapu(_hari(180))

    # Assert
    assert (hasil.dilewati, hasil.ditandai) == (False, 1)

def test_jatuh_tempo_memakai_putusan_terakhir_dari_beberapa_baris(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    peta.simpan_pemetaan(berkas_id, [_usul(1), _usul(2)], "admin", _detik(1))
    peta.kirim(berkas_id, "admin", _detik(1))
    peta.simpan_putusan(berkas_id, {1: "buat"}, "admin", _detik(100))
    peta.simpan_putusan(berkas_id, {2: "tidak"}, "admin", _detik(200))

    # Act
    sebelum = retensi.sapu(_hari(379))
    sesudah = retensi.sapu(_hari(380))

    # Assert
    assert (sebelum.ditandai, sesudah.ditandai) == (0, 1)


def test_pemetaan_terkirim_lalu_diubah_ada_dihitung_dari_kiriman_terakhir(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    peta.simpan_pemetaan(berkas_id, [_usul(1)], "admin", _detik(1))
    peta.kirim(berkas_id, "admin", _detik(150))
    peta.simpan_pemetaan(berkas_id, [_usul(1, "ada", _jenis())], "admin", _detik(151))

    # Act
    sebelum = retensi.sapu(_hari(329))
    sesudah = retensi.sapu(_hari(330))

    # Assert
    assert (sebelum.ditandai, sesudah.ditandai) == (0, 1)


def test_folder_tidak_terbaca_dihitung_gagal_tanpa_menandai(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    contoh.folder.chmod(0o000)

    # Act
    try:
        hasil = retensi.sapu(_hari(180))
    finally:
        contoh.folder.chmod(0o700)

    # Assert
    assert (hasil.ditandai, hasil.gagal) == (0, 1)
    assert _hapus_tercatat(contoh, berkas_id) == []


def test_db_versi_1_dilewati_tanpa_menyentuh_folder(contoh):
    # Arrange
    berkas_id = _siapkan(contoh, 1)
    kon = sqlite3.connect(contoh.db)
    kon.execute("PRAGMA user_version = 1")
    kon.close()

    # Act
    hasil = retensi.sapu(_hari(400))

    # Assert
    assert hasil.dilewati
    assert (contoh.folder / berkas_id).exists()


# --- jalur CLI pesanan_retensi.main -------------------------------------------------------------

def _siapkan_admin(tmp_path):
    """DB admin transfer sintetis dan folder bukti transfer kosong."""
    db = tk.siapkan_db_transfer(tmp_path)
    bukti = tmp_path / "bukti"
    bukti.mkdir(exist_ok=True)
    return db, bukti


def test_cli_menyapu_berkas_contoh_dan_mencetak_angka_tanpa_nama(contoh, tmp_path, capsys):
    # Arrange
    db, bukti = _siapkan_admin(tmp_path)
    berkas_id = _siapkan(contoh, 1)

    # Act
    kode = pr.main(["--database", str(db), "--folder", str(bukti)], sekarang=SEKARANG_CLI)

    # Assert
    keluar = capsys.readouterr()
    assert kode == 0
    assert ("Sapu retensi contoh Lomba: 1 ditandai, 1 berkas dihapus, 0 sudah hilang, 0 gagal, "
            "0 menunggu keputusan.") in keluar.out
    assert berkas_id not in keluar.out + keluar.err
    assert not (contoh.folder / berkas_id).exists()


def test_cli_db_contoh_belum_ada_dilewati_dan_keluar_0(contoh, tmp_path, capsys):
    # Arrange
    db, bukti = _siapkan_admin(tmp_path)

    # Act
    kode = pr.main(["--database", str(db), "--folder", str(bukti)], sekarang=SEKARANG_CLI)

    # Assert
    assert kode == 0
    assert retensi.PESAN_DILEWATI in capsys.readouterr().out


def test_cli_folder_contoh_hilang_dengan_jatuh_tempo_keluar_1(contoh, tmp_path, capsys, monkeypatch):
    # Arrange
    db, bukti = _siapkan_admin(tmp_path)
    _siapkan(contoh, 1, tulis=False)
    monkeypatch.setenv(B.ENV_FOLDER, str(tmp_path / "tidak-ada"))

    # Act
    kode = pr.main(["--database", str(db), "--folder", str(bukti)], sekarang=SEKARANG_CLI)

    # Assert
    keluar = capsys.readouterr()
    assert kode == pr.EXIT_SEBAGIAN
    assert "0 ditandai, 0 berkas dihapus, 0 sudah hilang, 1 gagal" in keluar.out
    assert pr.PESAN_CONTOH_PERIKSA in keluar.err
    assert "Traceback" not in keluar.err


def test_cli_galat_langkah_contoh_tidak_menggagalkan_sapuan_bukti_dan_tanpa_path(contoh, tmp_path, capsys, monkeypatch):
    # Arrange
    db, bukti = _siapkan_admin(tmp_path)
    with tf.buka(db, tulis_data=True) as kon:
        order, _ = tk.menunggu(kon, 1)
        tf.setujui(kon, order["order_id"], tk.ADMIN, tk.SESUDAH_UPLOAD)
    (bukti / tk.berkas(1)).write_bytes(JPEG)

    def meledak(kini):
        raise OSError("gagal membaca /rahasia/contoh/jalur")

    monkeypatch.setattr(retensi, "sapu", meledak)

    # Act
    kode = pr.main(["--database", str(db), "--folder", str(bukti)], sekarang=SEKARANG_CLI)

    # Assert
    keluar = capsys.readouterr()
    assert kode == pr.EXIT_SEBAGIAN
    assert "Sapu retensi selesai" in keluar.out and "1 bukti ditandai" in keluar.out
    assert "/rahasia" not in keluar.out + keluar.err and "Traceback" not in keluar.err
    assert pr.PESAN_CONTOH_GAGAL in keluar.err
    assert not (bukti / tk.berkas(1)).exists()


def test_cli_dua_puluh_enam_berkas_melebihi_ambang_keluar_1_tanpa_hapus(contoh, tmp_path, capsys):
    # Arrange
    db, bukti = _siapkan_admin(tmp_path)
    ids = [_siapkan(contoh, n) for n in range(1, 27)]

    # Act
    kode = pr.main(["--database", str(db), "--folder", str(bukti)], sekarang=SEKARANG_CLI)

    # Assert
    keluar = capsys.readouterr()
    assert kode == pr.EXIT_SEBAGIAN
    assert "26 berkas jatuh tempo melebihi ambang 25; tidak ada yang dihapus, periksa jam/DB." in keluar.err
    assert pr.PESAN_CONTOH_PERIKSA not in keluar.err
    assert all((contoh.folder / berkas_id).exists() for berkas_id in ids)
    assert _kueri(contoh, "SELECT COUNT(*) FROM contoh_hapus") == [(0,)]

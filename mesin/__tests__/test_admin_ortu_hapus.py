"""Jejak `ortu_jejak`, hapus data keluarga, dan hapus siswa kosong terhadap akun orang tua (F5b). Data sintetis."""
import json
import sqlite3

import pytest

import admin_backup
import akun_ortu_store as ortu
import auth
import database
import family_deletion as hapus
import sessions
from test_family_deletion import TARGET, _jalankan, _perintah, penyimpanan  # noqa: F401  (fixture bersama)

ORTU = "akun_" + "1" * 32
ORTU_LAIN = "akun_" + "2" * 32
WA = "6281200000001"
WA_LAIN = "6281200000002"
SANDI = "sandi-ortu-sintetis"
KINI = 1800000000


def _baris(path, sql, argumen=()):
    with database.buka(path) as kon:
        return [tuple(b) for b in kon.execute(sql, argumen)]


# --- ortu_jejak ------------------------------------------------------------------------------------------


@pytest.fixture
def basis(tmp_path):
    berkas = tmp_path / "belajar.db"
    database.siapkan(berkas)
    database.siapkan(berkas)
    with database.buka(berkas) as kon:
        ortu.catat_jejak(kon, ORTU, "reset_sandi", "admin-uji", " lupa sandi ", KINI)
    return berkas


def test_jejak_tersimpan_tanpa_login(basis):
    assert _baris(basis, "SELECT id_akun, aksi, oleh, alasan FROM ortu_jejak") == [
        (ORTU, "reset_sandi", "admin-uji", "lupa sandi")]
    kolom = [b[1] for b in _baris(basis, "PRAGMA table_info(ortu_jejak)")]
    assert kolom == ["id", "id_akun", "aksi", "oleh", "alasan", "dibuat"]


@pytest.mark.parametrize("sql", [
    "UPDATE ortu_jejak SET alasan = 'ubah'", "UPDATE ortu_jejak SET id_akun = id_akun", "DELETE FROM ortu_jejak"])
def test_jejak_tidak_bisa_diubah_atau_dihapus(basis, sql):
    with pytest.raises(sqlite3.IntegrityError):
        with database.buka(basis) as kon:
            kon.execute(sql)
    assert len(_baris(basis, "SELECT * FROM ortu_jejak")) == 1


@pytest.mark.parametrize("aksi, oleh, alasan", [
    ("sambung", "admin", "x"), ("reset_sandi", "", "x"), ("reset_sandi", "a" * 65, "x"),
    ("reset_sandi", "admin", " "), ("reset_sandi", "admin", "a" * 201)])
def test_jejak_menolak_isi_tak_sah(basis, aksi, oleh, alasan):
    with pytest.raises((ValueError, sqlite3.IntegrityError)):
        with database.buka(basis) as kon:
            ortu.catat_jejak(kon, ORTU, aksi, oleh, alasan, KINI)
    assert len(_baris(basis, "SELECT * FROM ortu_jejak")) == 1


def test_ada_jejak_hapus_hanya_untuk_aksi_hapus(basis):
    with database.buka(basis) as kon:
        assert ortu.ada_jejak_hapus(kon, ORTU) is False
        ortu.catat_jejak(kon, ORTU, "hapus_akun", "admin-uji", "diminta", KINI)
        assert ortu.ada_jejak_hapus(kon, ORTU) is True
        assert ortu.ada_jejak_hapus(kon, ORTU_LAIN) is False


# --- hapus data keluarga ---------------------------------------------------------------------------------


def _siapkan_ortu(data, *, anak_luar: bool):
    """Akun orang tua memegang anak target (dan anak keluarga lain bila diminta); sesi aktif dibuat."""
    paths, _bundle, _hasil, target_sid, lain_sid, *_ = data
    principal = auth.terbitkan_akun_orang_tua(ORTU, SANDI, paths["auth"])
    with database.buka(paths["belajar"]) as kon:
        ortu.daftarkan_login(kon, ORTU, WA, KINI)
        ortu.pasang_pin(kon, ORTU, "4826", KINI)
        ortu.sambungkan(kon, ORTU, target_sid, "admin-uji", "uji", KINI)
        if anak_luar:
            ortu.sambungkan(kon, ORTU, lain_sid, "admin-uji", "uji", KINI)
    sessions.buat_dari_principal(principal, path=paths["sesi"], path_akun=paths["auth"])
    return paths


def _preview(paths):
    return hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                         paths["ai"], paths["pendamping"], target_id=TARGET)


def _sesi_akun(paths) -> list:
    return sorted(item["id_akun"] for item in sessions.muat(paths["sesi"]).values())


def _jalankan_dan_cutover(data, paths):
    _p, _bundle, hasil, *_ = data
    live = {k: p.read_bytes() for k, p in paths.items()}
    selesai = _jalankan(data, _perintah(_preview(paths)))
    assert {k: p.read_bytes() for k, p in paths.items()} == live, "sumber aktif tidak boleh ditulis"
    receipt_path = hasil / "receipt.json"
    receipt = json.loads(receipt_path.read_text())
    assert admin_backup.validasi_bundle(hasil / "bundle").bundle_id == receipt["bundle_hasil_id"]
    dicabut = hapus.cabut_sesi_setelah_cutover(paths["sesi"], target_id=TARGET, receipt_path=receipt_path)
    assert dicabut == selesai.sesi_dicabut == receipt["sesi_dicabut"]
    return selesai, receipt, hasil / "bundle"


def test_akun_ortu_tanpa_anak_lain_ikut_dihapus(penyimpanan):
    paths = _siapkan_ortu(penyimpanan, anak_luar=False)
    target_sid = penyimpanan[3]
    assert _preview(paths).jumlah_sambungan_ortu == 1
    selesai, receipt, bundle = _jalankan_dan_cutover(penyimpanan, paths)
    db = bundle / "latihan.db"
    ((siswa, oleh, alasan, dicabut),) = _baris(
        db, "SELECT siswa_id, dicabut_oleh, dicabut_alasan, dicabut FROM wali_anak")
    assert (siswa, oleh, alasan) == (target_sid, "hapus_keluarga", "hapus data keluarga") and dicabut
    assert _baris(db, "SELECT COUNT(*) FROM ortu_login") == [(0,)]
    assert _baris(db, "SELECT COUNT(*) FROM ortu_pin") == [(0,)]
    assert _baris(db, "SELECT id_akun, aksi, oleh FROM ortu_jejak") == [(ORTU, "hapus_akun", "hapus_keluarga")]
    assert auth.cari_akun_id(ORTU, auth.PERAN_ORANG_TUA, bundle / "sandi.json") is None
    assert selesai.sesi_dicabut == 2 and ORTU not in _sesi_akun(paths) and TARGET not in _sesi_akun(paths)
    assert receipt["akun_orang_tua"]["sambungan_dicabut"] == 1
    assert len(receipt["akun_orang_tua"]["dihapus_sidik"]) == 1
    assert ORTU not in json.dumps(receipt) and WA not in json.dumps(receipt)


def test_akun_ortu_dengan_anak_lain_tetap(penyimpanan):
    paths = _siapkan_ortu(penyimpanan, anak_luar=True)
    lain_sid = penyimpanan[4]
    selesai, receipt, bundle = _jalankan_dan_cutover(penyimpanan, paths)
    db = bundle / "latihan.db"
    assert _baris(db, "SELECT siswa_id FROM wali_anak WHERE dicabut IS NULL") == [(lain_sid,)]
    assert _baris(db, "SELECT id_akun, wa FROM ortu_login") == [(ORTU, WA)]
    assert _baris(db, "SELECT COUNT(*) FROM ortu_pin") == [(1,)]
    assert _baris(db, "SELECT COUNT(*) FROM ortu_jejak") == [(0,)]
    assert auth.cari_akun_id(ORTU, auth.PERAN_ORANG_TUA, bundle / "sandi.json") is not None
    assert selesai.sesi_dicabut == 1 and ORTU in _sesi_akun(paths)
    assert receipt["akun_orang_tua"] == {"sambungan_dicabut": 1, "dihapus_sidik": []}


def test_sambungan_berubah_setelah_preview_ditolak(penyimpanan):
    paths = _siapkan_ortu(penyimpanan, anak_luar=False)
    inv = _preview(paths)
    with database.buka(paths["belajar"]) as kon:
        ortu.cabut(kon, ORTU, penyimpanan[3], "admin-uji", "uji", KINI)
    with pytest.raises(hapus.PenghapusanDitolak, match="inventaris berubah"):
        _jalankan(penyimpanan, _perintah(inv))


@pytest.mark.parametrize("tabel", [("ortu_jejak",), ("wali_anak", "ortu_pin", "ortu_login", "ortu_jejak")])
def test_basis_lama_tanpa_tabel_tetap_berhasil(penyimpanan, tabel):
    paths = _siapkan_ortu(penyimpanan, anak_luar=False) if len(tabel) == 1 else penyimpanan[0]
    with database.buka(paths["belajar"]) as kon:
        for nama in tabel:
            kon.execute("DROP TABLE " + nama)
    assert _jalankan(penyimpanan, _perintah(_preview(paths))).status == "succeeded"

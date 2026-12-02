"""Tahap C: DROP tabel Pendamping tanpa arsip (versi 4 -> 5). Data sintetis di tmp_path."""
import sqlite3

import pytest

import assistant_schema as S
import assistant_store

AKUN = "akun_" + "c" * 32


# Daftar eksplisit, bukan S.TABEL_TAHAP_C: mengecilkan konstanta tidak boleh diam-diam melemahkan guard DROP.
TABEL_PENDAMPING_EKSPLISIT = (
    "tinjauan_usulan", "usulan_latihan", "operasi", "pesan", "memori",
    "persetujuan_konteks", "persetujuan", "preferensi_memori", "chat", "migrasi_pendamping",
)


def _tabel_pendamping(path):
    with sqlite3.connect(path) as kon:
        return sorted(r[0] for r in kon.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN (%s)"
            % ",".join("?" * len(TABEL_PENDAMPING_EKSPLISIT)), TABEL_PENDAMPING_EKSPLISIT))


def _buat_skema_versi_4_berisi_chat(path):
    """Keadaan sebelum tahap C: skema lama dengan satu chat (induk FK dari pesan/operasi/usulan)."""
    with S.buka(path) as kon:
        S._bangun_skema_sebelum_drop(kon)
        assistant_store.buat_chat(kon, AKUN, "aktif", sekarang=10)
    return path


@pytest.fixture
def berkas(tmp_path):
    return tmp_path / "pendamping.db"


def test_db_baru_langsung_versi_5_tanpa_tabel_pendamping(berkas):
    S.siapkan(berkas)

    with sqlite3.connect(berkas) as kon:
        versi = kon.execute("PRAGMA user_version").fetchone()[0]

    assert versi == S.VERSI_SKEMA == 5
    assert _tabel_pendamping(berkas) == []


def test_db_versi_4_berisi_data_di_drop_tanpa_galat_dan_versi_naik(berkas):
    _buat_skema_versi_4_berisi_chat(berkas)
    assert _tabel_pendamping(berkas) != []

    S.siapkan(berkas)

    with sqlite3.connect(berkas) as kon:
        versi = kon.execute("PRAGMA user_version").fetchone()[0]
        fk_rusak = kon.execute("PRAGMA foreign_key_check").fetchall()
    assert versi == 5
    assert _tabel_pendamping(berkas) == []
    assert fk_rusak == []


def test_siapkan_pada_versi_5_tidak_membuat_ulang_tabel(berkas):
    """Guard tahap C: pemanggil seperti admin_backup (siapkan pada salinan) tidak boleh menghidupkan tabel lagi."""
    S.siapkan(berkas)

    S.siapkan(berkas)

    assert _tabel_pendamping(berkas) == []


def test_siapkan_berulang_idempoten_setelah_drop(berkas):
    _buat_skema_versi_4_berisi_chat(berkas)
    S.siapkan(berkas)

    S.siapkan(berkas)
    S.siapkan(berkas)

    with sqlite3.connect(berkas) as kon:
        assert kon.execute("PRAGMA user_version").fetchone()[0] == 5


def test_siapkan_saat_start_tidak_membuat_berkas_baru(berkas):
    S.siapkan_saat_start(berkas)

    assert not berkas.exists()


def test_siapkan_saat_start_menjalankan_drop_untuk_berkas_yang_ada(berkas):
    _buat_skema_versi_4_berisi_chat(berkas)

    S.siapkan_saat_start(berkas)

    assert _tabel_pendamping(berkas) == []


def test_versi_lebih_baru_dari_aplikasi_ditolak(berkas):
    S.siapkan(berkas)
    with sqlite3.connect(berkas) as kon:
        kon.execute(f"PRAGMA user_version = {S.VERSI_SKEMA + 1}")

    with pytest.raises(RuntimeError):
        S.siapkan(berkas)

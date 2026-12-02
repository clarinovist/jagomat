"""Backup operasional dan harian setelah DROP tabel Pendamping (tahap C).

Berkas pendamping.db tetap ada dengan VERSI_SKEMA dan tanpa tabel tahap C,
sehingga backup harian (21.45) dan offsite (22.00) tidak boleh gagal karenanya.
"""
from contextlib import closing
import importlib.util
from pathlib import Path
import sqlite3

import pytest

import admin_backup
import assistant_schema
import research_store
from test_admin_backup import _buat_bundle

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
REV = "a" * 40
IMAGE = "sha256:" + "b" * 64


def _muat(nama):
    spec = importlib.util.spec_from_file_location(nama, SCRIPTS / (nama + ".py"))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


backup = _muat("operational_backup")
harian = _muat("backup_harian")


def _versi_dan_tabel(path):
    with closing(sqlite3.connect(path)) as kon:
        versi = kon.execute("PRAGMA user_version").fetchone()[0]
        tabel = {
            baris[0] for baris in kon.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
    return versi, tabel


def _db_sintetis(path):
    with closing(sqlite3.connect(path)) as kon:
        kon.execute("CREATE TABLE t(x INTEGER)")
        kon.executemany("INSERT INTO t VALUES (?)", [(1,), (2,)])
        kon.commit()
    path.chmod(0o600)


def test_capture_operasional_pasca_drop_lolos_validasi(tmp_path):
    data = _buat_bundle(tmp_path)  # siapkan: v4 lalu DROP tahap C
    (data / "manifest.json").unlink()
    research_store.siapkan(data / "riset-konsumen.db", sekarang=1)
    (data / "riset-konsumen.db").chmod(0o600)
    (data / "transient").mkdir()
    target = tmp_path / "backup-uji"

    hasil = backup.capture(data, target, REV, IMAGE, lambda: None)

    assert hasil["ok"] and hasil["core_files"] == 5
    versi, tabel = _versi_dan_tabel(target / "bundle" / "pendamping.db")
    assert versi == assistant_schema.VERSI_SKEMA == 5
    assert not tabel & set(assistant_schema.TABEL_TAHAP_C)
    assert backup.validate(target)["ok"]


def test_cadangkan_harian_pasca_drop_menyalin_pendamping_v5(tmp_path):
    data = tmp_path / "data"
    data.mkdir(mode=0o700)
    _db_sintetis(data / "latihan.db")
    assistant_schema.siapkan(data / "pendamping.db")  # v4 lalu DROP tahap C
    (data / "sandi.json").write_text('{"akun": []}', encoding="utf-8")
    (data / "sandi.json").chmod(0o600)

    hasil = harian.cadangkan(
        data, tmp_path / "backup",
        wajib=("latihan.db", "pendamping.db"), sekarang=100,
    )

    versi, tabel = _versi_dan_tabel(hasil / "pendamping.db")
    assert versi == 5
    assert not tabel & set(assistant_schema.TABEL_TAHAP_C)
    assert harian.validasi(hasil)


def test_validator_menolak_pendamping_v5_yang_masih_punya_tabel_tahap_c(tmp_path):
    # Versi 5 tanpa DROP (mis. DROP terlewat) tidak boleh lolos sebagai bundle pasca-DROP.
    berkas = tmp_path / "pendamping.db"
    with closing(sqlite3.connect(berkas)) as kon:
        kon.execute("CREATE TABLE chat (id TEXT)")
        kon.execute("PRAGMA user_version = 5")
        kon.commit()

    with pytest.raises(admin_backup.BackupTidakSah):
        admin_backup._versi_pendamping(berkas)


def test_validator_menerima_pendamping_v4_lengkap_sebelum_drop(tmp_path):
    berkas = tmp_path / "pendamping.db"
    with closing(sqlite3.connect(berkas)) as kon:
        assistant_schema._bangun_skema_sebelum_drop(kon)

    assert admin_backup._versi_pendamping(berkas) == 4

"""Wiring pengembalian kelas (`pengembalian_*`): store, CLI migrasi, backup (deteksi, migrasi, rehearsal), dan probe deploy.

Semua DB sintetis sementara (`kelas_kit`, bundle `test_admin_backup`); tidak menyentuh DB nyata.
"""
import hashlib
import importlib.util
import inspect
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

import admin_backup
import admin_backup_pesanan
import admin_store
import admin_store_core
import pengembalian_kelas_migrasi as pm
import schema_kelas
import schema_pengembalian_kelas as spk
import schema_pesanan
import schema_purna
import schema_refund
import schema_refund_nominal as srn
import schema_transfer
from kelas_kit import siapkan_db_kelas
from test_admin_backup import _buat_ai_v2, _buat_bundle
from transfer_kit import siapkan_db_transfer

AKAR = Path(__file__).resolve().parents[2]
SUMBER_MESIN = AKAR / "mesin"
PREFIKS = "import sqlite3\nfrom pathlib import Path\n"
SKEMA_RUSAK = "struktur pengembalian kelas tidak lengkap"


def _deployer():
    spec = importlib.util.spec_from_file_location("deploy_pengembalian_uji", AKAR / "scripts/deploy.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def _ubah(path, sql):
    with sqlite3.connect(path) as kon:
        kon.execute("PRAGMA foreign_keys=OFF")
        kon.executescript(sql)


def _dump(path):
    with sqlite3.connect(path) as kon:
        return tuple(kon.iterdump())


def _sidik(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _buka(path):
    with admin_store.buka_baca(path):
        pass


def _db_pengembalian(tmp_path):
    """DB sintetis dengan pesanan + transfer + purna + kelas + pengembalian terpasang."""
    path = siapkan_db_kelas(tmp_path)
    spk.migrasikan(path)
    return path


def _struktur_lain(path):
    """sqlite_master di luar namespace pengembalian_*; harus identik sebelum dan sesudah migrasi."""
    with sqlite3.connect(path) as kon:
        return tuple(kon.execute(
            "SELECT type,name,tbl_name,sql FROM sqlite_master "
            "WHERE tbl_name NOT GLOB 'pengembalian_*' ORDER BY type,name"))


def _validator_lain(path):
    with sqlite3.connect(path) as kon:
        return (schema_kelas.validasi(kon), schema_pesanan.validasi(kon), schema_transfer.validasi(kon),
                schema_refund.validasi(kon), srn.validasi(kon))


def _bundle_pengembalian(tmp_path, *, pengembalian=False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    bundle = _buat_bundle(tmp_path)
    admin = bundle / "admin-control.db"
    schema_pesanan.migrasikan(admin)
    schema_transfer.migrasikan(admin)
    schema_purna.migrasikan(admin)
    schema_kelas.migrasikan(admin)
    if pengembalian:
        spk.migrasikan(admin)
    (bundle / "manifest.json").unlink()
    admin_backup.buat_manifest(bundle, bundle_id="backup-sintetis-pengembalian", cutoff=501)
    return bundle


def _ulang_manifest(bundle, bundle_id, cutoff):
    (bundle / "manifest.json").unlink()
    admin_backup.buat_manifest(bundle, bundle_id=bundle_id, cutoff=cutoff)


# --- probe deploy (scripts/deploy.py) -------------------------------------------------------

def test_probe_skema_memuat_blok_pengembalian_setelah_nominal():
    deploy = _deployer()
    skrip = deploy.PROBE_SKEMA
    assert deploy.PROBE_PENGEMBALIAN_SKEMA in skrip
    assert "GLOB 'pengembalian_*'" in deploy.PROBE_PENGEMBALIAN_SKEMA
    assert "/app/schema_pengembalian_kelas.py" in deploy.PROBE_PENGEMBALIAN_SKEMA
    assert "'schema_pengembalian_parsial'" in deploy.PROBE_PENGEMBALIAN_SKEMA
    assert skrip.index("schema_refund_nominal.validasi") < skrip.index("schema_pengembalian_kelas.validasi")
    assert skrip.index("schema_pengembalian_kelas.validasi") < skrip.index("print('OSN_SCHEMA_ADMIN9_AI2_OK')")


def test_probe_skema_dan_image_tetap_python_valid_dengan_marker_image():
    deploy = _deployer()
    compile(deploy.PROBE_SKEMA, "PROBE_SKEMA", "exec")
    compile(deploy.PROBE_IMAGE, "PROBE_IMAGE", "exec")
    assert deploy.PROBE_IMAGE.count("print('OSN_IMAGE_ADMIN9_AI2_OK')") == 1


def test_probe_image_memasang_pengembalian_setelah_kelas_dengan_penjaga_import():
    sumber = _deployer().PROBE_IMAGE
    awal = sumber.index("import schema_pengembalian_kelas")
    assert sumber.index("import schema_kelas") < awal < sumber.index("import schema_jadwal")
    potongan = sumber[awal:sumber.index("import schema_jadwal")]
    assert "except ImportError" in potongan
    assert "if schema_pengembalian_kelas is not None and schema_kelas is not None:" in potongan
    assert "assert not schema_pengembalian_kelas.validasi(kon)" in potongan
    assert "assert schema_pengembalian_kelas.validasi(kon)" in potongan
    assert "PRAGMA foreign_key_check" in potongan


def _jalankan_probe_pengembalian(tmp_path, sumber_app=SUMBER_MESIN):
    skrip = PREFIKS + _deployer().PROBE_PENGEMBALIAN_SKEMA.replace(
        "/app/", str(sumber_app) + "/").replace("/data/", str(tmp_path) + "/")
    return subprocess.run([sys.executable, "-E", "-B", "-"], input=skrip,
                          cwd=str(SUMBER_MESIN), capture_output=True, text=True,
                          timeout=20, check=False, shell=False)


def test_probe_pengembalian_lulus_tanpa_tabel_dan_tidak_mengubah_db(tmp_path):
    path = siapkan_db_kelas(tmp_path)
    sebelum = _sidik(path)
    hasil = _jalankan_probe_pengembalian(tmp_path)
    assert hasil.returncode == 0, hasil.stderr
    assert _sidik(path) == sebelum


def test_probe_pengembalian_lulus_pada_namespace_utuh(tmp_path):
    path = _db_pengembalian(tmp_path)
    sebelum = _sidik(path)
    hasil = _jalankan_probe_pengembalian(tmp_path)
    assert hasil.returncode == 0, hasil.stderr
    assert _sidik(path) == sebelum


def test_probe_pengembalian_rusak_menggagalkan(tmp_path):
    path = _db_pengembalian(tmp_path)
    _ubah(path, "DROP TRIGGER pengembalian_kelas_wajib_lunas")
    hasil = _jalankan_probe_pengembalian(tmp_path)
    assert hasil.returncode == 1 and SKEMA_RUSAK in hasil.stderr


def test_image_lama_tanpa_modul_pengembalian_tidak_memeriksa_tabel(tmp_path):
    path = _db_pengembalian(tmp_path)
    _ubah(path, "DROP TRIGGER pengembalian_kelas_wajib_lunas")
    kosong = tmp_path / "app-lama"
    kosong.mkdir()
    assert _jalankan_probe_pengembalian(tmp_path, kosong).returncode == 0


# --- store (admin_store_core) ----------------------------------------------------------------

def test_validasi_skema_memvalidasi_pengembalian_setelah_nominal():
    sumber = inspect.getsource(admin_store_core.validasi_skema)
    assert sumber.index("schema_refund_nominal.validasi") < sumber.index("schema_pengembalian_kelas.validasi")


def test_db_dengan_pengembalian_utuh_terbuka(tmp_path):
    _buka(_db_pengembalian(tmp_path))


@pytest.mark.parametrize("rusak", [
    "DROP TRIGGER pengembalian_kelas_wajib_lunas",
    "DROP TRIGGER pengembalian_kelas_tolak_penuh",
    "DROP TRIGGER pengembalian_kelas_tolak_update",
])
def test_pengembalian_dengan_trigger_hilang_ditolak_store(tmp_path, rusak):
    path = _db_pengembalian(tmp_path)
    _ubah(path, rusak)
    with pytest.raises(admin_store.StoreBelumSiap, match="pengembalian kelas"):
        _buka(path)


def test_pengembalian_tanpa_ledger_kelas_ditolak_store(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    _ubah(path, spk.DDL)
    with pytest.raises(admin_store.StoreBelumSiap, match="pengembalian kelas"):
        _buka(path)


# --- CLI pengembalian_kelas_migrasi ----------------------------------------------------------

def test_nama_berkas_migrasi_pengembalian_aman_dari_fingerprint_kontrak():
    nama = pm.__file__.rsplit("/", 1)[-1]
    assert not any(kata in nama for kata in ("migrat", "schema", "database", "store"))


def test_migrasi_pengembalian_ditolak_tanpa_kelas_dan_tidak_mengubah(tmp_path, capsys):
    path = siapkan_db_transfer(tmp_path)
    sebelum = _dump(path)
    assert pm.main(["--database", str(path)]) == 2
    err = capsys.readouterr().err
    assert "Ledger kelas harus sudah terpasang" in err and "Traceback" not in err
    assert _dump(path) == sebelum


def test_migrasi_pengembalian_lulus_dan_idempoten(tmp_path, capsys):
    path = siapkan_db_kelas(tmp_path)
    assert pm.main(["--database", str(path)]) == 0
    assert "Migrasi pengembalian kelas selesai dan tervalidasi." in capsys.readouterr().out
    sesudah_pertama = _dump(path)
    assert pm.main(["--database", str(path)]) == 0
    assert _dump(path) == sesudah_pertama
    with sqlite3.connect(path) as kon:
        assert spk.validasi(kon) is True


def test_migrasi_pengembalian_struktur_parsial_ditolak_tanpa_mengubah(tmp_path, capsys):
    path = siapkan_db_kelas(tmp_path)
    pm.migrasikan(path)
    _ubah(path, "DROP TRIGGER pengembalian_kelas_wajib_lunas")
    sebelum = _dump(path)
    assert pm.main(["--database", str(path)]) == 2
    assert "Traceback" not in capsys.readouterr().err
    assert _dump(path) == sebelum


def test_migrasi_pengembalian_database_hilang_ditolak(tmp_path, capsys):
    assert pm.main(["--database", str(tmp_path / "tidak-ada.db")]) == 2
    assert "Traceback" not in capsys.readouterr().err


# --- image lama: tabel baru tidak mengubah validator yang sudah ada --------------------------

def test_validator_lama_tetap_lulus_setelah_pengembalian_terpasang(tmp_path):
    path = siapkan_db_kelas(tmp_path)
    validator_sebelum = _validator_lain(path)
    struktur_sebelum = _struktur_lain(path)
    spk.migrasikan(path)
    assert validator_sebelum[:3] == (True, True, True)
    assert _validator_lain(path) == validator_sebelum
    assert _struktur_lain(path) == struktur_sebelum
    _buka(path)


# --- backup: deteksi dan migrasi -------------------------------------------------------------

def test_deteksi_pengembalian_false_sebelum_dan_true_sesudah_migrasi(tmp_path):
    path = siapkan_db_kelas(tmp_path)
    with sqlite3.connect(path) as kon:
        assert admin_backup_pesanan.deteksi_pengembalian_kelas(kon) is False
    admin_backup_pesanan.migrasikan_pengembalian_kelas(path)
    with sqlite3.connect(path) as kon:
        assert admin_backup_pesanan.deteksi_pengembalian_kelas(kon) is True


def test_deteksi_pengembalian_tanpa_ledger_kelas_ditolak(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    with sqlite3.connect(path) as kon:
        kon.executescript(spk.DDL)
        with pytest.raises(ValueError, match="ledger kelas"):
            admin_backup_pesanan.deteksi_pengembalian_kelas(kon)


# --- backup: rehearsal (target_pengembalian) -------------------------------------------------

def test_validasi_bundle_pengembalian_false_tanpa_tabel(tmp_path):
    assert admin_backup.validasi_bundle(_bundle_pengembalian(tmp_path)).skema_pengembalian is False


def test_bundle_dengan_pengembalian_lolos_validasi_dan_rehearsal_mempertahankan(tmp_path):
    bundle = _bundle_pengembalian(tmp_path, pengembalian=True)
    assert admin_backup.validasi_bundle(bundle).skema_pengembalian is True
    assert admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2).skema_pengembalian is True


def test_bundle_pengembalian_parsial_ditolak_validasi_dan_rehearsal(tmp_path):
    bundle = _bundle_pengembalian(tmp_path, pengembalian=True)
    _ubah(bundle / "admin-control.db", "DROP TRIGGER pengembalian_kelas_wajib_lunas")
    _ulang_manifest(bundle, "backup-sintetis-pengembalian-rusak", 503)
    with pytest.raises(admin_backup.BackupTidakSah):
        admin_backup.validasi_bundle(bundle)
    with pytest.raises(admin_backup.BackupTidakSah):
        admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2)


def test_rehearsal_target_pengembalian_tanpa_kelas_ditolak(tmp_path):
    bundle = _buat_bundle(tmp_path)
    with pytest.raises(admin_backup.BackupTidakSah, match="pengembalian kelas"):
        admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2, target_pengembalian=True)


def test_rehearsal_target_pengembalian_hanya_turunan(tmp_path):
    bundle = _bundle_pengembalian(tmp_path)
    akhir = admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2, target_pengembalian=True)
    assert akhir.skema_pengembalian is True
    assert admin_backup.validasi_bundle(bundle).skema_pengembalian is False

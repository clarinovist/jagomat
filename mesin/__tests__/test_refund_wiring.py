"""Wiring alasan refund (`refund_*`): store, CLI migrasi, backup (deteksi, migrasi, rehearsal), probe deploy, dan rollback.

Namespace `refund_*` opt-in: absen sah, parsial/berbeda ditolak, migrasi eksplisit di atas ledger pesanan + transfer.
Semua DB sintetis sementara (`transfer_kit`, bundle `test_admin_backup`); tidak menyentuh DB nyata.
"""
import hashlib
import importlib.util
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

import admin_backup
import admin_backup_pesanan
import admin_store
import refund_migrasi as rm
import schema_pesanan
import schema_purna
import schema_refund
import schema_transfer
from test_admin_backup import _buat_ai_v2, _buat_bundle
from test_release_contract_compatibility import _fingerprint
from transfer_kit import siapkan_db_transfer

AKAR = Path(__file__).resolve().parents[2]
SUMBER_MESIN = AKAR / "mesin"
PREFIKS = "import sqlite3\nfrom pathlib import Path\n"
SKEMA_RUSAK = "struktur refund_alasan tidak lengkap"


def _deployer():
    spec = importlib.util.spec_from_file_location("deploy_refund_uji", AKAR / "scripts/deploy.py")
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


def _db_refund(tmp_path):
    """DB sintetis dengan pesanan + transfer + refund terpasang."""
    path = siapkan_db_transfer(tmp_path)
    schema_refund.migrasikan(path)
    return path


# --- store (admin_store_core) ----------------------------------------------------------

def test_db_tanpa_refund_tetap_terbuka(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    _buka(path)
    with admin_store.buka_baca(path) as kon:
        assert schema_refund.validasi(kon) is False


def test_db_dengan_refund_utuh_terbuka_baca_dan_tulis(tmp_path):
    path = _db_refund(tmp_path)
    _buka(path)
    with admin_store._transaksi(path):
        pass


@pytest.mark.parametrize("rusak", [
    "DROP TRIGGER refund_alasan_tolak_update",
    "DROP TRIGGER refund_alasan_wajib_refund",
    "DROP TRIGGER refund_alasan_tolak_replace",
])
def test_refund_dengan_trigger_hilang_ditolak_store(tmp_path, rusak):
    path = _db_refund(tmp_path)
    _ubah(path, rusak)
    with pytest.raises(admin_store.StoreBelumSiap, match="alasan refund"):
        _buka(path)
    with pytest.raises(admin_store.StoreBelumSiap, match="alasan refund"):
        with admin_store._transaksi(path):
            pass


def test_tabel_refund_liar_tanpa_alasan_ditolak_store(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    _ubah(path, "CREATE TABLE refund_liar(x)")
    with pytest.raises(admin_store.StoreBelumSiap, match="alasan refund"):
        _buka(path)


def test_refund_tanpa_pesanan_dan_transfer_ditolak_store(tmp_path):
    path = tmp_path / "admin-control.db"
    admin_store.siapkan(path, sekarang=1)
    _ubah(path, schema_refund.DDL)
    with pytest.raises(admin_store.StoreBelumSiap, match="alasan refund"):
        _buka(path)


def test_refund_tanpa_transfer_ditolak_store(tmp_path):
    path = tmp_path / "admin-control.db"
    admin_store.siapkan(path, sekarang=1)
    schema_pesanan.migrasikan(path)
    _ubah(path, schema_refund.DDL)
    with pytest.raises(admin_store.StoreBelumSiap, match="alasan refund"):
        _buka(path)


# --- CLI refund_migrasi -----------------------------------------------------------------

def test_migrasi_refund_ditolak_tanpa_transfer_dan_tidak_mengubah(tmp_path, capsys):
    path = tmp_path / "admin-control.db"
    admin_store.siapkan(path, sekarang=1)
    sebelum = _dump(path)
    assert rm.main(["--database", str(path)]) == 2
    err = capsys.readouterr().err
    assert "Ledger pesanan dan transfer harus sudah terpasang" in err and "Traceback" not in err
    assert _dump(path) == sebelum


def test_migrasi_refund_ditolak_dengan_pesanan_saja(tmp_path, capsys):
    path = tmp_path / "admin-control.db"
    admin_store.siapkan(path, sekarang=1)
    schema_pesanan.migrasikan(path)
    sebelum = _dump(path)
    assert rm.main(["--database", str(path)]) == 2
    assert "Traceback" not in capsys.readouterr().err
    assert _dump(path) == sebelum


def test_migrasi_refund_lulus_di_atas_pesanan_dan_transfer(tmp_path, capsys):
    path = siapkan_db_transfer(tmp_path)
    assert rm.main(["--database", str(path)]) == 0
    assert "Migrasi alasan refund selesai dan tervalidasi." in capsys.readouterr().out
    with sqlite3.connect(path) as kon:
        assert schema_refund.validasi(kon) is True


def test_migrasi_refund_idempoten(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    assert rm.main(["--database", str(path)]) == 0
    sesudah_pertama = _dump(path)
    assert rm.main(["--database", str(path)]) == 0
    assert _dump(path) == sesudah_pertama


def test_migrasi_refund_struktur_parsial_ditolak_tanpa_mengubah(tmp_path, capsys):
    path = siapkan_db_transfer(tmp_path)
    rm.migrasikan(path)
    _ubah(path, "DROP TRIGGER refund_alasan_tolak_update")
    sebelum = _dump(path)
    assert rm.main(["--database", str(path)]) == 2
    assert "Traceback" not in capsys.readouterr().err
    assert _dump(path) == sebelum


def test_migrasi_refund_database_hilang_ditolak(tmp_path, capsys):
    assert rm.main(["--database", str(tmp_path / "tidak-ada.db")]) == 2
    assert "Traceback" not in capsys.readouterr().err


def test_nama_berkas_refund_migrasi_aman_dari_fingerprint_kontrak():
    nama = rm.__file__.rsplit("/", 1)[-1]
    assert not any(kata in nama for kata in ("migrat", "schema", "database", "store"))


# --- backup: deteksi dan migrasi --------------------------------------------------------

def test_deteksi_refund_tanpa_ledger_ditolak(tmp_path):
    path = tmp_path / "admin-control.db"
    admin_store.siapkan(path, sekarang=1)
    with sqlite3.connect(path) as kon:
        kon.executescript(schema_refund.DDL)
        with pytest.raises(ValueError, match="ledger pesanan"):
            admin_backup_pesanan.deteksi_refund(kon)


def test_deteksi_dan_migrasi_refund_di_atas_pesanan_dan_transfer(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    with sqlite3.connect(path) as kon:
        assert admin_backup_pesanan.deteksi_refund(kon) is False
    admin_backup_pesanan.migrasikan_refund(path)
    with sqlite3.connect(path) as kon:
        assert admin_backup_pesanan.deteksi_refund(kon) is True


def test_migrasikan_refund_tanpa_ledger_ditolak_dan_tidak_mengubah(tmp_path):
    path = tmp_path / "admin-control.db"
    admin_store.siapkan(path, sekarang=1)
    sebelum = _dump(path)
    with pytest.raises(admin_store.StoreBelumSiap):
        admin_backup_pesanan.migrasikan_refund(path)
    assert _dump(path) == sebelum


# --- probe deploy (scripts/deploy.py) -----------------------------------------------------

def test_probe_skema_memuat_blok_refund_setelah_tagihan_sebelum_penanda():
    deploy = _deployer()
    skrip = deploy.PROBE_SKEMA
    assert deploy.PROBE_REFUND_SKEMA in skrip
    assert "GLOB 'refund_*'" in deploy.PROBE_REFUND_SKEMA
    assert "/app/schema_refund.py" in deploy.PROBE_REFUND_SKEMA
    assert "'schema_refund_parsial'" in deploy.PROBE_REFUND_SKEMA
    assert skrip.index("schema_tagihan_catatan.validasi") < skrip.index("schema_refund.validasi")
    assert skrip.index("schema_refund.validasi") < skrip.index("print('OSN_SCHEMA_ADMIN9_AI2_OK')")


def test_probe_image_memuat_blok_refund_setelah_purna_dengan_penjaga():
    sumber = _deployer().PROBE_IMAGE
    assert sumber.index("import schema_purna") < sumber.index("import schema_refund") < sumber.index("import schema_kelas")
    potongan = sumber[sumber.index("import schema_refund"):sumber.index("import schema_kelas")]
    assert "except ImportError" in potongan
    assert "if schema_refund is not None and schema_transfer is not None:" in potongan
    assert "assert not schema_refund.validasi(kon)" in potongan
    assert "for _ in range(2):" in potongan
    assert "assert schema_refund.validasi(kon)" in potongan
    assert "PRAGMA foreign_key_check" in potongan


def _jalankan_probe_refund(tmp_path, sumber_app=SUMBER_MESIN):
    skrip = PREFIKS + _deployer().PROBE_REFUND_SKEMA.replace(
        "/app/", str(sumber_app) + "/").replace("/data/", str(tmp_path) + "/")
    return subprocess.run([sys.executable, "-E", "-B", "-"], input=skrip,
                          cwd=str(SUMBER_MESIN), capture_output=True, text=True,
                          timeout=20, check=False, shell=False)


def test_probe_refund_lulus_tanpa_tabel_dan_tidak_mengubah_db(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    sebelum = _sidik(path)
    hasil = _jalankan_probe_refund(tmp_path)
    assert hasil.returncode == 0, hasil.stderr
    assert _sidik(path) == sebelum


def test_probe_refund_lulus_pada_namespace_utuh(tmp_path):
    path = _db_refund(tmp_path)
    sebelum = _sidik(path)
    hasil = _jalankan_probe_refund(tmp_path)
    assert hasil.returncode == 0, hasil.stderr
    assert _sidik(path) == sebelum


@pytest.mark.parametrize("rusak", [
    "DROP TRIGGER refund_alasan_tolak_update",
    "DROP TRIGGER refund_alasan_wajib_refund",
    "ALTER TABLE refund_alasan ADD COLUMN bocor TEXT",
])
def test_probe_refund_rusak_menggagalkan(tmp_path, rusak):
    path = _db_refund(tmp_path)
    _ubah(path, rusak)
    hasil = _jalankan_probe_refund(tmp_path)
    assert hasil.returncode == 1 and SKEMA_RUSAK in hasil.stderr


def test_probe_refund_transfer_rusak_di_bawah_refund_menggagalkan(tmp_path):
    path = _db_refund(tmp_path)
    with sqlite3.connect(path) as kon:
        trigger = kon.execute(
            "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name GLOB 'transfer_*' LIMIT 1").fetchone()[0]
    _ubah(path, "DROP TRIGGER " + trigger)
    hasil = _jalankan_probe_refund(tmp_path)
    assert hasil.returncode == 1 and "Traceback" in hasil.stderr


def test_image_lama_tanpa_modul_refund_tidak_memeriksa_tabel_refund(tmp_path):
    path = _db_refund(tmp_path)
    _ubah(path, "DROP TRIGGER refund_alasan_tolak_update")
    kosong = tmp_path / "app-lama"
    kosong.mkdir()
    assert _jalankan_probe_refund(tmp_path, kosong).returncode == 0


def test_probe_image_memasang_refund_dua_kali_di_atas_pesanan_transfer(tmp_path):
    sumber = _deployer().PROBE_IMAGE
    skrip = ("import sys\nsys.path.insert(0, " + repr(str(SUMBER_MESIN)) + ")\n"
             + sumber.replace("/data/", str(tmp_path) + "/"))
    hasil = subprocess.run([sys.executable, "-E", "-B", "-"], input=skrip, cwd=str(tmp_path),
                           capture_output=True, text=True, timeout=60, check=False, shell=False)
    assert hasil.returncode == 0, hasil.stderr
    assert hasil.stdout.strip() == "OSN_IMAGE_ADMIN9_AI2_OK"
    with admin_store.buka_baca(tmp_path / "admin-control.db") as kon:
        assert schema_refund.validasi(kon) is True


# --- rehearsal backup (target_refund) -----------------------------------------------------

def _pasang_ledger(admin):
    schema_pesanan.migrasikan(admin)
    schema_transfer.migrasikan(admin)


def _bundle(tmp_path, *, ledger=False, refund=False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    bundle = _buat_bundle(tmp_path)
    admin = bundle / "admin-control.db"
    if ledger or refund:
        _pasang_ledger(admin)
    if refund:
        schema_refund.migrasikan(admin)
    (bundle / "manifest.json").unlink()
    admin_backup.buat_manifest(bundle, bundle_id="backup-sintetis-refund", cutoff=501)
    return bundle


def _ulang_manifest(bundle, bundle_id, cutoff):
    (bundle / "manifest.json").unlink()
    admin_backup.buat_manifest(bundle, bundle_id=bundle_id, cutoff=cutoff)


def test_validasi_bundle_tanpa_refund_false(tmp_path):
    assert admin_backup.validasi_bundle(_buat_bundle(tmp_path)).skema_refund is False


def test_bundle_dengan_refund_lolos_validasi_dan_rehearsal_mempertahankan(tmp_path):
    bundle = _bundle(tmp_path, refund=True)
    ringkasan = admin_backup.validasi_bundle(bundle)
    assert ringkasan.skema_refund is True
    assert ringkasan.skema_pesanan_transfer[0] is True and ringkasan.skema_pesanan_transfer[1] is True
    assert admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2).skema_refund is True


def test_rehearsal_target_refund_hanya_turunan_dan_menyeret_pesanan_dan_transfer(tmp_path):
    bundle = _buat_bundle(tmp_path)
    akhir = admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2, target_refund=True)
    assert akhir.skema_refund is True
    assert akhir.skema_pesanan_transfer[0] is True and akhir.skema_pesanan_transfer[1] is True
    sebelum = admin_backup.validasi_bundle(bundle)
    assert sebelum.skema_refund is False
    assert sebelum.skema_pesanan_transfer == (False, False, False, False)


def test_rehearsal_target_refund_di_atas_pesanan_transfer_yang_ada(tmp_path):
    bundle = _bundle(tmp_path, ledger=True)
    akhir = admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2, target_refund=True)
    assert akhir.skema_refund is True
    assert admin_backup.validasi_bundle(bundle).skema_refund is False


def test_rehearsal_refund_tidak_boleh_turun_dan_target_salah(tmp_path):
    bundle = _bundle(tmp_path / "a", refund=True)
    with pytest.raises(admin_backup.BackupTidakSah, match="refund"):
        admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2, target_refund=False)
    kosong = _bundle(tmp_path / "b", ledger=True)
    with pytest.raises(admin_backup.BackupTidakSah, match="refund"):
        admin_backup.rehearsal_bundle(kosong, migrator_ai=_buat_ai_v2, target_refund="ya")


def test_rehearsal_target_refund_tanpa_transfer_ditolak(tmp_path):
    bundle = _buat_bundle(tmp_path)
    with pytest.raises(admin_backup.BackupTidakSah, match="refund"):
        admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2,
                                      target_refund=True, target_transfer=False)


@pytest.mark.parametrize("rusak", [
    "DROP TRIGGER refund_alasan_tolak_update",
    "ALTER TABLE refund_alasan ADD COLUMN bocor TEXT",
])
def test_bundle_refund_parsial_ditolak_validasi_dan_rehearsal(tmp_path, rusak):
    bundle = _bundle(tmp_path, refund=True)
    _ubah(bundle / "admin-control.db", rusak)
    _ulang_manifest(bundle, "backup-sintetis-refund-rusak", 503)
    with pytest.raises(admin_backup.BackupTidakSah):
        admin_backup.validasi_bundle(bundle)
    with pytest.raises(admin_backup.BackupTidakSah):
        admin_backup.rehearsal_bundle(bundle, migrator_ai=_buat_ai_v2)


# --- kontrak rilis dan rollback -----------------------------------------------------------

def test_kontrak_memasukkan_schema_refund_lewat_glob(tmp_path):
    """schema_refund.py masuk sidik lewat glob 'schema' (tanpa nama eksplisit): mengubah isinya mengubah sidik."""
    for berkas in (AKAR / "mesin").glob("*.py"):
        (tmp_path / berkas.name).write_bytes(berkas.read_bytes())
    asli = _fingerprint(tmp_path)
    sumber = tmp_path / "schema_refund.py"
    sumber.write_text(sumber.read_text(encoding="utf-8") + "\n_PENANDA_KONTRAK = 1\n", encoding="utf-8")
    assert _fingerprint(tmp_path) != asli


def test_rollback_validator_image_lama_tetap_lulus_dengan_refund_terpasang(tmp_path):
    path = siapkan_db_transfer(tmp_path)
    schema_purna.migrasikan(path)
    schema_refund.migrasikan(path)
    with admin_store.buka_baca(path) as kon:
        assert schema_pesanan.validasi(kon) is True
        assert schema_transfer.validasi(kon) is True
        assert schema_purna.validasi(kon) is True
        assert schema_refund.validasi(kon) is True

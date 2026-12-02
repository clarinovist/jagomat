"""Snapshot dan pemulihan pelengkap DB non-bundle (scripts/pulihkan_bundle.py --buat-pelengkap / --pelengkap).

DB sintetis, docker palsu, tanpa jaringan. Semua berkas di tmp_path; tidak menyentuh data nyata."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sqlite3

import pytest

SKRIP = Path(__file__).resolve().parents[2] / "scripts" / "pulihkan_bundle.py"
spec = importlib.util.spec_from_file_location("pulihkan_bundle_pelengkap", SKRIP)
pulih = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pulih)

EKSTRA = ("jadwal-private.db", "guru-a.db", "sakelar.db", "lomba-contoh.db")
ISI_LIVE = "ISI-LIVE-SINTETIS-5521"
ISI_BARU = "ISI-SETELAH-SNAPSHOT-8830"
STEMPEL = lambda: 1_700_000_000  # noqa: E731  (jam tetap supaya nama arsip sama antar-mode)


def _sha(jalur):
    return hashlib.sha256(Path(jalur).read_bytes()).hexdigest()


def _db(jalur, isi, *, fk_rusak=False):
    kon = sqlite3.connect(jalur)
    kon.execute("PRAGMA journal_mode=DELETE")
    kon.execute("CREATE TABLE induk(id INTEGER PRIMARY KEY)")
    kon.execute("CREATE TABLE anak(id INTEGER PRIMARY KEY, teks TEXT, induk_id INTEGER REFERENCES induk(id))")
    kon.execute("INSERT INTO induk VALUES (1)")
    kon.execute("INSERT INTO anak VALUES (1, ?, ?)", (isi, 99 if fk_rusak else 1))
    kon.commit()
    kon.close()
    Path(jalur).chmod(0o600)


def _teks(jalur):
    with sqlite3.connect(Path(jalur).as_uri() + "?mode=ro&immutable=1", uri=True) as kon:
        return kon.execute("SELECT teks FROM anak").fetchone()[0]


def _runner(state=(0, "exited|false", "")):
    def jalankan(argv):
        if argv[:3] == ["docker", "inspect", "--format"]:
            return state
        if argv[:3] == ["docker", "ps", "-q"]:
            return (0, "", "")
        raise AssertionError(argv)
    return jalankan


def _runner_hidup_setelah_cek_pertama():
    hitung = {"n": 0}

    def jalankan(argv):
        if argv[:3] == ["docker", "inspect", "--format"]:
            hitung["n"] += 1
            return (0, "exited|false", "") if hitung["n"] == 1 else (0, "running|true", "")
        if argv[:3] == ["docker", "ps", "-q"]:
            return (0, "", "")
        raise AssertionError(argv)
    return jalankan


@pytest.fixture
def dunia(tmp_path):
    root = tmp_path / "kit"
    root.mkdir(mode=0o700)
    data = tmp_path / "data"
    data.mkdir(mode=0o700)
    for nama in (*pulih.BERKAS_DB, *EKSTRA):
        _db(data / nama, ISI_LIVE + nama)
    (data / "sandi.json").write_text("{}", encoding="utf-8")
    (data / "sandi.json").chmod(0o600)
    return root, data


def _foto(data):
    return {p.name: (p.read_bytes(), p.stat().st_mode) for p in sorted(data.iterdir())}


def _buat(root, data, *, terapkan, runner=None):
    keluar = []
    kode = pulih.buat_pelengkap(root, data, "osn-mesin", terapkan, runner=runner or _runner(), lapor=keluar.append)
    return kode, "\n".join(keluar)


def _pulih(root, data, *, terapkan, runner=None):
    keluar = []
    kode = pulih.pulihkan(root, data, "osn-mesin", terapkan, runner=runner or _runner(), lapor=keluar.append,
                          sekarang=STEMPEL, pelengkap=True)
    return kode, "\n".join(keluar)


def _manifest(root):
    return json.loads((root / "pelengkap" / "manifest.json").read_text())


def _tulis_manifest(root, isi):
    (root / "pelengkap" / "manifest.json").write_text(json.dumps(isi))


def _dengan_snapshot(dunia):
    root, data = dunia
    assert _buat(root, data, terapkan=True)[0] == 0
    return root, data


def test_dry_run_membuat_daftar_db_non_bundle_tanpa_menulis_apa_pun(dunia):
    root, data = dunia
    sebelum = _foto(data)
    kode, log = _buat(root, data, terapkan=False)
    assert kode == 0 and "DRY-RUN" in log and f"db_non_bundle={len(EKSTRA)}" in log
    for nama in EKSTRA:
        assert nama in log
    for nama in pulih.BERKAS:
        assert nama not in log
    assert _foto(data) == sebelum and not (root / "pelengkap").exists()


def test_terapkan_menyalin_semua_db_non_bundle_dan_manifest_cocok(dunia):
    root, data = dunia
    sebelum = _foto(data)
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 0 and "SELESAI" in log
    folder = root / "pelengkap"
    manifest = _manifest(root)
    assert set(manifest) == {"snapshot_id", "cutoff", "files"} and set(manifest["files"]) == set(EKSTRA)
    assert sorted(p.name for p in folder.iterdir()) == sorted((*EKSTRA, "manifest.json"))
    for nama in EKSTRA:
        assert manifest["files"][nama] == _sha(folder / nama) and _teks(folder / nama) == ISI_LIVE + nama
        assert (folder / nama).stat().st_mode & 0o777 == 0o600
    assert folder.stat().st_mode & 0o777 == 0o700
    assert _foto(data) == sebelum, "data live tidak boleh berubah"
    assert ISI_LIVE not in log


def test_snapshot_membaca_baris_yang_masih_di_wal(dunia):
    root, data = dunia
    sumber = data.parent / "sumber-wal.db"
    kon = sqlite3.connect(sumber)
    kon.execute("PRAGMA journal_mode=WAL")
    kon.execute("PRAGMA wal_autocheckpoint=0")
    kon.execute("CREATE TABLE induk(id INTEGER PRIMARY KEY)")
    kon.execute("CREATE TABLE anak(id INTEGER PRIMARY KEY, teks TEXT, induk_id INTEGER REFERENCES induk(id))")
    kon.execute("INSERT INTO induk VALUES (1)")
    kon.execute("INSERT INTO anak VALUES (1, 'HANYA-DI-WAL', 1)")
    kon.commit()
    for ekor in ("", "-wal", "-shm"):
        shutil.copy2(str(sumber) + ekor, str(data / "wal-saja.db") + ekor)
    kon.close()
    assert (data / "wal-saja.db-wal").stat().st_size > 0
    assert _buat(root, data, terapkan=True)[0] == 0
    assert _teks(root / "pelengkap" / "wal-saja.db") == "HANYA-DI-WAL"


def test_kontainer_hidup_ditolak_saat_dry_run_dan_terapkan(dunia):
    root, data = dunia
    for terapkan in (False, True):
        kode, log = _buat(root, data, terapkan=terapkan, runner=_runner((0, "running|true", "")))
        assert kode == 1 and "DITOLAK" in log and not (root / "pelengkap").exists()


def test_kontainer_yang_hidup_di_tengah_proses_menggagalkan_dan_membuang_folder(dunia):
    root, data = dunia
    kode, log = _buat(root, data, terapkan=True, runner=_runner_hidup_setelah_cek_pertama())
    assert kode == 1 and "DITOLAK alasan=kontainer_belum_berhenti" in log and not (root / "pelengkap").exists()


def test_folder_pelengkap_yang_sudah_ada_tidak_ditimpa(dunia):
    root, data = dunia
    (root / "pelengkap").mkdir()
    (root / "pelengkap" / "milik-lama.txt").write_text("lama")
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 1 and "pelengkap_sudah_ada" in log and "Pindahkan" in log
    assert [p.name for p in (root / "pelengkap").iterdir()] == ["milik-lama.txt"]


def test_db_symlink_di_data_ditolak_dan_tidak_diikuti(dunia, tmp_path):
    root, data = dunia
    luar = tmp_path / "luar.db"
    _db(luar, "RAHASIA-LUAR")
    (data / "tautan.db").symlink_to(luar)
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 1 and "db_tautan.db" in log and not (root / "pelengkap").exists()


@pytest.mark.parametrize("nama", ["ada spasi.db", "-mulai-strip.db", "a" * 120 + ".db"])
def test_nama_db_tidak_didukung_ditolak(dunia, nama):
    root, data = dunia
    _db(data / nama, "x")
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 1 and "nama_db_tidak_didukung" in log and not (root / "pelengkap").exists()


def test_journal_panas_di_db_non_bundle_ditolak(dunia):
    root, data = dunia
    (data / "guru-a.db-journal").write_bytes(b"terputus")
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 1 and "journal_panas_guru-a.db" in log and not (root / "pelengkap").exists()


def test_db_sumber_rusak_membuang_folder_dan_tidak_menyentuh_data(dunia):
    root, data = dunia
    (data / "sakelar.db").write_bytes(b"bukan sqlite" * 50)
    sebelum = _foto(data)
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 2 and "GAGAL" in log and not (root / "pelengkap").exists() and _foto(data) == sebelum


def test_pelanggaran_foreign_key_di_sumber_ditolak_dan_folder_dibuang(dunia):
    root, data = dunia
    (data / "lomba-contoh.db").unlink()
    _db(data / "lomba-contoh.db", "x", fk_rusak=True)
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 1 and not (root / "pelengkap").exists()


def test_hash_salinan_yang_tidak_cocok_membatalkan_snapshot(dunia, monkeypatch):
    root, data = dunia
    monkeypatch.setattr(pulih, "_salin_konsisten", lambda sumber, tujuan: (shutil.copyfile(sumber, tujuan), "0" * 64)[1])
    kode, log = _buat(root, data, terapkan=True)
    assert kode == 1 and "hash_tidak_cocok" in log and not (root / "pelengkap").exists()


def test_tanpa_db_non_bundle_snapshot_kosong_dan_sah(tmp_path):
    root = tmp_path / "kit"
    root.mkdir()
    data = tmp_path / "data"
    data.mkdir()
    _db(data / "latihan.db", "x")
    assert _buat(root, data, terapkan=True)[0] == 0
    assert _manifest(root)["files"] == {}


# ---- restore pelengkap ----

def _ubah_live(data):
    for nama in EKSTRA:
        (data / nama).unlink()
        _db(data / nama, ISI_BARU + nama)


def test_dry_run_restore_memverifikasi_tanpa_menulis(dunia):
    root, data = _dengan_snapshot(dunia)
    _ubah_live(data)
    sebelum = _foto(data)
    kode, log = _pulih(root, data, terapkan=False)
    assert kode == 0 and "DRY-RUN" in log and f"snapshot_id={_manifest(root)['snapshot_id']}" in log
    assert _foto(data) == sebelum and not list(root.glob("pra-pulih-*"))


def test_terapkan_memulihkan_isi_snapshot_mengarsipkan_live_dan_tidak_menyentuh_bundle(dunia):
    root, data = _dengan_snapshot(dunia)
    bundle_sebelum = {n: (data / n).read_bytes() for n in pulih.BERKAS}
    _ubah_live(data)
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 0 and "SELESAI" in log
    for nama in EKSTRA:
        assert _teks(data / nama) == ISI_LIVE + nama
    assert {n: (data / n).read_bytes() for n in pulih.BERKAS} == bundle_sebelum
    arsip = root / "pra-pulih-pelengkap-20231114T221320"
    assert sorted(p.name for p in arsip.iterdir()) == sorted(EKSTRA)
    assert _teks(arsip / "guru-a.db") == ISI_BARU + "guru-a.db"
    assert ISI_LIVE not in log and ISI_BARU not in log


def test_restore_pelengkap_dan_bundle_dengan_jam_sama_tidak_bertabrakan_arsip(dunia):
    root, data = _dengan_snapshot(dunia)
    bundle = root / "bundle"
    bundle.mkdir()
    for nama in pulih.BERKAS_DB:
        shutil.copy2(data / nama, bundle / nama)
    shutil.copy2(data / "sandi.json", bundle / "sandi.json")
    (root / "backup.json").write_text(json.dumps({"bundle_id": "b", "cutoff": 1,
                                                  "files": {n: _sha(bundle / n) for n in pulih.BERKAS}}))
    keluar = []
    assert pulih.pulihkan(root, data, "osn-mesin", True, runner=_runner(), lapor=keluar.append, sekarang=STEMPEL) == 0
    assert _pulih(root, data, terapkan=True)[0] == 0
    assert (root / "pra-pulih-20231114T221320").is_dir() and (root / "pra-pulih-pelengkap-20231114T221320").is_dir()


def test_restore_memulihkan_db_yang_hilang_dan_melaporkan_db_live_tidak_tercakup(dunia):
    root, data = _dengan_snapshot(dunia)
    (data / "guru-a.db").unlink()
    _db(data / "dibuat-setelah-snapshot.db", "x")
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 0 and _teks(data / "guru-a.db") == ISI_LIVE + "guru-a.db"
    assert "db_live_tidak_tercakup=1 dibuat-setelah-snapshot.db" in log
    assert (data / "guru-a.db").stat().st_uid == os.getuid()


def test_restore_idempoten_diulang_hasil_sama(dunia):
    root, data = _dengan_snapshot(dunia)
    _ubah_live(data)
    assert _pulih(root, data, terapkan=True)[0] == 0
    (root / "pra-pulih-pelengkap-20231114T221320").rename(root / "arsip-ke-1")
    assert _pulih(root, data, terapkan=True)[0] == 0
    for nama in EKSTRA:
        assert _teks(data / nama) == ISI_LIVE + nama


def test_hash_snapshot_berubah_menolak_semua_tanpa_menimpa_apa_pun(dunia):
    root, data = _dengan_snapshot(dunia)
    _ubah_live(data)
    sebelum = _foto(data)
    (root / "pelengkap" / "sakelar.db").unlink()
    _db(root / "pelengkap" / "sakelar.db", "disusupi")  # integritas lolos, hash tidak
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 1 and "hash_tidak_cocok_sakelar.db" in log
    assert _foto(data) == sebelum and not list(root.glob("pra-pulih-*"))


def test_integrity_snapshot_gagal_ditolak_walau_hash_cocok(dunia):
    root, data = _dengan_snapshot(dunia)
    (root / "pelengkap" / "sakelar.db").write_bytes(b"bukan sqlite" * 40)
    manifest = _manifest(root)
    manifest["files"]["sakelar.db"] = _sha(root / "pelengkap" / "sakelar.db")
    _tulis_manifest(root, manifest)
    sebelum = _foto(data)
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 1 and _foto(data) == sebelum


def test_pelanggaran_foreign_key_di_snapshot_ditolak_walau_hash_cocok(dunia):
    root, data = _dengan_snapshot(dunia)
    (root / "pelengkap" / "sakelar.db").unlink()
    _db(root / "pelengkap" / "sakelar.db", "x", fk_rusak=True)
    manifest = _manifest(root)
    manifest["files"]["sakelar.db"] = _sha(root / "pelengkap" / "sakelar.db")
    _tulis_manifest(root, manifest)
    sebelum = _foto(data)
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 1 and "sqlite_fk_gagal" in log and _foto(data) == sebelum


def test_manifest_path_traversal_dengan_berkas_dan_hash_sah_tetap_ditolak(dunia):
    root, data = _dengan_snapshot(dunia)
    _db(root / "luar.db", "DI-LUAR-FOLDER-PELENGKAP")
    manifest = _manifest(root)
    manifest["files"]["../luar.db"] = _sha(root / "luar.db")
    _tulis_manifest(root, manifest)
    sebelum = _foto(data)
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 1 and "manifest_pelengkap_berkas_tidak_sah" in log
    assert _foto(data) == sebelum and not (data.parent / "luar.db").exists()


@pytest.mark.parametrize("nama", ["latihan.db", "riset-konsumen.db", "../luar.db", "sub/dir.db", "ada spasi.db", "sandi.json", ""])
def test_manifest_dengan_nama_berkas_berbahaya_ditolak(dunia, nama):
    root, data = _dengan_snapshot(dunia)
    manifest = _manifest(root)
    manifest["files"][nama] = "a" * 64
    _tulis_manifest(root, manifest)
    sebelum = _foto(data)
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 1 and "manifest_pelengkap_berkas_tidak_sah" in log and _foto(data) == sebelum


@pytest.mark.parametrize("ubah", [lambda m: m.pop("cutoff"), lambda m: m.update(extra=1), lambda m: m.update(files=[])])
def test_manifest_kunci_tidak_sah_ditolak(dunia, ubah):
    root, data = _dengan_snapshot(dunia)
    manifest = _manifest(root)
    ubah(manifest)
    _tulis_manifest(root, manifest)
    assert _pulih(root, data, terapkan=True)[0] == 1


def test_manifest_atau_folder_hilang_ditolak(dunia):
    root, data = dunia
    assert _pulih(root, data, terapkan=True)[0] == 1
    (root / "pelengkap").mkdir()
    assert _pulih(root, data, terapkan=True)[0] == 1


def test_kontainer_hidup_menolak_restore_tanpa_menulis(dunia):
    root, data = _dengan_snapshot(dunia)
    _ubah_live(data)
    sebelum = _foto(data)
    kode, _ = _pulih(root, data, terapkan=True, runner=_runner((0, "running|true", "")))
    assert kode == 1 and _foto(data) == sebelum and not list(root.glob("pra-pulih-*"))


def test_journal_panas_di_target_pelengkap_menolak_restore(dunia):
    root, data = _dengan_snapshot(dunia)
    (data / "sakelar.db-journal").write_bytes(b"x")
    sebelum = _foto(data)
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 1 and "journal_panas_sakelar.db" in log and _foto(data) == sebelum


def test_tmp_yatim_hanya_untuk_himpunan_pelengkap_yang_dibersihkan(dunia):
    root, data = _dengan_snapshot(dunia)
    yatim = data / ".guru-a.db.pulih-0123456789abcdef"
    yatim.write_bytes(b"sisa")
    milik_bundle = data / ".latihan.db.pulih-0123456789abcdef"
    milik_bundle.write_bytes(b"sisa-bundle")
    assert _pulih(root, data, terapkan=True)[0] == 0
    assert not yatim.exists() and milik_bundle.exists()


def test_roundtrip_buat_ubah_pulihkan_sama_dengan_aslinya(dunia):
    root, data = dunia
    asli = {n: _teks(data / n) for n in EKSTRA}
    assert _buat(root, data, terapkan=True)[0] == 0
    _ubah_live(data)
    assert _pulih(root, data, terapkan=True)[0] == 0
    assert {n: _teks(data / n) for n in EKSTRA} == asli


def test_cli_mode_buat_dan_pulih_dan_saling_eksklusif(dunia, capsys):
    root, data = dunia
    dasar = ["--root", str(root), "--data", str(data)]
    assert pulih.main([*dasar, "--buat-pelengkap", "--terapkan"], runner=_runner()) == 0
    assert (root / "pelengkap" / "manifest.json").exists()
    _ubah_live(data)
    assert pulih.main([*dasar, "--pelengkap", "--terapkan"], runner=_runner()) == 0
    assert _teks(data / "guru-a.db") == ISI_LIVE + "guru-a.db"
    with pytest.raises(SystemExit):
        pulih.main([*dasar, "--pelengkap", "--buat-pelengkap"], runner=_runner())


def test_hanya_memulihkan_db_terpilih_dan_tidak_menyentuh_yang_lain(dunia):
    root, data = _dengan_snapshot(dunia)
    _ubah_live(data)
    lain = {n: _foto(data)[n] for n in ("jadwal-private.db", "lomba-contoh.db")}
    keluar = []
    kode = pulih.pulihkan(root, data, "osn-mesin", True, runner=_runner(), lapor=keluar.append, sekarang=STEMPEL,
                          pelengkap=True, hanya=("guru-a.db", "sakelar.db"))
    log = "\n".join(keluar)
    assert kode == 0 and "berkas=2" in log
    assert _teks(data / "guru-a.db") == ISI_LIVE + "guru-a.db" and _teks(data / "sakelar.db") == ISI_LIVE + "sakelar.db"
    assert {n: _foto(data)[n] for n in lain} == lain
    assert sorted(p.name for p in (root / "pra-pulih-pelengkap-20231114T221320").iterdir()) == ["guru-a.db", "sakelar.db"]


def test_hanya_dengan_nama_yang_tidak_ada_di_snapshot_ditolak_tanpa_efek(dunia):
    root, data = _dengan_snapshot(dunia)
    _ubah_live(data)
    sebelum = _foto(data)
    keluar = []
    kode = pulih.pulihkan(root, data, "osn-mesin", True, runner=_runner(), lapor=keluar.append, sekarang=STEMPEL,
                          pelengkap=True, hanya=("guru-a.db", "tidak-ada.db"))
    assert kode == 1 and "hanya_tidak_ada_di_snapshot_tidak-ada.db" in "\n".join(keluar)
    assert _foto(data) == sebelum and not list(root.glob("pra-pulih-*"))


def test_hanya_memverifikasi_hanya_berkas_terpilih(dunia):
    root, data = _dengan_snapshot(dunia)
    (root / "pelengkap" / "lomba-contoh.db").write_bytes(b"rusak")  # tidak dipilih: tidak menghalangi rollback yang lain
    keluar = []
    kode = pulih.pulihkan(root, data, "osn-mesin", True, runner=_runner(), lapor=keluar.append, sekarang=STEMPEL,
                          pelengkap=True, hanya=("guru-a.db",))
    assert kode == 0


@pytest.mark.parametrize("argumen", [["--hanya", "guru-a.db"], ["--pelengkap", "--hanya", "../x.db"],
                                     ["--pelengkap", "--hanya", "latihan.db"], ["--pelengkap", "--hanya", ""],
                                     ["--buat-pelengkap", "--hanya", "guru-a.db"]])
def test_cli_hanya_ditolak_bila_tidak_sah(dunia, argumen):
    root, data = dunia
    with pytest.raises(SystemExit):
        pulih.main(["--root", str(root), "--data", str(data), *argumen], runner=_runner())


def test_cli_hanya_memulihkan_subset(dunia):
    root, data = _dengan_snapshot(dunia)
    _ubah_live(data)
    dasar = ["--root", str(root), "--data", str(data)]
    assert pulih.main([*dasar, "--pelengkap", "--hanya", "sakelar.db, guru-a.db", "--terapkan"], runner=_runner()) == 0
    assert _teks(data / "sakelar.db") == ISI_LIVE + "sakelar.db"
    assert _teks(data / "jadwal-private.db") == ISI_BARU + "jadwal-private.db"


def test_riset_konsumen_db_tidak_ikut_snapshot_dan_dilaporkan_tidak_tercakup(dunia):
    root, data = dunia
    _db(data / "riset-konsumen.db", "RAHASIA-RISET")
    kode, log = _buat(root, data, terapkan=False)
    assert kode == 0 and "riset-konsumen.db" not in log
    assert _buat(root, data, terapkan=True)[0] == 0
    assert "riset-konsumen.db" not in _manifest(root)["files"] and not (root / "pelengkap" / "riset-konsumen.db").exists()
    _ubah_live(data)
    kode, log = _pulih(root, data, terapkan=True)
    assert kode == 0 and "db_live_tidak_tercakup=1 riset-konsumen.db" in log
    assert _teks(data / "riset-konsumen.db") == "RAHASIA-RISET"


@pytest.mark.parametrize("hanya", ["riset-konsumen.db", "guru-a.db,riset-konsumen.db"])
def test_cli_hanya_menolak_riset_konsumen(dunia, hanya):
    root, data = dunia
    with pytest.raises(SystemExit):
        pulih.main(["--root", str(root), "--data", str(data), "--pelengkap", "--hanya", hanya], runner=_runner())

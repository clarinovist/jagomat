"""Pemulihan lima berkas dari bundle admin5 (scripts/pulihkan_bundle.py): DB sintetis, docker palsu, tanpa jaringan."""
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sqlite3

import pytest

SKRIP = Path(__file__).resolve().parents[2] / "scripts" / "pulihkan_bundle.py"
spec = importlib.util.spec_from_file_location("pulihkan_bundle", SKRIP)
pulih = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pulih)

RAHASIA_BUNDLE = "ISI-BUNDLE-SINTETIS-7731"
RAHASIA_LIVE = "ISI-LIVE-SINTETIS-9904"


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


def _db_bundle_wal(jalur, isi):
    """Format bundle produksi: salinan API backup dari DB sumber ber-mode WAL (seperti hold_backup di kit rilis)."""
    sumber = jalur.with_name("src-" + jalur.name)
    kon = sqlite3.connect(sumber)
    kon.execute("PRAGMA journal_mode=WAL")
    kon.execute("CREATE TABLE induk(id INTEGER PRIMARY KEY)")
    kon.execute("CREATE TABLE anak(id INTEGER PRIMARY KEY, teks TEXT, induk_id INTEGER REFERENCES induk(id))")
    kon.execute("INSERT INTO induk VALUES (1)")
    kon.execute("INSERT INTO anak VALUES (1, ?, 1)", (isi,))
    kon.commit()  # baris masih di -wal: backup() harus membacanya lewat koneksi sumber
    with sqlite3.connect(jalur) as dst:
        kon.backup(dst)
    dst.close()
    kon.close()
    for ekor in ("", "-wal", "-shm"):
        Path(str(sumber) + ekor).unlink(missing_ok=True)


def _runner(state=(0, "exited|false", ""), ps="", mounts="[]"):
    def jalankan(argv):
        if argv[:3] == ["docker", "inspect", "--format"]:
            return state
        if argv[:3] == ["docker", "ps", "-q"]:
            return (0, ps, "")
        if argv[:2] == ["docker", "inspect"]:
            return (0, mounts, "")
        raise AssertionError(argv)
    return jalankan


@pytest.fixture
def dunia(tmp_path):
    root = tmp_path / "kit"
    bundle = root / "bundle"
    bundle.mkdir(parents=True, mode=0o700)
    data = tmp_path / "data"
    data.mkdir(mode=0o700)
    for nama in pulih.BERKAS_DB:
        _db_bundle_wal(bundle / nama, RAHASIA_BUNDLE + nama)
        _db(data / nama, RAHASIA_LIVE + nama)
        (data / nama).chmod(0o600)
    (bundle / "sandi.json").write_text(json.dumps({"akun": [RAHASIA_BUNDLE]}), encoding="utf-8")
    (data / "sandi.json").write_text(json.dumps({"akun": [RAHASIA_LIVE]}), encoding="utf-8")
    (data / "sandi.json").chmod(0o600)
    (data / "latihan.db-wal").write_bytes(b"wal-basi")
    (data / "latihan.db-shm").write_bytes(b"shm-basi")
    _tulis_backup(root)
    return root, data


def _tulis_backup(root):
    hashes = {n: _sha(root / "bundle" / n) for n in pulih.BERKAS}
    (root / "backup.json").write_text(json.dumps({"bundle_id": "kit-sintetis", "cutoff": 1, "files": hashes}))


def _jalan(root, data, *, terapkan, runner=None, kontainer="osn-mesin"):
    keluar = []
    kode = pulih.pulihkan(root, data, kontainer, terapkan, runner=runner or _runner(), lapor=keluar.append)
    return kode, "\n".join(keluar)


def _foto(data):
    return {p.name: (p.read_bytes(), p.stat().st_mode) for p in sorted(data.iterdir())}


def _tidak_ada_efek(root, data, sebelum):
    assert _foto(data) == sebelum
    assert not list(root.glob("pra-pulih-*"))
    assert not [p for p in data.iterdir() if ".pulih-" in p.name]


def test_bundle_fixture_berformat_wal_seperti_produksi_dan_terbaca_isinya(dunia):
    root, _ = dunia
    for nama in pulih.BERKAS_DB:
        header = (root / "bundle" / nama).read_bytes()[:20]
        assert header[18:20] == b"\x02\x02", "fixture harus meniru bundle ber-header WAL dari API backup"
        with sqlite3.connect((root / "bundle" / nama).as_uri() + "?mode=ro&immutable=1", uri=True) as kon:
            assert kon.execute("SELECT teks FROM anak").fetchone() == (RAHASIA_BUNDLE + nama,)


def test_terapkan_tidak_membuat_berkas_kunci_yang_belum_ada(dunia):
    root, data = dunia
    assert not (data / ".sandi.json.lock").exists()
    assert _jalan(root, data, terapkan=True)[0] == 0
    assert not (data / ".sandi.json.lock").exists()


def test_berkas_kunci_yang_sudah_ada_tidak_diubah_pemilik_mode_maupun_isinya(dunia):
    root, data = dunia
    kunci = data / ".sandi.json.lock"
    kunci.write_bytes(b"")
    kunci.chmod(0o640)
    sebelum = (kunci.stat().st_ino, kunci.stat().st_uid, kunci.stat().st_gid, kunci.stat().st_mode, kunci.read_bytes())
    assert _jalan(root, data, terapkan=True)[0] == 0
    assert (kunci.stat().st_ino, kunci.stat().st_uid, kunci.stat().st_gid, kunci.stat().st_mode, kunci.read_bytes()) == sebelum


@pytest.mark.parametrize("nama", pulih.BERKAS_DB)
def test_journal_panas_di_target_ditolak_fail_closed_dengan_pesan_jelas(dunia, nama):
    root, data = dunia
    (data / (nama + "-journal")).write_bytes(b"journal-terputus-sintetis")
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "journal_panas_" + nama in log and "journal" in log.split("alasan=")[1].split("tidak_ada")[1]
    _tidak_ada_efek(root, data, sebelum)


def test_journal_panas_ditolak_juga_saat_dry_run(dunia):
    root, data = dunia
    (data / "admin-control.db-journal").write_bytes(b"x")
    kode, log = _jalan(root, data, terapkan=False)
    assert kode == 1 and "journal_panas_admin-control.db" in log


def test_tmp_yatim_milik_skrip_dilaporkan_saat_dry_run_dan_dibersihkan_saat_terapkan(dunia):
    root, data = dunia
    yatim = data / ".latihan.db.pulih-0123456789abcdef"
    yatim.write_bytes(b"sisa-sighup")
    bukan_milik = data / ".latihan.db.pulih-bukan-hex"
    bukan_milik.write_bytes(b"jangan-disentuh")
    kode, log = _jalan(root, data, terapkan=False)
    assert kode == 0 and "tmp_yatim=1" in log and yatim.exists()
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 0 and "tmp_yatim_dibersihkan=1" in log
    assert not yatim.exists() and bukan_milik.read_bytes() == b"jangan-disentuh"


def test_tmp_yatim_symlink_tidak_diikuti_atau_dihapus(dunia, tmp_path):
    root, data = dunia
    luar = tmp_path / "luar.txt"
    luar.write_text("tetap")
    tautan = data / ".sandi.json.pulih-0123456789abcdef"
    tautan.symlink_to(luar)
    assert _jalan(root, data, terapkan=True)[0] == 0
    assert tautan.is_symlink() and luar.read_text() == "tetap"


def test_dry_run_bawaan_memverifikasi_tanpa_menulis_apa_pun(dunia):
    root, data = dunia
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=False)
    assert kode == 0 and "DRY-RUN" in log and log.count("status=terverifikasi") == 5
    _tidak_ada_efek(root, data, sebelum)
    assert not (data / ".sandi.json.lock").exists()


def test_cli_tanpa_terapkan_adalah_dry_run(dunia, capsys):
    root, data = dunia
    sebelum = _foto(data)
    assert pulih.main(["--root", str(root), "--data", str(data)], runner=_runner()) == 0
    assert "DRY-RUN" in capsys.readouterr().out
    _tidak_ada_efek(root, data, sebelum)


def test_terapkan_memulihkan_kelima_berkas_dan_membuang_sidecar_wal(dunia):
    root, data = dunia
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 0 and "SELESAI" in log
    for nama in pulih.BERKAS:
        assert _sha(data / nama) == _sha(root / "bundle" / nama)
    assert not (data / "latihan.db-wal").exists() and not (data / "latihan.db-shm").exists()
    assert not [p for p in data.iterdir() if ".pulih-" in p.name]
    with sqlite3.connect(data / "latihan.db") as kon:
        assert kon.execute("PRAGMA integrity_check").fetchall() == [("ok",)]


def test_berkas_live_lama_diarsipkan_sebelum_ditimpa(dunia):
    root, data = dunia
    live_sebelum = {n: (data / n).read_bytes() for n in pulih.BERKAS}
    assert _jalan(root, data, terapkan=True)[0] == 0
    arsip = next(root.glob("pra-pulih-*"))
    assert (arsip.stat().st_mode & 0o777) == 0o700
    for nama, isi in live_sebelum.items():
        assert (arsip / nama).read_bytes() == isi
    assert (arsip / "latihan.db-wal").read_bytes() == b"wal-basi"


def test_sidecar_live_symlink_tidak_diikuti_isi_luar_tidak_masuk_arsip(dunia, tmp_path):
    root, data = dunia
    luar = tmp_path / "rahasia-luar.txt"
    luar.write_text("ISI-DI-LUAR-DATA-5521")
    (data / "latihan.db-wal").unlink()
    (data / "latihan.db-wal").symlink_to(luar)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 0
    for p in next(root.glob("pra-pulih-*")).iterdir():
        assert b"ISI-DI-LUAR-DATA-5521" not in p.read_bytes()
    assert luar.read_text() == "ISI-DI-LUAR-DATA-5521"
    assert not (data / "latihan.db-wal").exists() and not (data / "latihan.db-wal").is_symlink()


def test_pemilik_dan_mode_berkas_live_dipertahankan_dan_target_hilang_dibuat_0600(dunia):
    root, data = dunia
    (data / "admin-control.db").chmod(0o640)
    (data / "pendamping.db").unlink()
    assert _jalan(root, data, terapkan=True)[0] == 0
    assert (data / "admin-control.db").stat().st_mode & 0o777 == 0o640
    assert (data / "pendamping.db").stat().st_mode & 0o777 == 0o600
    assert _sha(data / "pendamping.db") == _sha(root / "bundle" / "pendamping.db")


def test_log_hanya_agregat_tanpa_isi_data(dunia):
    root, data = dunia
    _, log_dry = _jalan(root, data, terapkan=False)
    _, log = _jalan(root, data, terapkan=True)
    for teks in (log_dry, log):
        assert RAHASIA_BUNDLE not in teks and RAHASIA_LIVE not in teks


def test_hash_salah_satu_berkas_menolak_semua_tanpa_menimpa_apa_pun(dunia):
    root, data = dunia
    # berkas ke-5 (terakhir diproses) rusak: berkas 1-4 yang sah pun TIDAK boleh ditimpa.
    isi = (root / "bundle" / "sandi.json").read_bytes()
    (root / "bundle" / "sandi.json").write_bytes(isi.replace(b"BUNDLE", b"BUNDLX"))
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "hash_tidak_cocok_sandi.json" in log
    _tidak_ada_efek(root, data, sebelum)


def test_hash_salah_pada_berkas_sqlite_pertama_menolak(dunia):
    root, data = dunia
    with open(root / "bundle" / "latihan.db", "ab") as f:
        f.write(b"\0")
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "hash_tidak_cocok_latihan.db" in log
    _tidak_ada_efek(root, data, sebelum)


def test_sqlite_rusak_dengan_hash_cocok_ditolak(dunia):
    root, data = dunia
    (root / "bundle" / "ai-control.db").write_bytes(b"bukan-sqlite" * 100)
    _tulis_backup(root)  # hash sengaja dicocokkan: yang diuji adalah integrity, bukan hash
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "sqlite_" in log
    _tidak_ada_efek(root, data, sebelum)


def test_pelanggaran_foreign_key_di_bundle_ditolak(dunia):
    root, data = dunia
    (root / "bundle" / "pendamping.db").unlink()
    _db(root / "bundle" / "pendamping.db", "x", fk_rusak=True)
    _tulis_backup(root)
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "sqlite_fk_gagal" in log
    _tidak_ada_efek(root, data, sebelum)


def test_integrity_check_bukan_ok_ditolak(dunia, monkeypatch):
    root, data = dunia
    asli = sqlite3.connect

    class KonPalsu:
        def __init__(self, kon):
            self._kon = kon

        def execute(self, sql, *a):
            if sql == "PRAGMA integrity_check":
                class H:
                    def fetchall(self):
                        return [("*** in database main ***",)]
                return H()
            return self._kon.execute(sql, *a)

        def close(self):
            self._kon.close()

    monkeypatch.setattr(pulih.sqlite3, "connect", lambda *a, **k: KonPalsu(asli(*a, **k)))
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "sqlite_integrity_gagal" in log
    _tidak_ada_efek(root, data, sebelum)


def test_sandi_json_bukan_objek_atau_rusak_ditolak(dunia):
    root, data = dunia
    (root / "bundle" / "sandi.json").write_text("[1, 2")
    _tulis_backup(root)
    sebelum = _foto(data)
    assert _jalan(root, data, terapkan=True)[0] == 1
    (root / "bundle" / "sandi.json").write_text("[1, 2]")
    _tulis_backup(root)
    assert _jalan(root, data, terapkan=True)[0] == 1
    _tidak_ada_efek(root, data, sebelum)


@pytest.mark.parametrize("ubah", [
    lambda h: {k: v for k, v in h.items() if k != "sandi.json"},
    lambda h: {**h, "lain.db": "a" * 64},
    lambda h: {**h, "sandi.json": "XYZ"},
])
def test_backup_json_tidak_sah_ditolak(dunia, ubah):
    root, data = dunia
    isi = json.loads((root / "backup.json").read_text())
    isi["files"] = ubah(isi["files"])
    (root / "backup.json").write_text(json.dumps(isi))
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "backup_json" in log
    _tidak_ada_efek(root, data, sebelum)


def test_berkas_bundle_symlink_ditolak(dunia, tmp_path):
    root, data = dunia
    asli = root / "bundle" / "latihan.db"
    luar = tmp_path / "luar.db"
    asli.rename(luar)
    asli.symlink_to(luar)
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "bundle_latihan.db_bukan_berkas_biasa" in log
    _tidak_ada_efek(root, data, sebelum)


def test_kontainer_masih_hidup_ditolak_tanpa_menulis(dunia):
    root, data = dunia
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True, runner=_runner(state=(0, "running|true", "")))
    assert kode == 1 and "kontainer_belum_berhenti" in log
    _tidak_ada_efek(root, data, sebelum)


@pytest.mark.parametrize("state", [(0, "restarting|true", ""), (0, "created|false", ""), (0, "", ""),
                                   (1, "", "Cannot connect to the Docker daemon")])
def test_status_kontainer_tidak_pasti_ditolak(dunia, state):
    root, data = dunia
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True, runner=_runner(state=state))
    assert kode == 1 and ("kontainer_belum_berhenti" in log or "status_kontainer_tidak_pasti" in log)
    _tidak_ada_efek(root, data, sebelum)


def test_kontainer_tidak_ada_diterima_karena_tidak_ada_penulis(dunia):
    root, data = dunia
    kode, _ = _jalan(root, data, terapkan=True, runner=_runner(state=(1, "", "Error: No such object: osn-mesin")))
    assert kode == 0


def test_kontainer_tidak_ada_dikenali_pada_pesan_docker_huruf_kecil(dunia):
    # Docker 29 (VPS 3 Des 2026) menulis "Error: no such object: <nama>"; dulu ditolak sebagai status tidak pasti.
    root, data = dunia
    kode, _ = _jalan(root, data, terapkan=True, runner=_runner(state=(1, "", "Error: no such object: osn-mesin")))
    assert kode == 0


def test_kontainer_lain_yang_memegang_data_ditolak(dunia):
    root, data = dunia
    mounts = json.dumps([{"Mounts": [{"Source": str(data)}]}])
    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True, runner=_runner(ps="abc123\n", mounts=mounts))
    assert kode == 1 and "penulis_lain_aktif" in log
    _tidak_ada_efek(root, data, sebelum)


def test_kontainer_lain_tanpa_mount_data_tidak_menghalangi(dunia):
    root, data = dunia
    mounts = json.dumps([{"Mounts": [{"Source": "/var/lib/lain"}]}])
    assert _jalan(root, data, terapkan=True, runner=_runner(ps="abc123\n", mounts=mounts))[0] == 0


def test_docker_tidak_tersedia_ditolak_fail_closed(dunia):
    root, data = dunia

    def tanpa_docker(argv):
        raise pulih.Ditolak("docker_tidak_tersedia")

    sebelum = _foto(data)
    kode, log = _jalan(root, data, terapkan=True, runner=tanpa_docker)
    assert kode == 1 and "docker_tidak_tersedia" in log
    _tidak_ada_efek(root, data, sebelum)


def test_kunci_sandi_dipegang_penulis_lain_ditolak(dunia):
    root, data = dunia
    with open(data / ".sandi.json.lock", "a+b") as penulis:
        fcntl.flock(penulis, fcntl.LOCK_EX)
        sebelum = _foto(data)
        kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "sandi_terkunci_penulis_lain" in log
    assert not list(root.glob("pra-pulih-*"))
    assert _foto(data) == sebelum


def test_data_tanpa_satu_pun_berkas_acuan_ditolak(dunia):
    root, data = dunia
    for p in list(data.iterdir()):
        p.unlink()
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "tanpa_acuan_pemilik" in log


def test_target_symlink_ditolak(dunia, tmp_path):
    root, data = dunia
    (data / "pendamping.db").unlink()
    (data / "pendamping.db").symlink_to(tmp_path / "entah")
    sebelum = {p.name for p in data.iterdir()}
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 1 and "target_pendamping.db" in log
    assert {p.name for p in data.iterdir()} == sebelum


def test_arsip_pra_pulih_sudah_ada_ditolak_sebelum_menimpa(dunia):
    root, data = dunia
    sekarang = 1796259723
    (root / ("pra-pulih-" + pulih.time.strftime("%Y%m%dT%H%M%S", pulih.time.gmtime(sekarang)))).mkdir()
    sebelum = _foto(data)
    keluar = []
    kode = pulih.pulihkan(root, data, "osn-mesin", True, runner=_runner(), lapor=keluar.append, sekarang=lambda: sekarang)
    assert kode == 1 and "pra_pulih_sudah_ada" in "\n".join(keluar)
    assert _foto(data) == sebelum


def test_gagal_di_tengah_penulisan_berkas_awal_pulih_sisanya_utuh_dan_ulangan_selesai(dunia, monkeypatch):
    root, data = dunia
    live_awal = {n: (data / n).read_bytes() for n in pulih.BERKAS}
    asli = os.replace
    panggilan = []

    def replace_gagal(src, dst):
        panggilan.append(dst)
        if len(panggilan) == 3:
            raise OSError("disk penuh sintetis")
        return asli(src, dst)

    monkeypatch.setattr(pulih.os, "replace", replace_gagal)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 2 and f"GAGAL berkas={pulih.BERKAS[2]}" in log and "aman diulang" in log
    for nama in pulih.BERKAS[:2]:
        assert _sha(data / nama) == _sha(root / "bundle" / nama)
    for nama in pulih.BERKAS[2:]:
        assert (data / nama).read_bytes() == live_awal[nama]
    assert not [p for p in data.iterdir() if ".pulih-" in p.name]
    monkeypatch.setattr(pulih.os, "replace", asli)
    for p in root.glob("pra-pulih-*"):
        for q in p.iterdir():
            q.unlink()
        p.rmdir()
    assert _jalan(root, data, terapkan=True)[0] == 0
    for nama in pulih.BERKAS:
        assert _sha(data / nama) == _sha(root / "bundle" / nama)


def test_gagal_rename_pada_target_ber_wal_arsip_menyimpan_wal_dan_pesan_jujur(dunia, monkeypatch):
    root, data = dunia
    # target live NYATA ber-WAL: koneksi sintetis menahan -wal dengan baris yang belum di-checkpoint.
    kon = sqlite3.connect(data / "latihan.db")
    kon.execute("PRAGMA journal_mode=WAL")
    kon.execute("INSERT INTO anak VALUES (2, 'baris-wal-sintetis', 1)")
    kon.commit()
    wal_asli = (data / "latihan.db-wal").read_bytes()
    assert wal_asli
    asli = os.replace

    def replace_gagal(src, dst):
        raise OSError("disk penuh sintetis")

    monkeypatch.setattr(pulih.os, "replace", replace_gagal)
    try:
        kode, log = _jalan(root, data, terapkan=True)
    finally:
        monkeypatch.setattr(pulih.os, "replace", asli)
        kon.close()
    assert kode == 2 and "GAGAL berkas=latihan.db" in log
    assert "pra-pulih" in log and "-wal" in log  # pesan tidak menjanjikan berkas yang gagal 'utuh'
    arsip = next(root.glob("pra-pulih-*"))
    assert (arsip / "latihan.db-wal").read_bytes() == wal_asli
    assert not [p for p in data.iterdir() if ".pulih-" in p.name]


def test_salinan_tmp_yang_hash_berubah_tidak_pernah_menjadi_berkas_live(dunia, monkeypatch):
    root, data = dunia
    sebelum_latihan = (data / "latihan.db").read_bytes()
    asli = pulih.shutil.copyfileobj

    def salin_rusak(masuk, keluar, *a):
        asli(masuk, keluar, *a)
        keluar.write(b"\0")

    monkeypatch.setattr(pulih.shutil, "copyfileobj", salin_rusak)
    kode, log = _jalan(root, data, terapkan=True)
    assert kode == 2 and "salinan_tmp_hash_berubah" in log
    assert (data / "latihan.db").read_bytes() == sebelum_latihan
    assert not [p for p in data.iterdir() if ".pulih-" in p.name]

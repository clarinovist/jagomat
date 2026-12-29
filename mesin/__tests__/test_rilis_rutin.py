"""Driver rilis rutin diuji dengan runner tiruan: tanpa gh, ssh, Docker, atau jaringan."""

import importlib.util
import json
from pathlib import Path
import shlex
import subprocess

import pytest

AKAR = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("rilis_rutin_uji", AKAR / "scripts" / "rilis_rutin.py")
rr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rr)

SHA = "a" * 40
SHA_LAIN = "b" * 40
KANDIDAT = "sha256:" + "c" * 64
RECOVERY = "sha256:" + "d" * 64
ID_JALAN = "sha256:" + "9" * 64
KONTRAK = "e" * 64
REVISI_RECOVERY = "f" * 40
HOST = "biznet-sekolahdesain"
BACKUP_OK = (0, '{"id": "sintetis-1", "status": "ok"}')
RUN_SUKSES = {"databaseId": 101, "headSha": SHA, "conclusion": "success", "status": "completed"}


def manifest_sah(**perubahan):
    isi = {
        "versi": 1, "mode": "migrasi", "candidate_revision": SHA,
        "candidate_digest": KANDIDAT, "candidate_contract": KONTRAK,
        "recovery_revision": REVISI_RECOVERY, "recovery_digest": RECOVERY,
        "recovery_contract": KONTRAK, "compatible": True, "pair_verified": True,
        "siap_pasang": False, "requires_controlled_migration": True,
    }
    isi.update(perubahan)
    return isi


def run(run_id, sha=SHA, kesimpulan="success", status="completed"):
    return {"databaseId": run_id, "headSha": sha, "conclusion": kesimpulan, "status": status}


def perintah_di_host(argv):
    """Perintah yang dijalankan di host; wajib lewat `sudo -n` karena login host bukan root."""
    bagian = shlex.split(argv[-1])
    assert bagian[:2] == ["sudo", "-n"]
    return bagian[2:]


def _selesai(argv, kode=0, keluaran=""):
    return subprocess.CompletedProcess(argv, kode, keluaran, "")


class RunnerPalsu:
    """Runner tiruan: mencatat (argv, timeout); perintah yang tidak dikenal menggagalkan tes."""

    def __init__(self, *, runs=None, manifest=None, manifest_teks=None, tulis_manifest=True,
                 pull_gagal=False, backup=BACKUP_OK, deploy_kode=0):
        self.runs = [RUN_SUKSES] if runs is None else runs
        isi_manifest = manifest_sah() if manifest is None else manifest
        self.manifest_teks = (json.dumps(isi_manifest) if manifest_teks is None else manifest_teks)
        self.tulis_manifest = tulis_manifest
        self.pull_gagal = pull_gagal
        self.backup = backup
        self.deploy_kode = deploy_kode
        self.panggilan = []

    def __call__(self, argv, input=None, timeout=rr.TIMEOUT_LAIN):
        self.panggilan.append((list(argv), timeout))
        if argv[:3] == ["gh", "run", "list"]:
            return _selesai(argv, 0, json.dumps(self.runs))
        if argv[:3] == ["gh", "run", "download"]:
            return self._unduh(argv)
        if argv[0] == "ssh":
            return self._ssh(argv)
        raise AssertionError("perintah tak dikenal: " + " ".join(argv))

    def _unduh(self, argv):
        assert argv[argv.index("-n") + 1] == "release-manifest-" + SHA
        if self.tulis_manifest:
            folder = Path(argv[argv.index("-D") + 1])
            (folder / rr.NAMA_MANIFEST).write_text(self.manifest_teks, encoding="utf-8")
        return _selesai(argv)

    def _ssh(self, argv):
        perintah = perintah_di_host(argv)
        if perintah[:2] == ["docker", "pull"]:
            return _selesai(argv, 1 if self.pull_gagal else 0)
        if perintah[:2] == ["docker", "inspect"]:
            return _selesai(argv, 0, rr.REGISTRI + "@" + ID_JALAN + "\n")
        if perintah[0] == rr.PYTHON_HOST:
            return _selesai(argv, self.backup[0], self.backup[1])
        if perintah[0] == rr.OSN_DEPLOY:
            return _selesai(argv, self.deploy_kode)
        raise AssertionError("perintah host tak dikenal: " + argv[-1])


class SmokePalsu:
    """Smoke tiruan: mencatat jumlah panggilan dan mengembalikan kode yang diberikan."""

    def __init__(self, kode=0):
        self.kode = kode
        self.panggilan = 0

    def __call__(self):
        self.panggilan += 1
        return self.kode


@pytest.fixture
def runner():
    return RunnerPalsu()


@pytest.fixture
def smoke():
    return SmokePalsu()


def argv_tercatat(runner_palsu):
    return [argv for argv, _ in runner_palsu.panggilan]


def remote_tercatat(runner_palsu):
    """Perintah di host (argumen terakhir ssh) sudah di-split seperti shell host."""
    return [perintah_di_host(argv) for argv in argv_tercatat(runner_palsu) if argv[0] == "ssh"]


PELANGGARAN = [
    pytest.param({"compatible": False}, id="compatible-false"),
    pytest.param({"compatible": "true"}, id="compatible-bukan-bool"),
    pytest.param({"pair_verified": False}, id="pair-verified-false"),
    pytest.param({"recovery_contract": "f" * 64}, id="kontrak-beda"),
    pytest.param({"recovery_digest": KANDIDAT}, id="digest-sama"),
    pytest.param({"candidate_revision": SHA_LAIN}, id="sha-beda"),
    pytest.param({"candidate_digest": "sha256:" + "C" * 64}, id="digest-huruf-besar"),
    pytest.param({"candidate_digest": KANDIDAT + "\n"}, id="digest-dengan-newline"),
    pytest.param({"recovery_digest": 123}, id="digest-bukan-teks"),
    pytest.param({"candidate_contract": "e" * 63, "recovery_contract": "e" * 63}, id="kontrak-63-karakter"),
    pytest.param({"recovery_revision": "f" * 39}, id="revisi-pendek"),
    pytest.param({"versi": 2}, id="versi-2"),
    pytest.param({"versi": True}, id="versi-bool-true"),
]


@pytest.mark.parametrize("perubahan", PELANGGARAN)
def test_validasi_manifest_menolak_pelanggaran(perubahan):
    # Arrange
    manifest = manifest_sah(**perubahan)

    # Act / Assert
    with pytest.raises(ValueError):
        rr.validasi_manifest(manifest, SHA)


def test_validasi_manifest_menerima_contoh_sah_dan_mengembalikan_dua_digest():
    # Arrange
    manifest = manifest_sah()

    # Act
    hasil = rr.validasi_manifest(manifest, SHA)

    # Assert
    assert hasil == (KANDIDAT, RECOVERY)


def test_validasi_manifest_mengabaikan_siap_pasang_dan_mode():
    # Arrange
    manifest = manifest_sah(siap_pasang=True, mode="rutin", requires_controlled_migration=False)

    # Act
    hasil = rr.validasi_manifest(manifest, SHA)

    # Assert
    assert hasil == (KANDIDAT, RECOVERY)


@pytest.mark.parametrize("kunci", rr.KUNCI_MANIFEST)
def test_validasi_manifest_menolak_kunci_yang_hilang(kunci):
    # Arrange
    manifest = manifest_sah()
    del manifest[kunci]

    # Act / Assert
    with pytest.raises(ValueError, match=kunci):
        rr.validasi_manifest(manifest, SHA)


def test_validasi_manifest_menolak_yang_bukan_objek():
    with pytest.raises(ValueError):
        rr.validasi_manifest(["bukan", "objek"], SHA)


def test_pilih_run_memilih_id_terbesar_yang_sukses_dan_sha_cocok():
    # Arrange
    daftar = [run(10), run(12), run(14, kesimpulan="failure"), run(15, sha=SHA_LAIN)]

    # Act
    terpilih = rr.pilih_run(daftar, SHA)

    # Assert
    assert terpilih == 12


@pytest.mark.parametrize("daftar", [
    pytest.param([run(14, kesimpulan="failure")], id="gagal"),
    pytest.param([run(15, sha=SHA_LAIN)], id="sha-beda"),
    pytest.param([run(16, status="in_progress", kesimpulan="")], id="belum-selesai"),
    pytest.param([{**run(12), "databaseId": "12"}], id="id-bukan-angka"),
    pytest.param([], id="kosong"),
    pytest.param(["bukan objek", None], id="entri-rusak"),
])
def test_pilih_run_menolak_jika_tidak_ada_run_sukses_untuk_sha(daftar):
    with pytest.raises(rr.Berhenti) as info:
        rr.pilih_run(daftar, SHA)
    assert info.value.kode == 2
    assert "gh workflow run 'CI Hybrid' --repo clarinovist/jagomat --ref main" in info.value.pesan


def test_pilih_run_dengan_run_id_hanya_menerima_id_itu():
    assert rr.pilih_run([run(10), run(12)], SHA, run_id=10) == 10


def test_pilih_run_dengan_run_id_yang_tidak_sukses_ditolak():
    with pytest.raises(rr.Berhenti) as info:
        rr.pilih_run([run(10, kesimpulan="failure"), run(12)], SHA, run_id=10)
    assert info.value.kode == 2


def test_dry_run_tidak_menjalankan_backup_atau_osn_deploy(runner, smoke, capsys):
    # Act
    kode = rr.main(["--sha", SHA], runner=runner, smoke=smoke)

    # Assert
    assert kode == 0
    teks = [" ".join(argv) for argv in argv_tercatat(runner)]
    assert not any(rr.BACKUP_HARIAN in t or rr.OSN_DEPLOY in t for t in teks)
    assert ["docker", "pull", rr.REGISTRI + "@" + KANDIDAT] in remote_tercatat(runner)
    assert smoke.panggilan == 0
    assert "Dry-run" in capsys.readouterr().out


def test_terapkan_menjalankan_backup_sebelum_osn_deploy(runner, smoke, capsys):
    # Act
    kode = rr.main(["--sha", SHA, "--terapkan"], runner=runner, smoke=smoke)

    # Assert
    assert kode == 0
    urutan = [perintah[0] for perintah in remote_tercatat(runner)]
    assert urutan.index(rr.PYTHON_HOST) < urutan.index(rr.OSN_DEPLOY)
    assert smoke.panggilan == 1
    assert "sintetis-1" in capsys.readouterr().out


def test_terapkan_mengirim_satu_argumen_deploy_rutin_ke_osn_deploy(runner, smoke):
    # Act
    rr.main(["--sha", SHA, "--terapkan"], runner=runner, smoke=smoke)

    # Assert
    ke_deploy = [argv for argv in argv_tercatat(runner)
                 if argv[0] == "ssh" and perintah_di_host(argv)[0] == rr.OSN_DEPLOY]
    assert len(ke_deploy) == 1
    assert ke_deploy[0][:4] == ["ssh", "-o", "BatchMode=yes", HOST]
    assert perintah_di_host(ke_deploy[0]) == [rr.OSN_DEPLOY, "deploy-rutin-v1 " + KANDIDAT + " " + RECOVERY]


def test_perintah_ssh_mengutip_setiap_argumen_untuk_shell_host():
    # Arrange
    argv_remote = ["docker", "inspect", rr.KONTAINER, "--format", "{{.Config.Image}}"]

    # Act
    perintah = rr.perintah_ssh(HOST, argv_remote)

    # Assert
    assert len(perintah) == 5
    assert shlex.split(perintah[-1]) == ["sudo", "-n", *argv_remote]


@pytest.mark.parametrize(("kode_deploy", "kode_akhir", "smoke_dipanggil"), [
    pytest.param(0, 0, 1, id="sehat"),
    pytest.param(1, 1, 0, id="gagal-recovery-sehat"),
    pytest.param(2, 2, 0, id="ditolak"),
    pytest.param(255, 2, 0, id="ssh-gagal-atau-tak-dikenal"),
    pytest.param(124, 2, 0, id="batas-waktu"),
])
def test_exit_deployer_dipetakan_ke_kode_keluar(kode_deploy, kode_akhir, smoke_dipanggil):
    # Arrange
    runner_palsu = RunnerPalsu(deploy_kode=kode_deploy)
    smoke = SmokePalsu()

    # Act
    kode = rr.main(["--sha", SHA, "--terapkan"], runner=runner_palsu, smoke=smoke)

    # Assert
    assert kode == kode_akhir
    assert smoke.panggilan == smoke_dipanggil


def test_exit_1_dan_2_menampilkan_petunjuk_operator(capsys):
    rr.main(["--sha", SHA, "--terapkan"], runner=RunnerPalsu(deploy_kode=1), smoke=SmokePalsu())
    galat_satu = capsys.readouterr().err
    rr.main(["--sha", SHA, "--terapkan"], runner=RunnerPalsu(deploy_kode=2), smoke=SmokePalsu())
    galat_dua = capsys.readouterr().err
    assert "recovery sehat" in galat_satu
    assert "docker logs --tail 80 osn-mesin" in galat_satu
    assert "Ditolak/perlu intervensi manual; cek docker ps di host" in galat_dua


@pytest.mark.parametrize("backup", [
    pytest.param((1, '{"id": "x", "status": "ok"}'), id="exit-bukan-nol"),
    pytest.param((0, "bukan json"), id="keluaran-bukan-json"),
    pytest.param((0, '{"id": "x", "status": "gagal"}'), id="status-bukan-ok"),
    pytest.param((0, ""), id="keluaran-kosong"),
])
def test_backup_gagal_menghentikan_rilis_sebelum_osn_deploy(backup, smoke):
    # Arrange
    runner_palsu = RunnerPalsu(backup=backup)

    # Act
    kode = rr.main(["--sha", SHA, "--terapkan"], runner=runner_palsu, smoke=smoke)

    # Assert
    assert kode == 2
    assert not any(rr.OSN_DEPLOY in " ".join(argv) for argv in argv_tercatat(runner_palsu))
    assert smoke.panggilan == 0


def test_smoke_gagal_setelah_deploy_sehat_keluar_3(smoke):
    # Arrange
    runner_palsu = RunnerPalsu()
    smoke.kode = 1

    # Act
    kode = rr.main(["--sha", SHA, "--terapkan"], runner=runner_palsu, smoke=smoke)

    # Assert
    assert kode == 3
    assert any(rr.OSN_DEPLOY in " ".join(argv) for argv in argv_tercatat(runner_palsu))


def test_pull_gagal_di_host_menghentikan_sebelum_backup(smoke):
    # Arrange
    runner_palsu = RunnerPalsu(pull_gagal=True)

    # Act
    kode = rr.main(["--sha", SHA, "--terapkan"], runner=runner_palsu, smoke=smoke)

    # Assert
    assert kode == 2
    assert not any(rr.PYTHON_HOST in " ".join(argv) for argv in argv_tercatat(runner_palsu))
    assert smoke.panggilan == 0


def test_manifest_tidak_sah_menghentikan_rilis_sebelum_menyentuh_host(smoke):
    # Arrange
    runner_palsu = RunnerPalsu(manifest=manifest_sah(compatible=False))

    # Act
    kode = rr.main(["--sha", SHA], runner=runner_palsu, smoke=smoke)

    # Assert
    assert kode == 2
    assert not any(argv[0] == "ssh" for argv in argv_tercatat(runner_palsu))


def test_manifest_bukan_json_ditolak_dengan_kode_2(smoke):
    runner_palsu = RunnerPalsu(manifest_teks="{rusak")
    assert rr.main(["--sha", SHA], runner=runner_palsu, smoke=smoke) == 2


def test_manifest_terlalu_besar_ditolak_sebelum_dibaca(smoke, capsys):
    # Arrange
    runner_palsu = RunnerPalsu(manifest_teks=json.dumps({"pad": "x" * rr.MAKS_BYTES_MANIFEST}))

    # Act
    kode = rr.main(["--sha", SHA], runner=runner_palsu, smoke=smoke)

    # Assert
    assert kode == 2
    assert "terlalu besar" in capsys.readouterr().err


def test_artifact_tanpa_release_manifest_ditolak_dengan_kode_2(smoke):
    runner_palsu = RunnerPalsu(tulis_manifest=False)
    assert rr.main(["--sha", SHA], runner=runner_palsu, smoke=smoke) == 2


def test_tanpa_run_sukses_menghasilkan_kode_2_dengan_petunjuk_dispatch(smoke, capsys):
    runner_palsu = RunnerPalsu(runs=[])
    assert rr.main(["--sha", SHA], runner=runner_palsu, smoke=smoke) == 2
    assert "gh workflow run" in capsys.readouterr().err


@pytest.mark.parametrize("argumen", [
    pytest.param(["--sha", "xyz"], id="sha-pendek"),
    pytest.param(["--sha", SHA.upper()], id="sha-huruf-besar"),
    pytest.param(["--sha", SHA, "--host=-oProxyCommand=curl"], id="host-opsi-ssh"),
    pytest.param(["--sha", SHA, "--host", "a b"], id="host-spasi"),
    pytest.param(["--sha", SHA, "--run-id", "0"], id="run-id-nol"),
])
def test_argumen_cli_tidak_valid_ditolak_sebelum_proses_jalan(argumen, smoke):
    # Arrange
    runner_palsu = RunnerPalsu()

    # Act / Assert
    with pytest.raises(SystemExit) as info:
        rr.main(argumen, runner=runner_palsu, smoke=smoke)
    assert info.value.code == 2
    assert runner_palsu.panggilan == []


def test_batas_waktu_pull_dan_deploy_sesuai_rancangan(smoke):
    # Arrange
    runner_palsu = RunnerPalsu()

    # Act
    rr.main(["--sha", SHA, "--terapkan"], runner=runner_palsu, smoke=smoke)

    # Assert
    assert rr.TIMEOUT_PULL == 600 and rr.TIMEOUT_DEPLOY == 900 and rr.TIMEOUT_LAIN == 120
    timeout_pull = {t for argv, t in runner_palsu.panggilan if argv[0] == "ssh" and "pull" in argv[-1]}
    timeout_deploy = {t for argv, t in runner_palsu.panggilan if argv[0] == "ssh" and rr.OSN_DEPLOY in argv[-1]}
    assert timeout_pull == {rr.TIMEOUT_PULL}
    assert timeout_deploy == {rr.TIMEOUT_DEPLOY}


def test_jalankan_tanpa_shell_dan_meneruskan_batas_waktu(monkeypatch):
    # Arrange
    terekam = {}

    def catat(argv, **kwargs):
        terekam.update(kwargs, argv=argv)
        return subprocess.CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr(rr.subprocess, "run", catat)

    # Act
    rr.jalankan(["ssh", "x"], input="data", timeout=7)

    # Assert
    assert terekam["argv"] == ["ssh", "x"]
    assert terekam["input"] == "data"
    assert terekam.get("shell", False) is False
    assert terekam["timeout"] == 7


def test_jalankan_melaporkan_batas_waktu_sebagai_kode_124(monkeypatch):
    def melewati_batas(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])

    monkeypatch.setattr(rr.subprocess, "run", melewati_batas)

    assert rr.jalankan(["ssh", "x"], timeout=5).returncode == rr.KODE_TIMEOUT


def test_jalankan_melaporkan_program_tak_ditemukan_sebagai_kode_127(monkeypatch):
    def tidak_ada(argv, **kwargs):
        raise FileNotFoundError(2, "tidak ditemukan")

    monkeypatch.setattr(rr.subprocess, "run", tidak_ada)

    assert rr.jalankan(["gh", "run"]).returncode == rr.KODE_GAGAL_JALAN

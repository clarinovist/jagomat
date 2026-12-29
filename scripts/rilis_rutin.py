#!/usr/bin/env python3
"""Driver rilis rutin: satu perintah dari Mac untuk deploy-rutin-v1 yang sudah terpasang.

Dry-run bawaan: membaca manifest CI, pull kedua digest di host, lalu berhenti.
--terapkan menjalankan backup online, osn-deploy deploy-rutin-v1, lalu smoke publik.
Policy, kontrak, dan recovery tetap ditegakkan deployer; driver ini tidak melonggarkannya.
Exit 0 = rilis selesai, 1 = kandidat gagal tetapi recovery sehat, 2 = ditolak sebelum
swap atau perlu intervensi manual, 3 = smoke publik gagal setelah deploy.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from typing import Callable, List, Optional, Sequence, Tuple

HOST_BAWAAN = "biznet-sekolahdesain"
REPO = "clarinovist/jagomat"
WORKFLOW = "CI Hybrid"
KONTAINER = "osn-mesin"
REGISTRI = "ghcr.io/clarinovist/osn-mesin-latihan"
PYTHON_HOST = "/usr/bin/python3"
BACKUP_HARIAN = "/opt/osn/backup-harian/backup_harian.py"
OSN_DEPLOY = "/usr/local/bin/osn-deploy"
NAMA_MANIFEST = "release-manifest.json"
VERSI_MANIFEST = 1
KUNCI_MANIFEST = (
    "versi", "mode", "candidate_revision", "candidate_digest", "candidate_contract",
    "recovery_revision", "recovery_digest", "recovery_contract",
    "compatible", "pair_verified", "siap_pasang", "requires_controlled_migration",
)
MAKS_BYTES_MANIFEST = 65536
MAKS_RUN_DICARI = 50
TIMEOUT_PULL = 600
TIMEOUT_DEPLOY = 900
TIMEOUT_LAIN = 120
KODE_TIMEOUT = 124
KODE_GAGAL_JALAN = 127
KELUAR_OK = 0
KELUAR_GAGAL_RECOVERY = 1
KELUAR_DITOLAK = 2
KELUAR_SMOKE = 3
POLA_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
POLA_HEX40 = re.compile(r"[0-9a-f]{40}")
POLA_HEX64 = re.compile(r"[0-9a-f]{64}")
POLA_HOST = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
POLA_ID_RUN = re.compile(r"[1-9][0-9]{0,18}")

Runner = Callable[..., subprocess.CompletedProcess]
Smoke = Callable[[], int]


class Berhenti(Exception):
    """Pemberhentian terkendali: pesan untuk operator dan kode keluar."""

    def __init__(self, kode: int, pesan: str) -> None:
        super().__init__(pesan)
        self.kode = kode
        self.pesan = pesan


def jalankan(argv: Sequence[str], input: Optional[str] = None,
             timeout: int = TIMEOUT_LAIN) -> subprocess.CompletedProcess:
    """Satu-satunya pintu proses: tanpa shell, batas waktu wajib, keluaran ditangkap."""
    try:
        return subprocess.run(
            list(argv), input=input, capture_output=True, text=True, errors="replace",
            timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(list(argv), KODE_TIMEOUT, "", "melewati batas waktu")
    except OSError as galat:
        return subprocess.CompletedProcess(list(argv), KODE_GAGAL_JALAN, "", str(galat))


def smoke_publik() -> int:
    """Smoke anonim lewat scripts/smoke_public.py; User-Agent dan tanpa-redirect diatur di sana."""
    spec = importlib.util.spec_from_file_location(
        "smoke_public", Path(__file__).with_name("smoke_public.py"))
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul.main()


def sha_valid(teks: str) -> str:
    if not POLA_HEX40.fullmatch(teks):
        raise argparse.ArgumentTypeError("harus 40 karakter hex huruf kecil")
    return teks


def host_valid(teks: str) -> str:
    if not POLA_HOST.fullmatch(teks):
        raise argparse.ArgumentTypeError("nama host tidak valid")
    return teks


def id_run_valid(teks: str) -> int:
    if not POLA_ID_RUN.fullmatch(teks):
        raise argparse.ArgumentTypeError("harus bilangan bulat positif")
    return int(teks)


def baca_argumen(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rilis rutin deploy-rutin-v1 dari Mac.")
    parser.add_argument("--sha", type=sha_valid, required=True,
                        help="commit yang sudah dibangun CI (40 karakter)")
    parser.add_argument("--terapkan", action="store_true",
                        help="jalankan rilis; tanpa flag hanya dry-run")
    parser.add_argument("--host", type=host_valid, default=HOST_BAWAAN,
                        help="alias SSH host produksi")
    parser.add_argument("--run-id", type=id_run_valid, default=None,
                        help="pilih run CI tertentu")
    return parser.parse_args(argv)


def perintah_ssh(host: str, argv_remote: Sequence[str]) -> List[str]:
    """ssh menyambung argumen jadi satu string untuk shell host; tiap argumen di-quote.

    Login host produksi bukan root, jadi Docker, backup, dan osn-deploy lewat `sudo -n`.
    """
    return ["ssh", "-o", "BatchMode=yes", host, shlex.join(["sudo", "-n", *argv_remote])]


def baca_json(teks: str, konteks: str) -> object:
    try:
        return json.loads(teks)
    except json.JSONDecodeError as galat:
        raise Berhenti(KELUAR_DITOLAK, f"{konteks} bukan JSON valid.") from galat


def daftar_run(runner: Runner) -> object:
    hasil = runner(["gh", "run", "list", "--repo", REPO, "--workflow", WORKFLOW,
                    "--event", "workflow_dispatch",
                    "--json", "databaseId,headSha,conclusion,status",
                    "--limit", str(MAKS_RUN_DICARI)], timeout=TIMEOUT_LAIN)
    if hasil.returncode != 0:
        raise Berhenti(KELUAR_DITOLAK, f"gh run list gagal (exit {hasil.returncode}); cek login gh.")
    return baca_json(hasil.stdout, "Daftar run gh")


def run_sukses_untuk(run: object, sha: str) -> bool:
    return (isinstance(run, dict) and isinstance(run.get("databaseId"), int)
            and run.get("headSha") == sha and run.get("status") == "completed"
            and run.get("conclusion") == "success")


def pesan_tanpa_run(sha: str, run_id: Optional[int]) -> str:
    rincian = f" dengan id {run_id}" if run_id is not None else ""
    return (f"Tidak ada run CI sukses{rincian} untuk commit {sha}. Jalankan dispatch CI dulu: "
            f"gh workflow run '{WORKFLOW}' --repo {REPO} --ref main")


def pilih_run(daftar: object, sha: str, run_id: Optional[int] = None) -> int:
    """Run terbaru (id terbesar) yang sukses dan sha-nya cocok; run_id mempersempit pilihan."""
    if not isinstance(daftar, list):
        raise Berhenti(KELUAR_DITOLAK, "Daftar run CI dari gh tidak berbentuk daftar.")
    cocok = [run["databaseId"] for run in daftar
             if run_sukses_untuk(run, sha)
             and (run_id is None or run["databaseId"] == run_id)]
    if not cocok:
        raise Berhenti(KELUAR_DITOLAK, pesan_tanpa_run(sha, run_id))
    return max(cocok)


def cocokkan(nilai: object, pola: re.Pattern, nama: str) -> str:
    if not isinstance(nilai, str) or not pola.fullmatch(nilai):
        raise ValueError(f"{nama} tidak valid")
    return nilai


def validasi_manifest(data: object, sha: str) -> Tuple[str, str]:
    """Mengembalikan (digest kandidat, digest recovery) bila manifest sah; ValueError bila tidak."""
    if not isinstance(data, dict):
        raise ValueError("manifest bukan objek JSON")
    hilang = [kunci for kunci in KUNCI_MANIFEST if kunci not in data]
    if hilang:
        raise ValueError("kunci hilang: " + ", ".join(hilang))
    if isinstance(data["versi"], bool) or data["versi"] != VERSI_MANIFEST:
        raise ValueError(f"versi manifest harus {VERSI_MANIFEST}")
    if data["candidate_revision"] != sha:
        raise ValueError("candidate_revision tidak sama dengan --sha")
    if data["compatible"] is not True or data["pair_verified"] is not True:
        raise ValueError("compatible dan pair_verified harus true")
    kandidat = cocokkan(data["candidate_digest"], POLA_DIGEST, "candidate_digest")
    recovery = cocokkan(data["recovery_digest"], POLA_DIGEST, "recovery_digest")
    cocokkan(data["candidate_revision"], POLA_HEX40, "candidate_revision")
    cocokkan(data["recovery_revision"], POLA_HEX40, "recovery_revision")
    kontrak = cocokkan(data["candidate_contract"], POLA_HEX64, "candidate_contract")
    if cocokkan(data["recovery_contract"], POLA_HEX64, "recovery_contract") != kontrak:
        raise ValueError("kontrak kandidat dan recovery berbeda")
    if kandidat == recovery:
        raise ValueError("digest kandidat dan recovery sama")
    return kandidat, recovery


def baca_manifest(berkas: Path) -> object:
    if not berkas.is_file():
        raise Berhenti(KELUAR_DITOLAK, f"artifact tidak berisi {NAMA_MANIFEST}.")
    if berkas.stat().st_size > MAKS_BYTES_MANIFEST:
        raise Berhenti(KELUAR_DITOLAK, f"{NAMA_MANIFEST} terlalu besar.")
    try:
        teks = berkas.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as galat:
        raise Berhenti(KELUAR_DITOLAK, f"{NAMA_MANIFEST} tidak terbaca.") from galat
    return baca_json(teks, NAMA_MANIFEST)


def unduh_manifest(runner: Runner, run_id: int, sha: str) -> object:
    """Unduh artifact release-manifest ke folder sementara; isinya dibaca lalu folder dibuang."""
    with tempfile.TemporaryDirectory() as tujuan:
        hasil = runner(["gh", "run", "download", str(run_id), "--repo", REPO,
                        "-n", "release-manifest-" + sha, "-D", tujuan], timeout=TIMEOUT_LAIN)
        if hasil.returncode != 0:
            raise Berhenti(KELUAR_DITOLAK, f"gh run download gagal (exit {hasil.returncode}).")
        return baca_manifest(Path(tujuan) / NAMA_MANIFEST)


def validasi_dari_artifact(runner: Runner, run_id: int, sha: str) -> Tuple[str, str]:
    data = unduh_manifest(runner, run_id, sha)
    try:
        return validasi_manifest(data, sha)
    except ValueError as galat:
        raise Berhenti(KELUAR_DITOLAK, f"Manifest CI ditolak: {galat}.") from galat


def preflight(runner: Runner, host: str, kandidat: str, recovery: str) -> str:
    """Pull kedua digest di host; gagal di tahap ini berarti belum ada yang diubah."""
    for digest in (kandidat, recovery):
        hasil = runner(perintah_ssh(host, ["docker", "pull", f"{REGISTRI}@{digest}"]),
                       timeout=TIMEOUT_PULL)
        if hasil.returncode != 0:
            raise Berhenti(KELUAR_DITOLAK,
                           f"docker pull {digest} gagal di {host} (exit {hasil.returncode}); "
                           "belum ada perubahan.")
    hasil = runner(perintah_ssh(host, ["docker", "inspect", KONTAINER,
                                       "--format", "{{.Config.Image}}"]), timeout=TIMEOUT_LAIN)
    if hasil.returncode != 0 or not hasil.stdout.strip():
        raise Berhenti(KELUAR_DITOLAK, f"container {KONTAINER} tidak terbaca di {host}; cek docker ps.")
    return hasil.stdout.strip()


def rencana_perintah(host: str, kandidat: str, recovery: str) -> List[str]:
    """Teks perintah yang akan dijalankan dengan --terapkan; tidak ada yang dijalankan di sini."""
    return [
        shlex.join(perintah_ssh(host, [PYTHON_HOST, BACKUP_HARIAN])),
        shlex.join(perintah_ssh(host, [OSN_DEPLOY, f"deploy-rutin-v1 {kandidat} {recovery}"])),
        "smoke publik: scripts/smoke_public.py (/200, /akun 401, /murid/ 303)",
    ]


def baca_baris_terakhir(teks: str) -> object:
    baris = [b for b in teks.splitlines() if b.strip()]
    if not baris:
        raise Berhenti(KELUAR_DITOLAK, "backup tidak mengeluarkan keluaran; osn-deploy tidak dipanggil.")
    return baca_json(baris[-1], "Keluaran backup")


def backup_online(runner: Runner, host: str) -> str:
    hasil = runner(perintah_ssh(host, [PYTHON_HOST, BACKUP_HARIAN]), timeout=TIMEOUT_LAIN)
    if hasil.returncode != 0:
        raise Berhenti(KELUAR_DITOLAK,
                       f"backup online gagal (exit {hasil.returncode}); osn-deploy tidak dipanggil.")
    data = baca_baris_terakhir(hasil.stdout)
    if not isinstance(data, dict) or data.get("status") != "ok":
        raise Berhenti(KELUAR_DITOLAK, "keluaran backup tidak berstatus ok; osn-deploy tidak dipanggil.")
    return str(data.get("id", "(tanpa id)"))


def jalankan_deploy(runner: Runner, host: str, kandidat: str, recovery: str) -> None:
    """Hanya exit 0 yang melanjutkan; 1 dan 2 dipetakan, kode lain diperlakukan sebagai manual."""
    hasil = runner(perintah_ssh(host, [OSN_DEPLOY, f"deploy-rutin-v1 {kandidat} {recovery}"]),
                   timeout=TIMEOUT_DEPLOY)
    if hasil.returncode == KELUAR_OK:
        return
    if hasil.returncode == KELUAR_GAGAL_RECOVERY:
        raise Berhenti(KELUAR_GAGAL_RECOVERY,
                       "Kandidat gagal; recovery sehat (situs jalan versi recovery). "
                       f"Periksa log: ssh {host} sudo docker logs --tail 80 {KONTAINER}")
    raise Berhenti(KELUAR_DITOLAK,
                   "Ditolak/perlu intervensi manual; cek docker ps di host "
                   f"(exit {hasil.returncode}). Jangan ulangi sebelum status host dicek.")


def terapkan(runner: Runner, smoke: Smoke, host: str, kandidat: str, recovery: str) -> None:
    backup_id = backup_online(runner, host)
    print(f"Backup online ok (id {backup_id}).")
    jalankan_deploy(runner, host, kandidat, recovery)
    print("Deploy rutin: kandidat sehat (exit 0).")
    if smoke() != 0:
        raise Berhenti(KELUAR_SMOKE,
                       "Smoke publik gagal; cek origin/edge dan docker ps di host. "
                       "Jangan restore DB otomatis.")


def jalankan_rilis(args: argparse.Namespace, runner: Runner, smoke: Smoke) -> int:
    run_id = pilih_run(daftar_run(runner), args.sha, args.run_id)
    kandidat, recovery = validasi_dari_artifact(runner, run_id, args.sha)
    print(f"Run CI {run_id}: kandidat {kandidat}, recovery {recovery}.")
    image_jalan = preflight(runner, args.host, kandidat, recovery)
    print(f"Image yang jalan di {args.host}: {image_jalan}")
    if not args.terapkan:
        print("Dry-run: tidak ada perubahan di host. Yang AKAN dijalankan dengan --terapkan:")
        for baris in rencana_perintah(args.host, kandidat, recovery):
            print("  " + baris)
        return KELUAR_OK
    terapkan(runner, smoke, args.host, kandidat, recovery)
    print("Rilis rutin selesai: kandidat aktif dan smoke publik lulus.")
    return KELUAR_OK


def main(argv: Optional[Sequence[str]] = None, runner: Runner = jalankan,
         smoke: Smoke = smoke_publik) -> int:
    args = baca_argumen(argv)
    try:
        return jalankan_rilis(args, runner, smoke)
    except Berhenti as galat:
        print(galat.pesan, file=sys.stderr)
        return galat.kode


if __name__ == "__main__":
    sys.exit(main())

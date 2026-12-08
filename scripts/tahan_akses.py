#!/usr/bin/env python3
"""Tahan / buka akses publik (Caddy 503 + cron writer) TANPA membuat bundle dan tanpa menyentuh deployer.

Dipakai operator di VPS saat rollback pasca-reopen: akses sudah terbuka lagi, bundle sudah ada, dan data harus
dipulihkan (lihat pulihkan_bundle.py). Isi tahan sama dengan langkah pertama `hold-backup` di kit rilis: Caddy
mengganti `reverse_proxy 127.0.0.1:8724` dengan respon 503, dua cron writer dikosongkan, Caddy di-reload, koneksi ke
app dipastikan habis, lalu container aplikasi dihentikan. `buka` mengembalikan Caddy dan cron persis seperti sebelum
`tahan`. `buka` TIDAK menjalankan container (image yang dijalankan adalah keputusan rollback terpisah).
Bila Caddyfile memuat PENANDA_GALAT (halaman galat statis, lihat scripts/halaman_galat.py), tahan memakai
HOLD_GALAT (error 503) bukan respon 503 lama; `buka` tetap memulihkan salinan persis.

    python3 -B tahan_akses.py tahan --root <kit>             # dry-run bawaan
    python3 -B tahan_akses.py tahan --root <kit> --terapkan
    python3 -B tahan_akses.py buka  --root <kit> --terapkan

State di `<root>/akses/` (0700): salinan sebelum (0600), `state.json` ditulis SEBELUM berkas live diubah, jadi
`buka` bisa memulihkan walau `tahan` gagal di tengah. Keduanya idempoten. `buka` menolak bila Caddy/cron berubah
di luar skrip (hash bukan 'sebelum' dan bukan 'tertahan'). Hanya stdlib; tanpa shell; log agregat.
Kode keluar: 0 sukses; 1 ditolak sebelum mengubah apa pun; 2 gagal setelah ada perubahan (jalankan `buka`; `tahan` dan
`buka` aman diulang). Setelah berkas live ditulis, galat perintah (timeout/hilang: systemctl, ss, docker) juga exit 2.
Kit dan `akses/` (juga `state.json`, siklus, salinan) harus milik root tanpa tulis group/other: kalau tidak, ditolak
(exit 1) sebelum root menyalin apa pun ke /etc/caddy dan /etc/cron.d. Cron yang ikut: pendamping-retensi,
rekonsiliasi-langganan, cek-retensi (cron lain yang memakai `docker exec` ke container yang berhenti gagal tanpa efek).
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CADDY = Path("/etc/caddy/Caddyfile")
# Selaras dengan operational_backup.py (tiga cron yang ikut ditahan/dikembalikan saat jendela backup).
CRONS = (Path("/etc/cron.d/osn-pendamping-retensi"), Path("/etc/cron.d/osn-rekonsiliasi-langganan"),
         Path("/etc/cron.d/osn-cek-retensi"))
PROXY = "\treverse_proxy 127.0.0.1:8724"
HOLD = '\trespond "Jagomat sedang diperbarui. Silakan coba beberapa menit lagi." 503'
# Halaman galat statis disajikan Caddy lewat handle_errors. Bila penandanya ada di Caddyfile, tahan cukup
# error 503; tanpa penanda tetap HOLD. Penanda harus sama dengan baris pertama snippet yang ditempel.
PENANDA_GALAT = "# jagomat-halaman-galat v1"
HOLD_GALAT = "\terror 503"
CRON_TAHAN = "# Ditahan sementara deployment Jagomat\n"
DOMAIN = "jagomat.id"
KONTAINER = "osn-mesin"
STATUS_BERHENTI = "exited|false"
FORMAT_STATE = "{{.State.Status}}|{{.State.Running}}"
JEDA_DETIK = 35
BATAS_PERINTAH_DETIK = 60
KELUAR_OK, KELUAR_DITOLAK, KELUAR_GAGAL = 0, 1, 2
UID_PEMILIK_KIT = 0  # root menyalin dari kit ke /etc: kit dan akses/ harus milik root tanpa tulis group/other
PESAN_SEBAGIAN = "perubahan sebagian mungkin sudah ada, jalankan buka"
POLA_SIKLUS = re.compile(r"siklus-[0-9]+")
POLA_SALINAN = re.compile(r"(?:sebelum|tertahan)-[0-9]+")
POLA_SHA = re.compile(r"[0-9a-f]{64}")


class Ditolak(Exception):
    """Alasan konstanta pendek; tidak memuat isi konfigurasi."""


class Gagal(Exception):
    """Gagal setelah ada perubahan pada berkas live."""


def sha(jalur):
    return hashlib.sha256(Path(jalur).read_bytes()).hexdigest()


def _jalankan(argv):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=BATAS_PERINTAH_DETIK)
    except FileNotFoundError:
        raise Ditolak("perintah_tidak_tersedia_" + argv[0])
    except subprocess.TimeoutExpired:
        raise Ditolak("perintah_tidak_menjawab_" + argv[0])
    return r.returncode, r.stdout, r.stderr


def _tidak_aman(info, uid):
    return info.st_uid != uid or bool(stat.S_IMODE(info.st_mode) & 0o022)


def _biasa(jalur, alasan, uid=None):
    """Berkas biasa (bukan symlink, nlink 1); bila uid diberikan, juga milik uid itu dan tanpa tulis group/other."""
    try:
        info = os.lstat(jalur)
    except FileNotFoundError:
        raise Ditolak(alasan + "_hilang")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise Ditolak(alasan + "_bukan_berkas_biasa")
    if uid is not None and _tidak_aman(info, uid):
        raise Ditolak(alasan + "_tidak_aman")
    return info


def _dir_aman(jalur, uid, alasan):
    try:
        info = os.lstat(jalur)
    except FileNotFoundError:
        raise Ditolak(alasan + "_hilang")
    if not stat.S_ISDIR(info.st_mode) or _tidak_aman(info, uid):
        raise Ditolak(alasan + "_tidak_aman")


def _periksa_kit(root, uid):
    """Root membaca isi kit lalu menulis ke /etc: folder kit dan akses/ harus milik root dan tidak bisa ditulis orang lain
    (pola deployer.periksa_host); kalau tidak, pengguna biasa bisa menukar isi yang akan disalin root."""
    _dir_aman(root, uid, "kit")
    if os.path.lexists(root / "akses"):
        _dir_aman(root / "akses", uid, "akses")


def _fsync_dir(jalur):
    fd = os.open(jalur, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def tulis_atomik(target, isi, info):
    """tmp O_EXCL di direktori yang sama -> fsync -> rename; pemilik dan mode mengikuti berkas lama (lewat fd)."""
    tmp = target.with_name("." + target.name + ".akses-" + hashlib.sha256(os.urandom(8)).hexdigest()[:12])
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as keluar:
            keluar.write(isi)
            keluar.flush()
            os.fchown(keluar.fileno(), info.st_uid, info.st_gid)
            os.fchmod(keluar.fileno(), stat.S_IMODE(info.st_mode))
            os.fsync(keluar.fileno())
        os.replace(tmp, target)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        raise
    _fsync_dir(target.parent)


def _simpan_json(jalur, isi):
    mentah = json.dumps(isi, sort_keys=True).encode()
    tmp = jalur.with_name(jalur.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(mentah)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, jalur)
    _fsync_dir(jalur.parent)


def bangun_tertahan(berkas_caddy, berkas_cron):
    """Isi versi tertahan: {jalur: bytes}. Caddy harus memuat proxy aplikasi tepat satu kali."""
    teks = berkas_caddy.read_text()
    if teks.count(PROXY) != 1 or DOMAIN not in teks:
        raise Ditolak("caddy_tidak_sesuai_pola_terbuka")
    hold = HOLD_GALAT if PENANDA_GALAT in teks else HOLD
    hasil = {berkas_caddy: teks.replace(PROXY, hold).encode()}
    for cron in berkas_cron:
        hasil[cron] = CRON_TAHAN.encode()
    return hasil


def _state_sah(state):
    if not isinstance(state, dict) or not isinstance(state.get("siklus"), str) or not POLA_SIKLUS.fullmatch(state["siklus"]):
        return False
    for kunci in ("sebelum", "tertahan"):
        peta = state.get(kunci)
        if not isinstance(peta, dict) or not all(
                isinstance(v, dict) and isinstance(v.get("sha"), str) and POLA_SHA.fullmatch(v["sha"])
                and isinstance(v.get("salinan"), str) and POLA_SALINAN.fullmatch(v["salinan"]) for v in peta.values()):
            return False
    return state.get("status") in ("tertahan", "terbuka")


def _periksa_cakupan(state, berkas):
    """State harus memuat tepat berkas yang akan diubah; kunci kurang/lebih = state tidak sah (bukan KeyError di tengah)."""
    kunci = {str(p) for p in berkas}
    if set(state["sebelum"]) != kunci or set(state["tertahan"]) != kunci:
        raise Ditolak("state_tidak_sah")


def _baca_state(akses, uid):
    jalur = akses / "state.json"
    if not os.path.lexists(jalur):
        return None
    _biasa(jalur, "state", uid)
    try:
        state = json.loads(jalur.read_text())
    except ValueError:
        raise Ditolak("state_tidak_sah")
    if not _state_sah(state):
        raise Ditolak("state_tidak_sah")
    return state


def _validasi_caddy(runner, jalur):
    rc, _, _ = runner(["caddy", "validate", "--config", str(jalur), "--adapter", "caddyfile"])
    if rc != 0:
        raise Ditolak("caddy_validate_gagal")


def _reload(runner):
    rc, _, _ = runner(["systemctl", "reload", "caddy"])
    if rc != 0:
        raise Gagal("caddy_reload_gagal")


def _kontainer_berhenti(runner, kontainer):
    rc, keluar, galat = runner(["docker", "inspect", "--format", FORMAT_STATE, kontainer])
    if rc == 0:
        return keluar.strip() == STATUS_BERHENTI
    if "no such object" in (keluar + galat).lower():
        return True
    raise Gagal("status_kontainer_tidak_pasti")


def _siapkan_siklus(akses, berkas, tertahan):
    akses.mkdir(mode=0o700, exist_ok=True)
    siklus = akses / ("siklus-%d" % (1 + len(list(akses.glob("siklus-*")))))
    siklus.mkdir(mode=0o700)
    sebelum, held = {}, {}
    for i, p in enumerate(berkas):
        for peta, awalan, isi in ((sebelum, "sebelum", p.read_bytes()), (held, "tertahan", tertahan[p])):
            salinan = siklus / ("%s-%d" % (awalan, i))
            with open(salinan, "xb") as f:
                f.write(isi)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(salinan, 0o600)
            peta[str(p)] = {"sha": hashlib.sha256(isi).hexdigest(), "salinan": salinan.name}
    return {"status": "tertahan", "siklus": siklus.name, "sebelum": sebelum, "tertahan": held,
            "waktu": int(time.time())}


def _rencana_tahan(state, akses, berkas, uid):
    """{jalur: isi tertahan} untuk berkas yang masih di keadaan 'sebelum'; berkas di keadaan lain = ditolak."""
    siklus = akses / state["siklus"]
    _dir_aman(siklus, uid, "siklus")
    rencana = {}
    for p in berkas:
        saat_ini = sha(p)
        if saat_ini == state["tertahan"][str(p)]["sha"]:
            continue
        if saat_ini != state["sebelum"][str(p)]["sha"]:
            raise Ditolak("konfigurasi_berubah_sejak_tahan")
        salinan = siklus / state["tertahan"][str(p)]["salinan"]
        _biasa(salinan, "salinan_tertahan", uid)
        if sha(salinan) != state["tertahan"][str(p)]["sha"]:
            raise Ditolak("salinan_tertahan_rusak")
        rencana[p] = salinan.read_bytes()
    return rencana


def _pascatulis(runner):
    """Sesudah berkas live ditulis, galat perintah (timeout/hilang) bukan lagi 'ditolak tanpa perubahan' melainkan Gagal."""
    def jalankan_aman(argv):
        try:
            return runner(argv)
        except Ditolak as galat:
            raise Gagal(str(galat))
    return jalankan_aman


def tahan(root, caddy, crons, kontainer, terapkan, runner, tidur, lapor, jeda=JEDA_DETIK, uid_kit=UID_PEMILIK_KIT):
    _periksa_kit(root, uid_kit)
    akses = root / "akses"
    state = _baca_state(akses, uid_kit)
    berkas = (caddy, *crons)
    infos = {p: _biasa(p, "berkas_" + p.name) for p in berkas}
    if state and state["status"] == "tertahan":
        _periksa_cakupan(state, berkas)
        rencana = _rencana_tahan(state, akses, berkas, uid_kit)
        lapor(f"[akses] siklus tertahan sudah ada (idempoten/lanjutkan); berkas tersisa={len(rencana)}")
    else:
        tertahan = bangun_tertahan(caddy, crons)
        _validasi_caddy_tertahan(runner, tertahan[caddy], root)
        if not terapkan:
            lapor(f"[akses] DRY-RUN: akan menahan Caddy + {len(crons)} cron dan menghentikan {kontainer}; tidak ada yang ditulis")
            return KELUAR_OK
        state = _siapkan_siklus(akses, berkas, tertahan)
        _simpan_json(akses / "state.json", state)  # SEBELUM berkas live diubah: buka selalu bisa memulihkan
        rencana = {p: tertahan[p] for p in berkas}
    if not terapkan:
        lapor(f"[akses] DRY-RUN: akan menulis {len(rencana)} berkas tertahan; tidak ada yang ditulis")
        return KELUAR_OK
    runner = _pascatulis(runner)
    try:
        for p in (*crons, caddy):
            if p in rencana:
                tulis_atomik(p, rencana[p], infos[p])
                if sha(p) != state["tertahan"][str(p)]["sha"]:
                    raise Gagal("hash_setelah_tulis_tidak_cocok")
        _reload(runner)  # tanpa syarat, seperti buka: lanjutan dari siklus yang berhenti sesudah tulis tetap me-reload
    except OSError as galat:
        raise Gagal(type(galat).__name__)
    lapor("[akses] Caddy 503 dan cron tertahan")
    tidur(jeda)
    rc, keluar, _ = runner(["ss", "-Htn", "state", "established", "(", "sport", "=", ":8724", ")"])
    if rc != 0 or keluar.strip():
        raise Gagal("koneksi_ke_app_masih_ada")
    if not _kontainer_berhenti(runner, kontainer):
        runner(["docker", "stop", kontainer])
        if not _kontainer_berhenti(runner, kontainer):
            raise Gagal("kontainer_belum_berhenti")
    lapor("[akses] TERTAHAN: tidak ada koneksi ke app dan container berhenti. Bundle TIDAK dibuat.")
    return KELUAR_OK


def _validasi_caddy_tertahan(runner, isi, root):
    with tempfile.TemporaryDirectory(dir=root) as folder:
        jalur = Path(folder) / "Caddyfile.tertahan"
        jalur.write_bytes(isi)
        _validasi_caddy(runner, jalur)


def buka(root, caddy, crons, terapkan, runner, lapor, uid_kit=UID_PEMILIK_KIT):
    _periksa_kit(root, uid_kit)
    akses = root / "akses"
    state = _baca_state(akses, uid_kit)
    if state is None:
        raise Ditolak("tidak_ada_state_tahan")
    if state["status"] == "terbuka":
        lapor("[akses] sudah terbuka (idempoten); tidak ada yang diubah")
        return KELUAR_OK
    siklus = akses / state["siklus"]
    _dir_aman(siklus, uid_kit, "siklus")
    berkas = (caddy, *crons)
    _periksa_cakupan(state, berkas)
    infos = {p: _biasa(p, "berkas_" + p.name) for p in berkas}
    aksi = {}
    for p in berkas:
        saat_ini = sha(p)
        awal = state["sebelum"][str(p)]
        if saat_ini == state["tertahan"][str(p)]["sha"]:
            salinan = siklus / awal["salinan"]
            _biasa(salinan, "salinan_sebelum", uid_kit)
            if sha(salinan) != awal["sha"]:
                raise Ditolak("salinan_sebelum_rusak")
            aksi[p] = salinan.read_bytes()
        elif saat_ini == awal["sha"]:
            continue
        else:
            raise Ditolak("berubah_di_luar_skrip_" + p.name)
    if not terapkan:
        lapor(f"[akses] DRY-RUN: akan memulihkan {len(aksi)} berkas dan reload Caddy; tidak ada yang ditulis")
        return KELUAR_OK
    if caddy in aksi:
        _validasi_caddy_tertahan(runner, aksi[caddy], root)
    runner = _pascatulis(runner)
    try:
        if caddy in aksi:
            tulis_atomik(caddy, aksi[caddy], infos[caddy])
        for p in crons:
            if p in aksi:
                tulis_atomik(p, aksi[p], infos[p])
        for p, isi in aksi.items():
            if sha(p) != state["sebelum"][str(p)]["sha"]:
                raise Gagal("hash_setelah_pulih_tidak_cocok")
        _reload(runner)
    except (OSError, Gagal) as galat:
        raise Gagal(str(galat) if isinstance(galat, Gagal) else type(galat).__name__)
    _simpan_json(akses / "state.json", {**state, "status": "terbuka", "dibuka": int(time.time())})
    lapor("[akses] TERBUKA: Caddy dan cron dipulihkan persis seperti sebelum tahan. Container TIDAK dijalankan.")
    return KELUAR_OK


def jalankan(aksi, root, terapkan, caddy=CADDY, crons=CRONS, kontainer=KONTAINER, runner=_jalankan,
             tidur=time.sleep, lapor=print, jeda=JEDA_DETIK, uid_kit=UID_PEMILIK_KIT):
    try:
        if aksi == "tahan":
            return tahan(root, caddy, crons, kontainer, terapkan, runner, tidur, lapor, jeda, uid_kit)
        return buka(root, caddy, crons, terapkan, runner, lapor, uid_kit)
    except Ditolak as galat:
        lapor(f"[akses] DITOLAK alasan={galat}")
        return KELUAR_DITOLAK
    except Gagal as galat:
        lapor(f"[akses] GAGAL alasan={galat}; {PESAN_SEBAGIAN} (aman diulang; 'tahan' juga idempoten).")
        return KELUAR_GAGAL


def main(argv=None, **kw):
    ap = argparse.ArgumentParser(description="Tahan/buka Caddy + cron tanpa bundle (dry-run bawaan).")
    ap.add_argument("aksi", choices=("tahan", "buka"))
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--terapkan", action="store_true")
    args = ap.parse_args(argv)
    return jalankan(args.aksi, args.root, args.terapkan, **kw)


if __name__ == "__main__":
    sys.exit(main())

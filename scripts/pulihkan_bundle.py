#!/usr/bin/env python3
"""Pulihkan SEMUA state durable dari bundle admin5 (rollback pasca-migrasi; runbook rilis gabungan, G2).

Memulihkan lima berkas `latihan.db`, `admin-control.db`, `ai-control.db`, `pendamping.db`, `sandi.json` dari
`<root>/bundle/` ke `/opt/osn/data`. Hanya stdlib; tanpa shell. Dipakai operator di VPS saat aplikasi berhenti
dan hold (Caddy/cron) masih terpasang. Skrip ini TIDAK menghentikan/menjalankan container, tidak membuka hold, dan
tidak menyentuh `riset-konsumen.db` (retensi dan backup terpisah; tidak diubah rilis ini).

Pemakaian (dry-run bawaan; tulis hanya dengan --terapkan):
    python3 -B pulihkan_bundle.py --root /opt/osn/cadangan/<kit>
    python3 -B pulihkan_bundle.py --root /opt/osn/cadangan/<kit> --terapkan

Urutan: (1) verifikasi SEMUA berkas bundle (hash dari `backup.json`, integrity/FK untuk SQLite, JSON untuk sandi),
kondisi data, dan tidak ada penulis aktif; satu saja gagal = tidak ada berkas yang ditulis. (2) Hanya dengan
--terapkan: kunci `.sandi.json.lock`, salin berkas live yang akan ditimpa ke `<root>/pra-pulih-<waktu>/`, lalu
per berkas tulis tmp -> verifikasi hash -> fsync -> hapus -wal/-shm -> rename atomik -> fsync direktori -> verifikasi ulang.
CAKUPAN: persis lima berkas bundle admin5. DB lain di /opt/osn/data (mis. jadwal-private.db, guru-*.db, sakelar.db,
lomba-contoh.db, tautan-ortu.db, kurikulum.db, cetakan*.db, riset-konsumen.db) TIDAK ada di bundle, jadi TIDAK dikembalikan
skrip ini; berkas hasil sapuan retensi (bukti transfer, contoh soal Lomba) juga tidak bisa dikembalikan dari DB.
Keluaran hanya agregat (nama berkas, ukuran, potongan hash); tanpa isi data.

Kode keluar: 0 sukses (atau dry-run lulus); 1 ditolak sebelum menulis apa pun; 2 gagal di tengah penulisan
(berkas sebelum yang gagal sudah dipulihkan, sisanya utuh; perbaiki penyebab lalu ulangi — aman diulang).
"""
import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import sqlite3
import stat
import subprocess
import sys
import time
from pathlib import Path

BERKAS_DB = ("latihan.db", "admin-control.db", "ai-control.db", "pendamping.db")
BERKAS = (*BERKAS_DB, "sandi.json")
EKOR_WAL = ("-wal", "-shm")
DATA_BAWAAN = Path("/opt/osn/data")
KONTAINER_BAWAAN = "osn-mesin"
BERKAS_KUNCI = ".sandi.json.lock"
STATUS_BERHENTI = "exited|false"
FORMAT_STATE = "{{.State.Status}}|{{.State.Running}}"
BATAS_DOCKER_DETIK = 30
BATAS_BACKUP_JSON = 65536
POLA_SHA = re.compile(r"[0-9a-f]{64}")
KUNCI_BACKUP = {"bundle_id", "cutoff", "files"}
MODE_BARU = 0o600
KELUAR_OK, KELUAR_DITOLAK, KELUAR_GAGAL_TULIS = 0, 1, 2


class Ditolak(Exception):
    """Alasan berupa konstanta pendek; tidak pernah memuat isi data."""


def sha256_berkas(jalur):
    h = hashlib.sha256()
    with open(jalur, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def _berkas_biasa(jalur, alasan):
    """lstat: harus berkas biasa, bukan symlink, satu hardlink."""
    try:
        info = os.lstat(jalur)
    except FileNotFoundError:
        raise Ditolak(alasan + "_hilang")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise Ditolak(alasan + "_bukan_berkas_biasa")
    return info


def baca_backup(root):
    jalur = root / "backup.json"
    _berkas_biasa(jalur, "backup_json")
    fd = os.open(jalur, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        mentah = f.read(BATAS_BACKUP_JSON + 1)
    if len(mentah) > BATAS_BACKUP_JSON:
        raise Ditolak("backup_json_terlalu_besar")
    try:
        isi = json.loads(mentah.decode("utf-8"))
    except ValueError:
        raise Ditolak("backup_json_tidak_sah")
    if not isinstance(isi, dict) or set(isi) != KUNCI_BACKUP:
        raise Ditolak("backup_json_kunci_tidak_sah")
    berkas = isi["files"]
    if (not isinstance(isi["bundle_id"], str) or not isinstance(berkas, dict)
            or set(berkas) != set(BERKAS)
            or not all(isinstance(v, str) and POLA_SHA.fullmatch(v) for v in berkas.values())):
        raise Ditolak("backup_json_berkas_tidak_sah")
    return isi["bundle_id"], isi["cutoff"], dict(berkas)


def periksa_sqlite(jalur):
    """Baca-saja dan immutable: tidak membuat -wal/-shm di bundle maupun di data."""
    try:
        with contextlib.closing(sqlite3.connect(jalur.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as kon:
            hasil = kon.execute("PRAGMA integrity_check").fetchall()
            if hasil != [("ok",)]:
                raise Ditolak("sqlite_integrity_gagal")
            if kon.execute("PRAGMA foreign_key_check").fetchall():
                raise Ditolak("sqlite_fk_gagal")
    except sqlite3.Error:
        raise Ditolak("sqlite_tidak_terbaca")


def periksa_sandi(jalur):
    try:
        isi = json.loads(jalur.read_bytes().decode("utf-8"))
    except ValueError:
        raise Ditolak("sandi_json_tidak_sah")
    if not isinstance(isi, dict):
        raise Ditolak("sandi_json_bukan_objek")


def periksa_bundle(root, hash_harapan):
    folder = root / "bundle"
    if not folder.is_dir() or folder.is_symlink():
        raise Ditolak("bundle_hilang")
    for nama in BERKAS:
        jalur = folder / nama
        _berkas_biasa(jalur, "bundle_" + nama)
        if sha256_berkas(jalur) != hash_harapan[nama]:
            raise Ditolak("hash_tidak_cocok_" + nama)
        if nama == "sandi.json":
            periksa_sandi(jalur)
        else:
            periksa_sqlite(jalur)
    return folder


def periksa_data(data):
    """Direktori data valid; tiap target ada (berkas biasa) atau belum ada; harus ada satu acuan pemilik."""
    if not data.is_dir() or data.is_symlink():
        raise Ditolak("data_bukan_direktori")
    ada = {}
    for nama in BERKAS:
        try:
            info = _berkas_biasa(data / nama, "target_" + nama)
        except Ditolak as galat:
            if str(galat).endswith("_hilang"):
                continue
            raise
        ada[nama] = info
    for nama in BERKAS_DB:
        if os.path.lexists(data / (nama + "-journal")):
            raise Ditolak("journal_panas_" + nama)
    if not ada:
        raise Ditolak("tanpa_acuan_pemilik")
    acuan = ada.get("latihan.db") or next(iter(ada.values()))
    return {nama: (i.st_uid, i.st_gid, stat.S_IMODE(i.st_mode)) for nama, i in ada.items()}, (acuan.st_uid, acuan.st_gid)


POLA_TMP_YATIM = re.compile(r"\.(?:" + "|".join(re.escape(n) for n in BERKAS) + r")\.pulih-[0-9a-f]{16}")
PETUNJUK = {
    "journal_panas_": "Ada berkas -journal (transaksi SQLite terputus) di data. Skrip menolak agar journal itu tidak "
                      "dimainkan ke DB hasil restore. Putuskan manual: arsipkan/pindahkan berkas itu, lalu ulangi.",
}


def tmp_yatim(data):
    """Tmp `.<berkas>.pulih-<16 hex>` milik skrip ini yang tertinggal (mis. SIGHUP). Hanya berkas biasa."""
    return sorted(p for p in data.iterdir() if POLA_TMP_YATIM.fullmatch(p.name) and stat.S_ISREG(os.lstat(p).st_mode))


def _menyentuh(sumber, data):
    data_s = str(data).rstrip("/")
    if sumber == "/":
        return True
    s = sumber.rstrip("/")
    return bool(s) and (s == data_s or s.startswith(data_s + "/") or data_s.startswith(s + "/"))


def _jalankan(argv):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=BATAS_DOCKER_DETIK)
    except FileNotFoundError:
        raise Ditolak("docker_tidak_tersedia")
    except subprocess.TimeoutExpired:
        raise Ditolak("docker_tidak_menjawab")
    return r.returncode, r.stdout, r.stderr


def periksa_penulis(runner, kontainer, data):
    """Fail-closed: aplikasi harus berhenti (atau kontainernya tidak ada) dan tidak ada kontainer lain memegang data."""
    rc, keluar, galat = runner(["docker", "inspect", "--format", FORMAT_STATE, kontainer])
    if rc == 0:
        if keluar.strip() != STATUS_BERHENTI:
            raise Ditolak("kontainer_belum_berhenti")
    elif "No such object" not in keluar + galat:
        raise Ditolak("status_kontainer_tidak_pasti")
    rc, keluar, _ = runner(["docker", "ps", "-q"])
    if rc != 0:
        raise Ditolak("daftar_kontainer_gagal")
    ids = keluar.split()
    if not ids:
        return
    rc, keluar, _ = runner(["docker", "inspect", *ids])
    if rc != 0:
        raise Ditolak("mount_kontainer_gagal")
    try:
        info = json.loads(keluar)
    except ValueError:
        raise Ditolak("mount_kontainer_tidak_sah")
    if any(_menyentuh(m.get("Source", ""), data) for c in info for m in c.get("Mounts", [])):
        raise Ditolak("penulis_lain_aktif")


@contextlib.contextmanager
def kunci_penulis(data):
    """flock tak-menunggu pada sidecar yang dipakai penulis sandi.json — HANYA bila berkasnya sudah ada.

    Tidak pernah membuat berkas kunci: dibuat sebagai root (0600) ia akan memblokir aplikasi (uid container)
    pada transaksi sandi.json. Tanpa kunci, container yang sudah mati (guard periksa_penulis) menjamin tak ada penulis."""
    jalur = data / BERKAS_KUNCI
    bendera = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        fd = os.open(jalur, bendera)
    except FileNotFoundError:
        yield
        return
    except OSError:
        raise Ditolak("kunci_tidak_bisa_dibuka")
    with os.fdopen(fd, "a+b") as berkas:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise Ditolak("kunci_bukan_berkas_biasa")
        try:
            fcntl.flock(berkas, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Ditolak("sandi_terkunci_penulis_lain")
        yield


def _fsync_direktori(jalur):
    fd = os.open(jalur, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def arsip_pra_pulih(root, data, stempel):
    """Salinan mentah berkas live (dan -wal/-shm) yang akan ditimpa, supaya pemulihan ini sendiri bisa dibatalkan."""
    tujuan = root / ("pra-pulih-" + stempel)
    tujuan.mkdir(mode=0o700)
    jumlah = 0
    for nama in BERKAS:
        for ekor in ("", *EKOR_WAL):
            sumber = data / (nama + ekor)
            try:
                fd = os.open(sumber, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            except OSError:
                continue  # tidak ada, symlink (ELOOP), atau tak terbaca: tidak diikuti dan tidak diarsipkan
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                os.close(fd)
                continue
            with os.fdopen(fd, "rb") as masuk, open(tujuan / sumber.name, "xb") as keluar:
                shutil.copyfileobj(masuk, keluar)
                keluar.flush()
                os.fsync(keluar.fileno())
            os.chmod(tujuan / sumber.name, 0o600)
            jumlah += 1
    _fsync_direktori(tujuan)
    return tujuan, jumlah


def tulis_atomik(sumber, target, hash_harapan, pemilik, mode):
    """tmp (O_EXCL) -> verifikasi hash salinan -> fsync -> buang -wal/-shm -> rename -> fsync direktori."""
    tmp = target.with_name("." + target.name + ".pulih-" + secrets.token_hex(8))
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, MODE_BARU)
        with os.fdopen(fd, "wb") as keluar, open(sumber, "rb") as masuk:
            shutil.copyfileobj(masuk, keluar)
            keluar.flush()
            os.fchown(keluar.fileno(), pemilik[0], pemilik[1])  # lewat fd: tmp tidak bisa dibelokkan symlink
            os.fchmod(keluar.fileno(), mode)
            os.fsync(keluar.fileno())
        if sha256_berkas(tmp) != hash_harapan:
            raise Ditolak("salinan_tmp_hash_berubah")
        for ekor in EKOR_WAL:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(target.with_name(target.name + ekor))
        os.replace(tmp, target)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        raise
    _fsync_direktori(target.parent)


def _verifikasi(root, data, kontainer, runner):
    bundle_id, cutoff, hash_harapan = baca_backup(root)
    folder = periksa_bundle(root, hash_harapan)
    pemilik_ada, acuan = periksa_data(data)
    periksa_penulis(runner, kontainer, data)
    with kunci_penulis(data):
        pass
    return {"bundle_id": bundle_id, "cutoff": cutoff, "hash": hash_harapan, "folder": folder,
            "pemilik_ada": pemilik_ada, "acuan": acuan}


def _terapkan(rencana, root, data, kontainer, runner, lapor, stempel):
    with kunci_penulis(data):
        periksa_penulis(runner, kontainer, data)
        yatim = tmp_yatim(data)
        for jalur in yatim:
            os.unlink(jalur)
        if yatim:
            lapor(f"[pulih] tmp_yatim_dibersihkan={len(yatim)}")
        try:
            arsip, jumlah = arsip_pra_pulih(root, data, stempel)
        except FileExistsError:
            raise Ditolak("pra_pulih_sudah_ada")
        except OSError:
            raise Ditolak("pra_pulih_gagal")
        lapor(f"[pulih] pra-pulih={arsip.name} berkas_disalin={jumlah}")
        for nama in BERKAS:
            pemilik_ada = rencana["pemilik_ada"].get(nama)
            pemilik = (pemilik_ada[0], pemilik_ada[1]) if pemilik_ada else rencana["acuan"]
            mode = pemilik_ada[2] if pemilik_ada else MODE_BARU
            sumber = rencana["folder"] / nama
            target = data / nama
            try:
                tulis_atomik(sumber, target, rencana["hash"][nama], pemilik, mode)
                if sha256_berkas(target) != rencana["hash"][nama]:
                    raise Ditolak("hasil_hash_tidak_cocok")
                if nama != "sandi.json":
                    periksa_sqlite(target)
            except (OSError, Ditolak) as galat:
                alasan = galat if isinstance(galat, Ditolak) else type(galat).__name__
                lapor(f"[pulih] GAGAL berkas={nama} alasan={alasan}. Berkas sebelum ini sudah dipulihkan; berkas ini "
                      "dan sesudahnya tidak ditimpa, TETAPI -wal/-shm berkas ini mungkin sudah terhapus (salinan lengkap "
                      f"berkas live lama ada di {arsip.name}/). Perbaiki penyebab lalu ulangi perintah yang sama (aman diulang).")
                return KELUAR_GAGAL_TULIS
            lapor(f"[pulih] berkas={nama} status=dipulihkan ukuran={target.stat().st_size} "
                  f"sha256={rencana['hash'][nama][:12]}")
    lapor("[pulih] SELESAI semua berkas dipulihkan dan diverifikasi ulang. Hold/cron/container TIDAK diubah skrip ini.")
    return KELUAR_OK


def pulihkan(root, data, kontainer, terapkan, runner=_jalankan, lapor=print, sekarang=time.time):
    try:
        rencana = _verifikasi(root, data, kontainer, runner)
    except Ditolak as galat:
        lapor(f"[pulih] DITOLAK alasan={galat} tidak_ada_berkas_ditulis=ya")
        for awalan, teks in PETUNJUK.items():
            if str(galat).startswith(awalan):
                lapor("[pulih] " + teks)
        return KELUAR_DITOLAK
    lapor(f"[pulih] bundle_id={rencana['bundle_id']} berkas={len(BERKAS)} verifikasi=lulus "
          f"mode={'terapkan' if terapkan else 'dry-run'}")
    for nama in BERKAS:
        lapor(f"[pulih] berkas={nama} sha256={rencana['hash'][nama][:12]} status=terverifikasi")
    yatim = tmp_yatim(data)
    if yatim:
        lapor(f"[pulih] tmp_yatim={len(yatim)} (milik skrip ini; dibersihkan saat --terapkan)")
    if not terapkan:
        lapor("[pulih] DRY-RUN selesai: tidak ada yang ditulis. Ulangi dengan --terapkan untuk memulihkan.")
        return KELUAR_OK
    try:
        return _terapkan(rencana, root, data, kontainer, runner, lapor,
                         time.strftime("%Y%m%dT%H%M%S", time.gmtime(sekarang())))
    except Ditolak as galat:
        lapor(f"[pulih] DITOLAK alasan={galat} tidak_ada_berkas_ditulis=ya")
        return KELUAR_DITOLAK


def main(argv=None, runner=_jalankan, lapor=print):
    ap = argparse.ArgumentParser(description="Pulihkan lima berkas durable dari bundle admin5 (dry-run bawaan).")
    ap.add_argument("--root", required=True, type=Path, help="folder kit berisi backup.json dan bundle/")
    ap.add_argument("--data", type=Path, default=DATA_BAWAAN)
    ap.add_argument("--kontainer", default=KONTAINER_BAWAAN)
    ap.add_argument("--terapkan", action="store_true", help="tulis sungguhan (tanpa ini hanya verifikasi)")
    args = ap.parse_args(argv)
    return pulihkan(args.root, args.data, args.kontainer, args.terapkan, runner=runner, lapor=lapor)


if __name__ == "__main__":
    sys.exit(main())

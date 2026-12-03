#!/usr/bin/env python3
"""Pulihkan state durable dari bundle admin5 (+ snapshot pelengkap DB non-bundle) (rollback pasca-migrasi; runbook rilis gabungan, G2).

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
CAKUPAN mode bawaan: persis lima berkas bundle admin5. DB lain di /opt/osn/data (mis. jadwal-private.db, guru-*.db,
sakelar.db, lomba-contoh.db, tautan-ortu.db, kurikulum.db, cetakan*.db, riset-konsumen.db) tidak ada di bundle. Untuk itu
ada snapshot pelengkap (dibuat SETELAH hold, container mati; dry-run bawaan):
    python3 -B pulihkan_bundle.py --root <kit> --buat-pelengkap [--terapkan]   # -> <kit>/pelengkap/ + manifest.json
    python3 -B pulihkan_bundle.py --root <kit> --pelengkap [--hanya a.db,b.db] [--terapkan]   # pulihkan dari snapshot itu
riset-konsumen.db DIKECUALIKAN (retensi/backup sendiri; DB_DIKECUALIKAN): tidak disalin, ditolak di manifest dan --hanya.
Snapshot memakai sqlite backup() dari sumber mode=ro (konsisten, -wal ikut terbaca) dan menolak symlink, nama DB aneh,
dan -journal panas. Restore pelengkap memakai guard yang sama dengan bundle (hash manifest, integrity/FK, container mati,
tmp yatim, arsip pra-pulih) dan melaporkan *.db live yang TIDAK tercakup. Berkas hasil sapuan retensi (bukti transfer,
contoh soal Lomba) tetap tidak bisa dikembalikan dari DB.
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
DIR_PELENGKAP = "pelengkap"
# DB riset konsumen punya retensi dan backup sendiri (CLAUDE.md §7); rilis ini tidak mengubahnya, jadi tidak ikut snapshot
# pelengkap, tidak boleh ada di manifest, dan tidak boleh disebut di --hanya.
DB_DIKECUALIKAN = frozenset({"riset-konsumen.db"})
POLA_NAMA_DB = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.db")
KUNCI_MANIFEST = {"snapshot_id", "cutoff", "files"}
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


def _baca_json_kecil(jalur, awalan):
    _berkas_biasa(jalur, awalan)
    fd = os.open(jalur, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as f:
        mentah = f.read(BATAS_BACKUP_JSON + 1)
    if len(mentah) > BATAS_BACKUP_JSON:
        raise Ditolak(awalan + "_terlalu_besar")
    try:
        return json.loads(mentah.decode("utf-8"))
    except ValueError:
        raise Ditolak(awalan + "_tidak_sah")


def nama_pelengkap_sah(nama):
    """Nama .db polos (tanpa path), bukan salah satu dari lima berkas bundle, dan bukan DB yang dikecualikan."""
    return (isinstance(nama, str) and POLA_NAMA_DB.fullmatch(nama) is not None
            and nama not in BERKAS and nama not in DB_DIKECUALIKAN)


def baca_manifest_pelengkap(root):
    """Manifest snapshot pelengkap: DB non-bundle. Nama lolos nama_pelengkap_sah (bukan bundle, bukan DB dikecualikan)."""
    isi = _baca_json_kecil(root / DIR_PELENGKAP / "manifest.json", "manifest_pelengkap")
    if not isinstance(isi, dict) or set(isi) != KUNCI_MANIFEST:
        raise Ditolak("manifest_pelengkap_kunci_tidak_sah")
    berkas = isi["files"]
    if (not isinstance(isi["snapshot_id"], str) or not isinstance(berkas, dict)
            or not all(nama_pelengkap_sah(n) and isinstance(v, str) and POLA_SHA.fullmatch(v) for n, v in berkas.items())):
        raise Ditolak("manifest_pelengkap_berkas_tidak_sah")
    return isi["snapshot_id"], isi["cutoff"], dict(berkas)


def baca_backup(root):
    isi = _baca_json_kecil(root / "backup.json", "backup_json")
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


def periksa_himpunan(root, nama_folder, hash_harapan, urutan):
    folder = root / nama_folder
    if not folder.is_dir() or folder.is_symlink():
        raise Ditolak(nama_folder + "_hilang")
    for nama in urutan:
        jalur = folder / nama
        _berkas_biasa(jalur, nama_folder + "_" + nama)
        if sha256_berkas(jalur) != hash_harapan[nama]:
            raise Ditolak("hash_tidak_cocok_" + nama)
        if nama == "sandi.json":
            periksa_sandi(jalur)
        else:
            periksa_sqlite(jalur)
    return folder


def periksa_bundle(root, hash_harapan):
    return periksa_himpunan(root, "bundle", hash_harapan, BERKAS)


def periksa_data(data, urutan=BERKAS):
    """Direktori data valid; tiap target ada (berkas biasa) atau belum ada; harus ada satu acuan pemilik."""
    if not data.is_dir() or data.is_symlink():
        raise Ditolak("data_bukan_direktori")
    if not urutan:
        return {}, None
    ada = {}
    for nama in urutan:
        try:
            info = _berkas_biasa(data / nama, "target_" + nama)
        except Ditolak as galat:
            if str(galat).endswith("_hilang"):
                continue
            raise
        ada[nama] = info
    for nama in urutan:
        if nama != "sandi.json" and os.path.lexists(data / (nama + "-journal")):
            raise Ditolak("journal_panas_" + nama)
    acuan = ada.get("latihan.db") or next(iter(ada.values()), None)
    if acuan is None:  # mode pelengkap: tak satu pun target ada; pemilik mengikuti berkas bundle yang ada di data
        acuan = next((i for i in (_info_bila_ada(data / n) for n in BERKAS) if i is not None), None)
    if acuan is None:
        raise Ditolak("tanpa_acuan_pemilik")
    return {nama: (i.st_uid, i.st_gid, stat.S_IMODE(i.st_mode)) for nama, i in ada.items()}, (acuan.st_uid, acuan.st_gid)


def _info_bila_ada(jalur):
    try:
        info = os.lstat(jalur)
    except FileNotFoundError:
        return None
    return info if stat.S_ISREG(info.st_mode) else None


PETUNJUK = {
    "pelengkap_sudah_ada": "Folder pelengkap/ sudah ada di kit; skrip tidak menimpanya. Pindahkan/ganti nama dulu bila ingin snapshot baru.",
    "journal_panas_": "Ada berkas -journal (transaksi SQLite terputus) di data. Skrip menolak agar journal itu tidak "
                      "dimainkan ke DB hasil restore. Putuskan manual: arsipkan/pindahkan berkas itu, lalu ulangi.",
}


def tmp_yatim(data, urutan=BERKAS):
    """Tmp `.<berkas>.pulih-<16 hex>` milik skrip ini yang tertinggal (mis. SIGHUP). Hanya berkas biasa."""
    if not urutan:
        return []
    pola = re.compile(r"\.(?:" + "|".join(re.escape(n) for n in urutan) + r")\.pulih-[0-9a-f]{16}")
    return sorted(p for p in data.iterdir() if pola.fullmatch(p.name) and stat.S_ISREG(os.lstat(p).st_mode))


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
    elif "no such object" not in (keluar + galat).lower():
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


def arsip_pra_pulih(root, data, stempel, urutan=BERKAS, awalan=""):
    """Salinan mentah berkas live (dan -wal/-shm) yang akan ditimpa, supaya pemulihan ini sendiri bisa dibatalkan."""
    tujuan = root / ("pra-pulih-" + awalan + stempel)
    tujuan.mkdir(mode=0o700)
    jumlah = 0
    for nama in urutan:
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


def _pilih_hanya(semua, hanya):
    """Himpunan pelengkap yang dipulihkan: semuanya, atau hanya nama pilihan (harus ada di snapshot)."""
    if hanya is None:
        return tuple(sorted(semua))
    for nama in hanya:
        if nama not in semua:
            raise Ditolak("hanya_tidak_ada_di_snapshot_" + nama)
    return tuple(sorted(hanya))


def _verifikasi(root, data, kontainer, runner, pelengkap=False, hanya=None):
    """Satu jalur untuk dua himpunan: bundle (lima berkas) atau pelengkap (DB non-bundle dari manifest)."""
    if pelengkap:
        id_himpunan, cutoff, semua = baca_manifest_pelengkap(root)
        urutan = _pilih_hanya(semua, hanya)
        hash_harapan = {nama: semua[nama] for nama in urutan}
        folder = periksa_himpunan(root, DIR_PELENGKAP, hash_harapan, urutan)
    else:
        id_himpunan, cutoff, hash_harapan = baca_backup(root)
        urutan = BERKAS
        folder = periksa_bundle(root, hash_harapan)
    pemilik_ada, acuan = periksa_data(data, urutan)
    periksa_penulis(runner, kontainer, data)
    with kunci_penulis(data):
        pass
    return {"id": id_himpunan, "cutoff": cutoff, "hash": hash_harapan, "folder": folder, "urutan": urutan,
            "pemilik_ada": pemilik_ada, "acuan": acuan, "pelengkap": pelengkap}


def _tulis_satu(rencana, nama, data):
    pemilik_ada = rencana["pemilik_ada"].get(nama)
    pemilik = (pemilik_ada[0], pemilik_ada[1]) if pemilik_ada else rencana["acuan"]
    mode = pemilik_ada[2] if pemilik_ada else MODE_BARU
    target = data / nama
    tulis_atomik(rencana["folder"] / nama, target, rencana["hash"][nama], pemilik, mode)
    if sha256_berkas(target) != rencana["hash"][nama]:
        raise Ditolak("hasil_hash_tidak_cocok")
    if nama != "sandi.json":
        periksa_sqlite(target)
    return target


def _terapkan(rencana, root, data, kontainer, runner, lapor, stempel):
    urutan = rencana["urutan"]
    with kunci_penulis(data):
        periksa_penulis(runner, kontainer, data)
        yatim = tmp_yatim(data, urutan)
        for jalur in yatim:
            os.unlink(jalur)
        if yatim:
            lapor(f"[pulih] tmp_yatim_dibersihkan={len(yatim)}")
        try:
            arsip, jumlah = arsip_pra_pulih(root, data, stempel, urutan, "pelengkap-" if rencana["pelengkap"] else "")
        except FileExistsError:
            raise Ditolak("pra_pulih_sudah_ada")
        except OSError:
            raise Ditolak("pra_pulih_gagal")
        lapor(f"[pulih] pra-pulih={arsip.name} berkas_disalin={jumlah}")
        for nama in urutan:
            try:
                target = _tulis_satu(rencana, nama, data)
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


def _lapor_petunjuk(galat, lapor, awalan_log):
    for awalan, teks in PETUNJUK.items():
        if str(galat).startswith(awalan):
            lapor(awalan_log + teks)


def db_tidak_tercakup(data, urutan):
    """Nama *.db di data yang tidak termasuk lima berkas bundle maupun himpunan pelengkap ini (agregat nama saja)."""
    return sorted(p.name for p in data.iterdir() if p.name.endswith(".db") and p.name not in BERKAS
                  and p.name not in urutan)


def _lapor_rencana(rencana, data, lapor, terapkan):
    urutan = rencana["urutan"]
    if rencana["pelengkap"]:
        lapor(f"[pulih] pelengkap snapshot_id={rencana['id']} berkas={len(urutan)} verifikasi=lulus "
              f"mode={'terapkan' if terapkan else 'dry-run'}")
        sisa = db_tidak_tercakup(data, urutan)
        lapor(f"[pulih] db_live_tidak_tercakup={len(sisa)} {' '.join(sisa)}".rstrip())
    else:
        lapor(f"[pulih] bundle_id={rencana['id']} berkas={len(urutan)} verifikasi=lulus "
              f"mode={'terapkan' if terapkan else 'dry-run'}")
    for nama in urutan:
        lapor(f"[pulih] berkas={nama} sha256={rencana['hash'][nama][:12]} status=terverifikasi")
    yatim = tmp_yatim(data, urutan)
    if yatim:
        lapor(f"[pulih] tmp_yatim={len(yatim)} (milik skrip ini; dibersihkan saat --terapkan)")


def pulihkan(root, data, kontainer, terapkan, runner=_jalankan, lapor=print, sekarang=time.time, pelengkap=False,
             hanya=None):
    try:
        rencana = _verifikasi(root, data, kontainer, runner, pelengkap, hanya)
    except Ditolak as galat:
        lapor(f"[pulih] DITOLAK alasan={galat} tidak_ada_berkas_ditulis=ya")
        _lapor_petunjuk(galat, lapor, "[pulih] ")
        return KELUAR_DITOLAK
    _lapor_rencana(rencana, data, lapor, terapkan)
    if not terapkan:
        lapor("[pulih] DRY-RUN selesai: tidak ada yang ditulis. Ulangi dengan --terapkan untuk memulihkan.")
        return KELUAR_OK
    try:
        return _terapkan(rencana, root, data, kontainer, runner, lapor,
                         time.strftime("%Y%m%dT%H%M%S", time.gmtime(sekarang())))
    except Ditolak as galat:
        lapor(f"[pulih] DITOLAK alasan={galat} tidak_ada_berkas_ditulis=ya")
        return KELUAR_DITOLAK


def daftar_db_pelengkap(data):
    """*.db reguler di data selain lima berkas bundle. Fail-closed: symlink/bukan-berkas/nama aneh/journal panas ditolak."""
    if not data.is_dir() or data.is_symlink():
        raise Ditolak("data_bukan_direktori")
    nama_db = sorted(p.name for p in data.iterdir() if p.name.endswith(".db") and p.name not in BERKAS
                     and p.name not in DB_DIKECUALIKAN)
    for nama in nama_db:
        if not POLA_NAMA_DB.fullmatch(nama):
            raise Ditolak("nama_db_tidak_didukung")
        _berkas_biasa(data / nama, "db_" + nama)
        if os.path.lexists(data / (nama + "-journal")):
            raise Ditolak("journal_panas_" + nama)
    return tuple(nama_db)


def _salin_konsisten(sumber, tujuan):
    """sqlite backup() dari sumber mode=ro (bukan immutable: -wal ikut terbaca) ke berkas baru; verifikasi; fsync; sha."""
    src = sqlite3.connect(f"file:{sumber}?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(tujuan)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    os.chmod(tujuan, MODE_BARU)
    periksa_sqlite(tujuan)
    fd = os.open(tujuan, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
    return sha256_berkas(tujuan)


def _tulis_manifest(folder, isi):
    tmp = folder / ".manifest.json.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, MODE_BARU)
    with os.fdopen(fd, "w") as f:
        json.dump(isi, f, sort_keys=True, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, folder / "manifest.json")
    _fsync_direktori(folder)


def _buat_isi(root, data, nama_db, runner, kontainer, lapor, sekarang):
    folder = root / DIR_PELENGKAP
    folder.mkdir(mode=0o700)
    hasil = {}
    try:
        with kunci_penulis(data):
            periksa_penulis(runner, kontainer, data)
            for nama in nama_db:
                hasil[nama] = _salin_konsisten(data / nama, folder / nama)
                lapor(f"[pelengkap] berkas={nama} status=disalin sha256={hasil[nama][:12]}")
        _tulis_manifest(folder, {"snapshot_id": secrets.token_hex(8), "files": hasil,
                                 "cutoff": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(sekarang()))})
        periksa_himpunan(root, DIR_PELENGKAP, hasil, tuple(nama_db))
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return hasil


def buat_pelengkap(root, data, kontainer, terapkan, runner=_jalankan, lapor=print, sekarang=time.time):
    """Snapshot konsisten SEMUA *.db non-bundle di data ke <root>/pelengkap/ + manifest sha256 (dry-run bawaan)."""
    try:
        nama_db = daftar_db_pelengkap(data)
        periksa_penulis(runner, kontainer, data)
        if os.path.lexists(root / DIR_PELENGKAP):
            raise Ditolak("pelengkap_sudah_ada")
    except Ditolak as galat:
        lapor(f"[pelengkap] DITOLAK alasan={galat} tidak_ada_berkas_ditulis=ya")
        _lapor_petunjuk(galat, lapor, "[pelengkap] ")
        return KELUAR_DITOLAK
    lapor(f"[pelengkap] db_non_bundle={len(nama_db)} {' '.join(nama_db)}".rstrip())
    if not terapkan:
        lapor("[pelengkap] DRY-RUN selesai: tidak ada yang ditulis. Ulangi dengan --terapkan untuk membuat snapshot.")
        return KELUAR_OK
    try:
        hasil = _buat_isi(root, data, nama_db, runner, kontainer, lapor, sekarang)
    except (OSError, sqlite3.Error, Ditolak) as galat:
        alasan = galat if isinstance(galat, Ditolak) else type(galat).__name__
        label = "DITOLAK" if isinstance(galat, Ditolak) else "GAGAL"
        lapor(f"[pelengkap] {label} alasan={alasan}; folder pelengkap dibuang, data live tidak disentuh. Perbaiki lalu ulangi.")
        return KELUAR_GAGAL_TULIS if not isinstance(galat, Ditolak) else KELUAR_DITOLAK
    lapor(f"[pelengkap] SELESAI berkas={len(hasil)} manifest={DIR_PELENGKAP}/manifest.json. "
          "Salin folder ini ke lokal (fetch) dan cocokkan hash sebelum cutover.")
    return KELUAR_OK


def _urai_hanya(ap, args):
    if args.hanya is None:
        return None
    if not args.pelengkap:
        ap.error("--hanya hanya berlaku bersama --pelengkap")
    nama = tuple(sorted({n.strip() for n in args.hanya.split(",")}))
    if not nama or not all(nama_pelengkap_sah(n) for n in nama):
        ap.error("--hanya harus berisi nama .db polos non-bundle (bukan riset-konsumen.db) dipisah koma")
    return nama


def main(argv=None, runner=_jalankan, lapor=print):
    ap = argparse.ArgumentParser(description="Pulihkan lima berkas durable dari bundle admin5, atau buat/pulihkan "
                                 "snapshot pelengkap DB non-bundle (dry-run bawaan).")
    ap.add_argument("--root", required=True, type=Path, help="folder kit berisi backup.json dan bundle/")
    ap.add_argument("--data", type=Path, default=DATA_BAWAAN)
    ap.add_argument("--kontainer", default=KONTAINER_BAWAAN)
    ap.add_argument("--terapkan", action="store_true", help="tulis sungguhan (tanpa ini hanya verifikasi)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--buat-pelengkap", action="store_true", help="buat snapshot semua *.db non-bundle ke <root>/pelengkap/")
    mode.add_argument("--pelengkap", action="store_true", help="pulihkan DB non-bundle dari <root>/pelengkap/")
    ap.add_argument("--hanya", help="dengan --pelengkap: pulihkan hanya DB ini (nama1.db,nama2.db); lainnya tidak disentuh")
    args = ap.parse_args(argv)
    hanya = _urai_hanya(ap, args)
    if args.buat_pelengkap:
        return buat_pelengkap(args.root, args.data, args.kontainer, args.terapkan, runner=runner, lapor=lapor)
    return pulihkan(args.root, args.data, args.kontainer, args.terapkan, runner=runner, lapor=lapor,
                    pelengkap=args.pelengkap, hanya=hanya)


if __name__ == "__main__":
    sys.exit(main())

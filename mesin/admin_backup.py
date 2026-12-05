"""Validator dan rehearsal lokal untuk bundle backup admin-control.

Modul ini sengaja TIDAK mengambil backup produksi dan tidak mengklaim snapshot
lintas-file atomik. Operator harus menghentikan seluruh writer terlebih dahulu,
lalu memakai SQLite backup API/penyalinan auth di bawah lock yang sesuai. Helper
ini hanya membuat manifest dari salinan yang sudah ada, memvalidasinya, dan
menguji migrasi pada turunan sementara.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import stat
import tempfile
from typing import Mapping, Optional, Tuple


VERSI_MANIFEST = 1
NAMA_MANIFEST = "manifest.json"
BERKAS_WAJIB = {
    "belajar": "latihan.db",
    "auth": "sandi.json",
    "admin": "admin-control.db",
    "ai": "ai-control.db",
    "pendamping": "pendamping.db",
}
BERKAS_TERLARANG = frozenset((
    "sesi.json", "admin-drafts.db", "transient.db",
))
VERSI_TARGET = {
    "admin": 7,
    "ai": 2,
    "transient": 2,
}
_HASH = re.compile(r"^[0-9a-f]{64}$")
_ID_BUNDLE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


class BackupTidakSah(RuntimeError):
    """Bundle tidak aman, tidak lengkap, atau gagal verifikasi."""


@dataclass(frozen=True)
class RingkasanBackup:
    bundle_id: str
    cutoff: int
    berkas: Tuple[str, ...]
    versi_admin: int
    versi_ai: int
    versi_pendamping: int
    revisi_auth_min: int
    revisi_auth_max: int
    operasi_admin_pending: int
    operasi_admin_uncertain: int
    perlu_rekonsiliasi: bool = False
    operasi_kuota_pending: int = 0
    operasi_kuota_unknown: int = 0
    skema_foto: bool = False
    operasi_foto_pending: int = 0
    operasi_foto_unknown: int = 0
    skema_registrasi_profil: bool = False
    operasi_registrasi_profil_pending: int = 0
    skema_dukungan: bool = False
    skema_sensor: bool = False
    skema_policy: bool = False
    skema_pesanan_transfer: Tuple[bool, bool, bool, bool] = (False, False, False, False)
    skema_kelas: bool = False
    skema_jadwal: bool = False
    skema_harga: bool = False
    skema_tagihan: bool = False
    skema_refund: bool = False
    skema_nominal: bool = False
    skema_pengembalian: bool = False


def _sha256(path: Path) -> str:
    sidik = hashlib.sha256()
    with path.open("rb") as sumber:
        for blok in iter(lambda: sumber.read(1024 * 1024), b""):
            sidik.update(blok)
    return sidik.hexdigest()


def _regular_privat(path: Path, *, direktori: bool = False) -> None:
    try:
        info = path.lstat()
    except OSError as galat:
        raise BackupTidakSah("artefak backup tidak tersedia") from galat
    jenis_sah = stat.S_ISDIR(info.st_mode) if direktori else stat.S_ISREG(info.st_mode)
    if not jenis_sah or (not direktori and info.st_nlink != 1):
        raise BackupTidakSah("artefak backup bukan file privat biasa")
    batas = 0o700 if direktori else 0o600
    if stat.S_IMODE(info.st_mode) & ~batas:
        raise BackupTidakSah("izin artefak backup terlalu longgar")


def _baca_json_ketat(path: Path):
    try:
        return json.loads(
            path.read_text(encoding="utf-8"),
            parse_constant=lambda nilai: (_ for _ in ()).throw(
                ValueError("konstanta JSON tidak sah")
            ),
            object_pairs_hook=_objek_tanpa_duplikat,
        )
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as galat:
        raise BackupTidakSah("JSON backup tidak sah") from galat


def _objek_tanpa_duplikat(pasangan):
    hasil = {}
    for kunci, nilai in pasangan:
        if kunci in hasil:
            raise ValueError("key JSON duplikat")
        hasil[kunci] = nilai
    return hasil


def _versi_sqlite(path: Path, *, tabel_wajib, tabel_dilarang=()) -> int:
    uri = path.resolve().as_uri() + "?mode=ro"
    try:
        kon = sqlite3.connect(uri, uri=True, timeout=5.0)
        try:
            if kon.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupTidakSah("integritas SQLite gagal")
            if kon.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise BackupTidakSah("foreign key SQLite gagal")
            tabel = {
                row[0] for row in kon.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            if not set(tabel_wajib) <= tabel:
                raise BackupTidakSah("schema SQLite tidak lengkap")
            if set(tabel_dilarang) & tabel:
                raise BackupTidakSah("schema SQLite belum sesuai versinya")
            return int(kon.execute("PRAGMA user_version").fetchone()[0])
        finally:
            kon.close()
    except sqlite3.Error as galat:
        raise BackupTidakSah("SQLite backup tidak dapat dibaca") from galat


def _versi_pendamping(path: Path) -> int:
    """Versi skema Pendamping dalam bundle. Sebelum tahap C tabelnya wajib ada; sesudah DROP tidak boleh ada."""
    import assistant_schema
    versi = _versi_sqlite(path, tabel_wajib=())
    if assistant_schema.VERSI_SEBELUM_DROP >= versi >= 1:
        return _versi_sqlite(path, tabel_wajib=("migrasi_pendamping", "chat", "operasi"))
    if versi == assistant_schema.VERSI_SKEMA:
        return _versi_sqlite(path, tabel_wajib=(), tabel_dilarang=assistant_schema.TABEL_TAHAP_C)
    raise BackupTidakSah("versi Pendamping backup tidak didukung")


def _revisi_auth(path: Path) -> Tuple[int, int]:
    data = _baca_json_ketat(path)
    if not isinstance(data, dict):
        raise BackupTidakSah("auth backup tidak sah")
    akun = data.get("akun")
    if akun is None and isinstance(data.get("pengguna"), str):
        akun = [data]
    if not isinstance(akun, list) or not akun:
        raise BackupTidakSah("auth backup tidak sah")
    # Pakai validator akun kanonis tanpa membuka/menulis storage aplikasi.
    import auth
    import admin_contracts
    try:
        auth._validasi_daftar_akun(akun, bentuk_multi="akun" in data)
        for key, receipt in data.get("operasi_admin", {}).items():
            parsed = admin_contracts.receipt_dari_dict(receipt)
            if parsed.operasi_id != key:
                raise ValueError("receipt tidak cocok")
    except (ValueError, TypeError, AttributeError):
        raise BackupTidakSah("metadata auth/receipt backup tidak sah") from None
    revisi = []
    id_terlihat = set()
    nama_terlihat = set()
    for item in akun:
        if not isinstance(item, dict):
            raise BackupTidakSah("auth backup tidak sah")
        nama = item.get("pengguna")
        identitas = item.get("id_akun")
        nilai = item.get("revisi_auth")
        if (
            type(nama) is not str or not nama.strip()
            or nama.strip().casefold() in nama_terlihat
            or type(identitas) is not str
            or re.fullmatch(r"akun_[0-9a-f]{32}", identitas) is None
            or identitas in id_terlihat
            or type(nilai) is not int or nilai < 0
            or type(item.get("garam")) is not str
            or re.fullmatch(r"[0-9a-f]{32}", item["garam"]) is None
            or type(item.get("kunci")) is not str
            or re.fullmatch(r"[0-9a-f]{64}", item["kunci"]) is None
            or type(item.get("iterasi")) is not int
            or item["iterasi"] < 1
        ):
            raise BackupTidakSah("auth backup tidak sah")
        nama_terlihat.add(nama.strip().casefold())
        id_terlihat.add(identitas)
        revisi.append(nilai)
    return min(revisi), max(revisi)


def _validasi_inventaris(akar: Path, *, dengan_manifest: bool) -> None:
    diizinkan = set(BERKAS_WAJIB.values())
    if dengan_manifest:
        diizinkan.add(NAMA_MANIFEST)
    try:
        aktual = {path.name for path in akar.iterdir()}
    except OSError as galat:
        raise BackupTidakSah("inventaris backup tidak tersedia") from galat
    if aktual != diizinkan:
        raise BackupTidakSah("inventaris backup tidak tepat")


def _validasi_nama_manifest(berkas) -> Mapping[str, Mapping[str, object]]:
    if not isinstance(berkas, dict) or set(berkas) != set(BERKAS_WAJIB):
        raise BackupTidakSah("daftar file backup tidak lengkap")
    for jenis, nama_harus in BERKAS_WAJIB.items():
        info = berkas[jenis]
        if not isinstance(info, dict) or set(info) != {"nama", "sha256", "ukuran"}:
            raise BackupTidakSah("metadata file backup tidak sah")
        nama = info["nama"]
        if (
            nama != nama_harus or Path(nama).name != nama
            or nama in BERKAS_TERLARANG
            or type(info["ukuran"]) is not int or info["ukuran"] <= 0
            or type(info["sha256"]) is not str
            or _HASH.fullmatch(info["sha256"]) is None
        ):
            raise BackupTidakSah("metadata file backup tidak sah")
    return berkas


def buat_manifest(bundle, *, bundle_id: str, cutoff: int) -> Path:
    """Tulis manifest atomik untuk salinan quiescent yang sudah dibuat caller."""
    if type(bundle_id) is not str or _ID_BUNDLE.fullmatch(bundle_id) is None:
        raise BackupTidakSah("bundle_id tidak sah")
    if type(cutoff) is not int or cutoff < 0:
        raise BackupTidakSah("cutoff tidak sah")
    akar = Path(bundle)
    _regular_privat(akar, direktori=True)
    if (akar / NAMA_MANIFEST).exists():
        raise BackupTidakSah("manifest backup sudah ada")
    if any((akar / nama).exists() for nama in BERKAS_TERLARANG):
        raise BackupTidakSah("state transient/sesi tidak boleh masuk backup")
    _validasi_inventaris(akar, dengan_manifest=False)
    isi = {}
    for jenis, nama in BERKAS_WAJIB.items():
        path = akar / nama
        _regular_privat(path)
        isi[jenis] = {
            "nama": nama,
            "sha256": _sha256(path),
            "ukuran": path.stat().st_size,
        }
    manifest = {
        "versi": VERSI_MANIFEST,
        "bundle_id": bundle_id,
        "cutoff": cutoff,
        # Prasyarat yang harus dibuktikan operator; helper tidak memegang writer.
        "coherence": "external_quiesce_required",
        "sessions_included": False,
        "transient_included": False,
        "berkas": isi,
    }
    sementara = akar / (
        ".%s.%s.%s.tmp" % (NAMA_MANIFEST, os.getpid(), secrets.token_hex(8))
    )
    try:
        fd = os.open(
            str(sementara), os.O_WRONLY | os.O_CREAT | os.O_EXCL
            | getattr(os, "O_CLOEXEC", 0), 0o600,
        )
        with os.fdopen(fd, "w", encoding="utf-8") as tujuan:
            json.dump(manifest, tujuan, sort_keys=True, separators=(",", ":"))
            tujuan.write("\n")
            tujuan.flush()
            os.fsync(tujuan.fileno())
        os.replace(str(sementara), str(akar / NAMA_MANIFEST))
        os.chmod(str(akar / NAMA_MANIFEST), 0o600)
        fd_direktori = os.open(str(akar), os.O_RDONLY)
        try:
            os.fsync(fd_direktori)
        finally:
            os.close(fd_direktori)
    finally:
        try:
            sementara.unlink()
        except FileNotFoundError:
            pass
    return akar / NAMA_MANIFEST


def validasi_bundle(bundle, *, bundle_id: Optional[str] = None) -> RingkasanBackup:
    """Validasi hash, schema, FK/integrity, auth revision, dan exclusion."""
    akar = Path(bundle)
    _regular_privat(akar, direktori=True)
    if any((akar / nama).exists() for nama in BERKAS_TERLARANG):
        raise BackupTidakSah("state transient/sesi tidak boleh masuk backup")
    _validasi_inventaris(akar, dengan_manifest=True)
    manifest_path = akar / NAMA_MANIFEST
    _regular_privat(manifest_path)
    manifest = _baca_json_ketat(manifest_path)
    wajib = {
        "versi", "bundle_id", "cutoff", "coherence", "sessions_included",
        "transient_included", "berkas",
    }
    if not isinstance(manifest, dict) or set(manifest) != wajib:
        raise BackupTidakSah("manifest backup tidak sah")
    if (
        manifest["versi"] != VERSI_MANIFEST
        or type(manifest["bundle_id"]) is not str
        or _ID_BUNDLE.fullmatch(manifest["bundle_id"]) is None
        or (bundle_id is not None and manifest["bundle_id"] != bundle_id)
        or type(manifest["cutoff"]) is not int or manifest["cutoff"] < 0
        or manifest["coherence"] != "external_quiesce_required"
        or manifest["sessions_included"] is not False
        or manifest["transient_included"] is not False
    ):
        raise BackupTidakSah("manifest backup tidak sah")
    berkas = _validasi_nama_manifest(manifest["berkas"])
    for info in berkas.values():
        path = akar / info["nama"]
        _regular_privat(path)
        if path.stat().st_size != info["ukuran"] or _sha256(path) != info["sha256"]:
            raise BackupTidakSah("hash/ukuran backup tidak cocok")
    versi_admin = _versi_sqlite(
        akar / BERKAS_WAJIB["admin"],
        tabel_wajib=("konfigurasi_pendaftaran", "operasi_admin", "audit_admin"),
    )
    versi_ai = _versi_sqlite(
        akar / BERKAS_WAJIB["ai"],
        tabel_wajib=("konfigurasi", "batas_fitur", "ledger"),
    )
    _versi_sqlite(
        akar / BERKAS_WAJIB["belajar"],
        tabel_wajib=("siswa", "sesi"),
    )
    versi_pendamping = _versi_pendamping(akar / BERKAS_WAJIB["pendamping"])
    if not 1 <= versi_admin <= 9:
        raise BackupTidakSah("versi admin backup tidak didukung")
    if not 1 <= versi_ai <= VERSI_TARGET["ai"]:
        raise BackupTidakSah("versi AI backup tidak didukung")
    # Schema-versi harus lengkap, bukan sekadar user_version yang cocok.
    if versi_admin in (4, 5):
        # V4/v5 belum mempunyai ledger v6; kontrak lama tetap diperiksa.
        # Tetap periksa kolom, bukan sekadar kehadiran nama tabel lama.
        import admin_store
        with sqlite3.connect((akar / BERKAS_WAJIB['admin']).resolve().as_uri() + '?mode=ro', uri=True) as kon:
            for tabel, wajib in admin_store._KOLOM_WAJIB.items():
                aktual = {r[1] for r in kon.execute('PRAGMA table_info(%s)' % tabel)}
                if not wajib <= aktual:
                    raise BackupTidakSah('schema admin backup tidak lengkap')
    if versi_admin == 6:
        import subscription_schema
        import subscription_store
        with sqlite3.connect((akar / BERKAS_WAJIB['admin']).resolve().as_uri() + '?mode=ro', uri=True) as kon:
            kon.row_factory = sqlite3.Row
            try:
                subscription_schema.validasi(kon)
                subscription_store.validasi_ledger(kon)
            except (ValueError, sqlite3.Error):
                raise BackupTidakSah('schema langganan backup tidak lengkap') from None
    skema_dukungan = False
    skema_sensor = False
    skema_policy = False
    skema_pesanan_transfer = (False, False, False, False)
    skema_kelas = False
    skema_jadwal = False
    skema_harga = False
    skema_tagihan = False
    skema_refund = False
    skema_nominal = False
    skema_pengembalian = False
    if versi_admin in (VERSI_TARGET['admin'], 8, 9):
        import admin_store
        import support_settings
        try:
            with admin_store.buka_baca(akar / BERKAS_WAJIB['admin']) as kon:
                import subscription_store
                subscription_store.validasi_ledger(kon)
                skema_dukungan = support_settings.validasi_schema(kon)
                import sensor_schema
                skema_sensor = sensor_schema.validasi(kon)
                import policy_schema
                skema_policy = policy_schema.validasi(kon)
                import admin_backup_pesanan
                skema_pesanan_transfer = admin_backup_pesanan.deteksi(kon)
                skema_kelas = admin_backup_pesanan.deteksi_kelas(kon)
                skema_jadwal = admin_backup_pesanan.deteksi_jadwal(kon)
                skema_harga = admin_backup_pesanan.deteksi_harga(kon)
                skema_tagihan = admin_backup_pesanan.deteksi_tagihan(kon)
                skema_refund = admin_backup_pesanan.deteksi_refund(kon)
                skema_nominal = admin_backup_pesanan.deteksi_nominal(kon)
                skema_pengembalian = admin_backup_pesanan.deteksi_pengembalian_kelas(kon)
                if versi_admin == 9:
                    import assistant_quota_store
                    assistant_quota_store.validasi_sumber(kon)
        except (RuntimeError, ValueError, sqlite3.Error):
            raise BackupTidakSah('schema admin backup tidak lengkap') from None
    minimum, maksimum = _revisi_auth(akar / BERKAS_WAJIB["auth"])
    admin_uri = (akar / BERKAS_WAJIB["admin"]).resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(admin_uri, uri=True) as kon:
        pending = int(kon.execute(
            "SELECT COUNT(*) FROM operasi_admin WHERE status='reserved'"
        ).fetchone()[0])
        uncertain = int(kon.execute(
            "SELECT COUNT(*) FROM operasi_admin WHERE status='uncertain'"
        ).fetchone()[0])
    kuota_pending = kuota_unknown = 0
    if versi_admin == 9:
        with sqlite3.connect(admin_uri, uri=True) as kon:
            kuota_pending = kon.execute("SELECT COUNT(*) FROM kuota_pendamping_operasi WHERE status='reserved'").fetchone()[0]
            kuota_unknown = kon.execute("SELECT COUNT(*) FROM kuota_pendamping_operasi WHERE status='unknown'").fetchone()[0]
    billing = False
    if versi_admin >= 6:
        # Restore bukan izin transaksi baru; cutoff provider harus direkonsiliasi.
        with sqlite3.connect(admin_uri, uri=True) as kon:
            billing = bool(kon.execute('SELECT 1 FROM langganan_invoice LIMIT 1').fetchone())
            if versi_admin >= 8:
                billing = billing or bool(kon.execute('SELECT 1 FROM paket_invoice LIMIT 1').fetchone())
    _validasi_link_receipt(akar)
    _validasi_pilot(akar / BERKAS_WAJIB['belajar'])
    belajar_path = akar / BERKAS_WAJIB['belajar']
    skema_foto, foto_pending, foto_unknown = _validasi_foto(belajar_path)
    skema_registrasi, registrasi_pending = _validasi_registrasi_profil(
        belajar_path, akar / BERKAS_WAJIB['auth']
    )
    return RingkasanBackup(
        manifest["bundle_id"], manifest["cutoff"],
        tuple(BERKAS_WAJIB), versi_admin, versi_ai, versi_pendamping,
        minimum, maksimum, pending, uncertain,
        bool(pending or uncertain or billing or kuota_pending or kuota_unknown)
        or bool(foto_pending or foto_unknown) or bool(registrasi_pending),
        kuota_pending, kuota_unknown, skema_foto, foto_pending, foto_unknown,
        skema_registrasi, registrasi_pending, skema_dukungan, skema_sensor, skema_policy,
        skema_pesanan_transfer, skema_kelas, skema_jadwal, skema_harga, skema_tagihan,
        skema_refund, skema_nominal, skema_pengembalian,
    )


def _validasi_foto(path):
    """Receipt opt-in: legacy kosong sah, parsial/pointer rusak tidak diperbaiki."""
    import database
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as kon:
        if not kon.execute("SELECT 1 FROM sqlite_master WHERE tbl_name='operasi_foto_baca' OR name='operasi_foto_lampiran_hapus'").fetchone():
            return False, 0, 0
        try:
            database.validasi_operasi_foto(kon)
            pending = kon.execute("SELECT COUNT(*) FROM operasi_foto_baca WHERE status IN ('reserved','sent')").fetchone()[0]
            unknown = kon.execute("SELECT COUNT(*) FROM operasi_foto_baca WHERE status='unknown'").fetchone()[0]
            return True, pending, unknown
        except (ValueError, sqlite3.Error):
            raise BackupTidakSah('schema atau receipt foto backup tidak sah') from None


def _penutupan_ada(path):
    """Tabel penutupan opsional (absent-or-exact); dibaca read-only, tanpa migrasi."""
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as kon:
        return kon.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='penutupan_tagihan'"
        ).fetchone() is not None


def _validasi_registrasi_profil(path_belajar, path_auth):
    """Validasi pasangan privat tanpa menulis atau mengeluarkan isi ke log.

    Nama/kelas boleh berubah setelah selesai; hash snapshot salted hanya dicocokkan
    antar-receipt, bukan dihitung ulang tanpa token. Kepemilikan tetap wajib sama.
    """
    import admin_registration
    import auth
    import admin_store
    with sqlite3.connect(Path(path_belajar).resolve().as_uri() + '?mode=ro', uri=True) as kon:
        ada = kon.execute(
            "SELECT 1 FROM sqlite_master WHERE tbl_name='registrasi_profil_anak'"
        ).fetchone()
        try:
            data = _baca_json_ketat(path_auth)
            intent = admin_registration._intent_profil(data)
            if not ada:
                if intent:
                    raise ValueError('intent tanpa schema registrasi')
                return False, 0
            admin_registration.validasi_schema_profil(kon)
            if kon.execute('PRAGMA user_version').fetchone()[0] != 0:
                raise ValueError('versi belajar tidak dikenal')
            receipt_publik = data.get('operasi_registrasi', {})
            admin_registration._validasi_receipt_publik(receipt_publik)
            akun = data.get('akun', [data])
            auth._validasi_daftar_akun(akun, bentuk_multi='akun' in data)
            akun_id = {a.get('id_akun'): a for a in akun}
            alias_akun = {admin_registration._sidik_registrasi(a['pengguna'].strip().casefold()): a for a in akun}
            for kolom in ('akun_id', 'alias_sidik', 'target_id'):
                if len({r[kolom] for r in intent.values()}) != len(intent):
                    raise ValueError('intent registrasi ambigu')
            db_ops = {r[0] for r in kon.execute('SELECT operasi_id FROM registrasi_profil_anak')}
            if not db_ops <= set(intent):
                raise ValueError('receipt DB tanpa intent registrasi')
            pending = 0
            for operasi, item in intent.items():
                row = kon.execute(
                    'SELECT akun_id,siswa_id,sidik_perintah,profil_sidik,dibuat '
                    'FROM registrasi_profil_anak WHERE operasi_id=?', (operasi,),
                ).fetchone()
                account = akun_id.get(item['akun_id'])
                public = receipt_publik.get(operasi)
                if item['status'] == 'pending':
                    pending += 1
                    if (account or item['alias_sidik'] in alias_akun or public
                            or any(r['hasil_id'] == item['akun_id'] for r in receipt_publik.values())):
                        raise ValueError('registrasi pending sudah menerbitkan akun')
                    for siswa_id, pemilik in kon.execute('SELECT id,pemilik FROM siswa'):
                        if (admin_registration._sidik_registrasi(pemilik.casefold()) == item['alias_sidik']
                                and (row is None or siswa_id != item['siswa_id'])):
                            raise ValueError('profil pending tanpa receipt atau kepemilikan ambigu')
                if row is not None and tuple(row) != (
                    item['akun_id'], item['siswa_id'], item['sidik_perintah'],
                    item['profil_sidik'], item['dibuat'],
                ):
                    raise ValueError('receipt registrasi berbeda')
                profil = kon.execute('SELECT pemilik FROM siswa WHERE id=?', (item['siswa_id'],)).fetchone() if row else None
                # Mode anak (intent bertanda pemilik_sidik): siswa milik koordinator, akun berperan murid
                # terikat siswa_id, receipt child_created. Mode guru: siswa milik alias, akun guru.
                anak = 'pemilik_sidik' in item
                if row is not None:
                    sidik_pemilik = item['pemilik_sidik'] if anak else item['alias_sidik']
                    if profil is None or admin_registration._sidik_registrasi(profil[0].casefold()) != sidik_pemilik:
                        raise ValueError('pemilik profil registrasi berbeda')
                if item['status'] == 'selesai':
                    peran, kode = admin_registration._peran_dan_kode(anak)
                    harapan = dict(versi=1, operasi_id=operasi, target_id=item['target_id'],
                        hasil_id=item['akun_id'], hasil_kode=kode, revisi_hasil=1,
                        dibuat=item['dibuat'], sidik_perintah=item['sidik_perintah'])
                    if (row is None or public != harapan or account is None
                            or account.get('peran') != peran or auth.revisi_auth(account) < 1
                            or (anak and account.get('siswa_id') != item['siswa_id'])
                            or (not anak and profil[0] != account['pengguna'])):
                        raise ValueError('pasangan registrasi selesai tidak cocok')
                    if sum(r['hasil_id'] == item['akun_id'] for r in receipt_publik.values()) != 1:
                        raise ValueError('receipt publik registrasi ambigu')
            if kon.execute(
                'SELECT 1 FROM registrasi_profil_anak r WHERE NOT EXISTS('
                "SELECT 1 FROM siswa s WHERE s.id=r.siswa_id) LIMIT 1"
            ).fetchone():
                raise ValueError('receipt registrasi yatim')
            return True, pending
        except (ValueError, sqlite3.Error, admin_store.StoreBelumSiap):
            raise BackupTidakSah('schema atau intent registrasi profil tidak sah') from None


def _validasi_pilot(path):
    """Baca kontrak/arsip pilot pada backup tanpa migrasi atau data ke log."""
    from skill_pilot_store import baca_kontrak, validasi_konfirmasi
    with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as kon:
        kon.row_factory=sqlite3.Row
        tabel={b[0] for b in kon.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not (tabel & {'pilot_sesi','pilot_putaran','pilot_konfirmasi','pilot_aksi','pilot_fokus_sumber'}):
            return
        if not {'pilot_sesi','pilot_putaran','pilot_konfirmasi','pilot_aksi','pilot_fokus_sumber'} <= tabel:
            raise BackupTidakSah('schema pilot backup tidak lengkap')
        try:
            for b in kon.execute('SELECT s.id,s.siswa_id FROM pilot_sesi ps JOIN sesi s ON s.id=ps.sesi_id'):
                baca_kontrak(kon,b['id'],b['siswa_id'])
                for k in kon.execute('SELECT konfirmasi_id FROM pilot_konfirmasi WHERE sesi_id=?',(b['id'],)):
                    validasi_konfirmasi(kon,b['id'],b['siswa_id'],k[0])
        except (ValueError,TypeError,sqlite3.Error):
            raise BackupTidakSah('kontrak atau arsip pilot backup tidak cocok') from None


def _validasi_link_receipt(akar: Path) -> None:
    """Tolak sukses tanpa receipt pasangan; pending tetap wajib direkonsiliasi."""
    auth_data = _baca_json_ketat(akar / BERKAS_WAJIB['auth'])
    receipts = auth_data.get('operasi_admin', {})
    admin = sqlite3.connect((akar / BERKAS_WAJIB['admin']).resolve().as_uri() + '?mode=ro', uri=True)
    belajar = sqlite3.connect((akar / BERKAS_WAJIB['belajar']).resolve().as_uri() + '?mode=ro', uri=True)
    admin.row_factory = sqlite3.Row
    belajar.row_factory = sqlite3.Row
    try:
        tabel = {r[0] for r in belajar.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for row in admin.execute("SELECT * FROM operasi_admin WHERE status='succeeded'"):
            if row['jenis_target'] == 'registration_config':
                continue  # journal/config satu transaksi pada DB yang sama
            if row['jenis_target'] in ('account', 'account_candidate'):
                receipt = receipts.get(row['operasi_id'])
                if (not isinstance(receipt, dict)
                        or receipt.get('sidik_perintah') != row['sidik_perintah']
                        or receipt.get('actor_id') != row['actor_id']):
                    raise BackupTidakSah('pasangan journal/receipt akun tidak cocok')
            elif row['aksi'] == 'student_school_grade_update':
                _validasi_receipt_profil(admin, belajar, tabel, row)
            else:
                if 'operasi_admin_siswa' not in tabel:
                    raise BackupTidakSah('receipt siswa pasangan tidak tersedia')
                receipt = belajar.execute('SELECT * FROM operasi_admin_siswa WHERE operasi_id=?', (row['operasi_id'],)).fetchone()
                if receipt is None or receipt['sidik_perintah'] != row['sidik_perintah']:
                    raise BackupTidakSah('pasangan journal/receipt siswa tidak cocok')
                if row['aksi'] == 'student_delete' and receipt['login_receipt_id']:
                    login = receipts.get(receipt['login_receipt_id'])
                    if (not isinstance(login, dict) or login.get('aksi') != 'student_login_delete_step'
                            or login.get('actor_id') != row['actor_id']):
                        raise BackupTidakSah('pasangan receipt langkah login siswa tidak cocok')
                    akun = auth_data.get('akun', [auth_data])
                    if any(a.get('id_akun') == login.get('target_id') for a in akun):
                        raise BackupTidakSah('login siswa terhapus masih ada pada pasangan backup')
    except sqlite3.Error:
        raise BackupTidakSah('schema pasangan receipt tidak sah') from None
    finally:
        admin.close()
        belajar.close()


def _validasi_receipt_profil(admin, belajar, tabel, row):
    """Pasangan profil baru wajib utuh; receipt level lama tidak menjadi pengganti."""
    from admin_contracts import ReceiptProfilSiswa
    if 'operasi_admin_profil' not in tabel:
        raise BackupTidakSah('receipt profil pasangan tidak tersedia')
    receipt = belajar.execute('SELECT * FROM operasi_admin_profil WHERE operasi_id=?', (row['operasi_id'],)).fetchone()
    anchor = admin.execute('SELECT * FROM receipt_admin WHERE operasi_id=?', (row['operasi_id'],)).fetchone()
    if receipt is None or anchor is None:
        raise BackupTidakSah('pasangan journal/receipt profil tidak lengkap')
    try:
        parsed = ReceiptProfilSiswa(
            1, receipt['operasi_id'], receipt['actor_id'], 'student_school_grade_update',
            'student_%d' % receipt['siswa_id'], None, receipt['revisi_awal'],
            receipt['revisi_hasil'], 'student_school_grade_updated', receipt['dibuat'],
            receipt['sidik_perintah'], (('student_school_grade', receipt['kelas_lama'], receipt['kelas_baru']),),
        )
    except (ValueError, TypeError):
        raise BackupTidakSah('receipt profil pasangan tidak sah') from None
    if (parsed.actor_id != row['actor_id'] or parsed.target_id != row['target_id']
            or row['jenis_target'] != 'student' or row['target_peran'] is not None
            or parsed.revisi_awal != row['revisi_target'] or parsed.revisi_hasil != row['revisi_hasil']
            or parsed.hasil_kode != row['hasil_kode'] or parsed.sidik_perintah != row['sidik_perintah']
            or any(anchor[k] != row[k] for k in ('actor_id','aksi','target_id','sidik_perintah','hasil_kode'))):
        raise BackupTidakSah('pasangan journal/receipt profil tidak cocok')


def _baris_tabel(path: Path, pilih=None) -> dict:
    """{tabel: (kolom, baris)} tabel DB (baca-saja), baris urut rowid; untuk membandingkan sebelum/sesudah migrasi.

    `pilih` = daftar nama tabel yang dibaca (yang tidak ada dilewati); None = semua tabel.
    """
    with sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True) as kon:
        ada = sorted(r[0] for r in kon.execute("SELECT name FROM sqlite_master WHERE type='table'"))
        hasil = {}
        for tabel in (ada if pilih is None else [t for t in pilih if t in ada]):
            kolom = tuple(r[1] for r in kon.execute('PRAGMA table_info("' + tabel + '")'))
            hasil[tabel] = (kolom, tuple(kon.execute('SELECT * FROM "' + tabel + '" ORDER BY rowid')))
        return hasil


_baris_belajar = _baris_tabel


def _belajar_berubah(awal: dict, akhir: dict) -> bool:
    """True bila isi tabel awal berubah. Kolom yang DITAMBAH migrasi (ADD COLUMN) diabaikan: yang dibandingkan
    hanya kolom yang sudah ada sebelum migrasi, sehingga nilai, baris, kolom, atau tabel yang hilang tetap terdeteksi."""
    for tabel, (kolom_awal, baris_awal) in awal.items():
        if tabel not in akhir:
            return True
        kolom_akhir, baris_akhir = akhir[tabel]
        if any(k not in kolom_akhir for k in kolom_awal):
            return True
        indeks = [kolom_akhir.index(k) for k in kolom_awal]
        if tuple(tuple(b[i] for i in indeks) for b in baris_akhir) != baris_awal:
            return True
    return False


def rehearsal_bundle(bundle, *, migrator_ai=None, target_admin=None, target_foto=None,
                     target_registrasi=None, target_penutupan=None,
                     target_dukungan=None, target_sensor=None, target_policy=None,
                     target_pesanan=None, target_transfer=None,
                     target_rekening=None, target_purna=None,
                     target_kelas=None, target_jadwal=None, target_harga=None,
                     target_tagihan=None, target_refund=None,
                     target_nominal=None, target_pengembalian=None) -> RingkasanBackup:
    """Migrasikan turunan temp dua kali; backup induk tidak pernah ditulis.

    ``migrator_ai`` wajib dari candidate AI2. ``target_admin`` None mempertahankan
    versi8/9 atau menaikkan legacy ke7; target9 eksplisit menguji8→9. ``target_pesanan``/
    ``target_transfer``/``target_rekening``/``target_purna``/``target_kelas``/``target_jadwal``/``target_harga``/``target_tagihan`` opt-in skema pesanan v1,
    ``transfer_*`` (menyeret pesanan), ``rekening_*``, ``purna_*`` (menyeret pesanan + transfer), ``kelas_*`` (menyeret
    pesanan), ``jadwal_*`` (menyeret kelas + pesanan), ``harga_*`` (berdiri sendiri, tanpa kunci asing), dan ``tagihan_*`` (menyeret kelas + pesanan), ``refund_*`` dan ``nominal_*`` (menyeret pesanan + transfer), ``pengembalian_*`` (menyeret kelas + pesanan + transfer) hanya pada turunan; None mempertahankan, menurun ditolak. Bukan izin
    migrasi backup induk, downgrade, aktivasi entitlement, atau provider.
    ``target_foto=True`` memasang receipt hanya pada turunan; None mempertahankan
    schema induk. ``target_registrasi=True`` juga opt-in hanya turunan. Receipt,
    intent auth, pending, serta tabel belajar lama wajib tetap byte-value.
    ``target_penutupan=True`` memigrasikan tabel penutupan admin (tanpa bump
    versi) hanya pada turunan; None mempertahankan, False saat tabel ada ditolak.
    """
    import admin_store
    import admin_students
    import assistant_schema
    import database

    sebelum = validasi_bundle(bundle)
    if target_policy is None:
        target_policy = sebelum.skema_policy
    if type(target_policy) is not bool or (sebelum.skema_policy and not target_policy):
        raise BackupTidakSah('target rehearsal policy tidak sah')
    if target_sensor is None:
        target_sensor = sebelum.skema_sensor or target_policy
    if type(target_sensor) is not bool or (sebelum.skema_sensor and not target_sensor):
        raise BackupTidakSah('target rehearsal sensor tidak sah')
    if target_registrasi is None:
        target_registrasi = sebelum.skema_registrasi_profil
    if type(target_registrasi) is not bool or (sebelum.skema_registrasi_profil and not target_registrasi):
        raise BackupTidakSah('target rehearsal registrasi tidak sah')
    if target_foto is None:
        target_foto = sebelum.skema_foto
    if type(target_foto) is not bool or (sebelum.skema_foto and not target_foto):
        raise BackupTidakSah('target rehearsal foto tidak sah')
    if target_admin is None:
        target_admin = max(VERSI_TARGET['admin'], sebelum.versi_admin)
    if type(target_admin) is not int or target_admin not in (7, 8, 9) or target_admin < sebelum.versi_admin:
        raise BackupTidakSah("target rehearsal admin tidak sah")
    if migrator_ai is None:
        raise BackupTidakSah("migrator AI2 candidate wajib untuk rehearsal")
    akar = Path(bundle)
    penutupan_awal = _penutupan_ada(akar / BERKAS_WAJIB['admin'])
    if target_penutupan is None:
        target_penutupan = penutupan_awal
    if type(target_penutupan) is not bool or (penutupan_awal and not target_penutupan):
        raise BackupTidakSah('target rehearsal penutupan tidak sah')
    if target_dukungan is None:
        target_dukungan = sebelum.skema_dukungan
    if type(target_dukungan) is not bool or (sebelum.skema_dukungan and not target_dukungan):
        raise BackupTidakSah('target rehearsal dukungan tidak sah')
    import admin_backup_pesanan
    if target_jadwal is True and target_kelas is None:
        target_kelas = True
    if target_tagihan is True and target_kelas is None:
        target_kelas = True
    if target_kelas is True and target_pesanan is None:
        target_pesanan = True
    if target_refund is True and target_transfer is None:
        target_transfer = True
    if target_nominal is True and target_transfer is None:
        target_transfer = True
    try:
        target_pesanan_transfer = admin_backup_pesanan.tentukan_target(
            sebelum.skema_pesanan_transfer, target_pesanan, target_transfer, target_rekening,
            target_purna)
    except ValueError:
        raise BackupTidakSah('target rehearsal pesanan tidak sah') from None
    if target_kelas is None:
        target_kelas = sebelum.skema_kelas
    if type(target_kelas) is not bool or (sebelum.skema_kelas and not target_kelas):
        raise BackupTidakSah('target rehearsal kelas tidak sah')
    if target_kelas and not target_pesanan_transfer[0]:
        raise BackupTidakSah('target rehearsal kelas memerlukan pesanan')
    if target_jadwal is None:
        target_jadwal = sebelum.skema_jadwal
    if type(target_jadwal) is not bool or (sebelum.skema_jadwal and not target_jadwal):
        raise BackupTidakSah('target rehearsal jadwal tidak sah')
    if target_jadwal and not target_kelas:
        raise BackupTidakSah('target rehearsal jadwal memerlukan kelas')
    if target_tagihan is None:
        target_tagihan = sebelum.skema_tagihan
    if type(target_tagihan) is not bool or (sebelum.skema_tagihan and not target_tagihan):
        raise BackupTidakSah('target rehearsal tagihan tidak sah')
    if target_tagihan and not target_kelas:
        raise BackupTidakSah('target rehearsal tagihan memerlukan kelas')
    if target_harga is None:
        target_harga = sebelum.skema_harga
    if type(target_harga) is not bool or (sebelum.skema_harga and not target_harga):
        raise BackupTidakSah('target rehearsal harga tidak sah')
    if target_refund is None:
        target_refund = sebelum.skema_refund
    if type(target_refund) is not bool or (sebelum.skema_refund and not target_refund):
        raise BackupTidakSah('target rehearsal refund tidak sah')
    if target_refund and not (target_pesanan_transfer[0] and target_pesanan_transfer[1]):
        raise BackupTidakSah('target rehearsal refund memerlukan pesanan dan transfer')
    if target_nominal is None:
        target_nominal = sebelum.skema_nominal
    if type(target_nominal) is not bool or (sebelum.skema_nominal and not target_nominal):
        raise BackupTidakSah('target rehearsal nominal refund tidak sah')
    if target_nominal and not (target_pesanan_transfer[0] and target_pesanan_transfer[1]):
        raise BackupTidakSah('target rehearsal nominal refund memerlukan pesanan dan transfer')
    if target_pengembalian is None:
        target_pengembalian = sebelum.skema_pengembalian
    if type(target_pengembalian) is not bool or (sebelum.skema_pengembalian and not target_pengembalian):
        raise BackupTidakSah('target rehearsal pengembalian kelas tidak sah')
    if target_pengembalian and not (target_kelas and target_pesanan_transfer[0] and target_pesanan_transfer[1]):
        raise BackupTidakSah('target rehearsal pengembalian kelas memerlukan kelas, pesanan, dan transfer')
    with tempfile.TemporaryDirectory(prefix="jagomat-rehearsal-") as direktori:
        turunan = Path(direktori)
        turunan.chmod(0o700)
        for nama in BERKAS_WAJIB.values():
            shutil.copy2(str(akar / nama), str(turunan / nama))
            (turunan / nama).chmod(0o600)
        from subscription_schema import TABEL
        from subscription_package_schema import TABEL as TABEL_PAKET
        def ledger(path):
            return _baris_tabel(path, None if sebelum.versi_admin >= 7 else list(TABEL + TABEL_PAKET))
        belajar_awal = _baris_belajar(turunan / BERKAS_WAJIB['belajar']) if target_foto or target_registrasi else {}
        auth_awal = _sha256(turunan / BERKAS_WAJIB['auth'])
        billing_awal = ledger(turunan / BERKAS_WAJIB['admin'])
        # Pendamping tidak ikut: tabelnya sengaja di-DROP oleh tahap C (diperiksa `_versi_pendamping`).
        privat_awal = ({jenis: ledger(turunan / BERKAS_WAJIB[jenis])
                       for jenis in ('belajar', 'ai')}
                      if target_admin == 9 and sebelum.versi_admin >= 8 else {})
        for _ in range(2):
            database.siapkan(turunan / BERKAS_WAJIB["belajar"])
            admin_students.siapkan(turunan / BERKAS_WAJIB["belajar"])
            if target_foto:
                database.migrasikan_operasi_foto(turunan / BERKAS_WAJIB['belajar'])
            if target_registrasi:
                import admin_registration
                admin_registration.migrasikan_profil_registrasi(turunan / BERKAS_WAJIB['belajar'])
            admin_store.siapkan(turunan / BERKAS_WAJIB["admin"], paket_v2=target_admin >= 8)
            if target_admin == 9:
                admin_store.migrasikan_kuota_pendamping(turunan / BERKAS_WAJIB["admin"])
            if target_penutupan:
                admin_store.migrasikan_penutupan_tagihan(turunan / BERKAS_WAJIB["admin"])
            if target_dukungan:
                import support_settings
                support_settings.migrasikan(turunan / BERKAS_WAJIB["admin"], sekarang=sebelum.cutoff)
            if target_sensor:
                import sensor_schema
                sensor_schema.migrasikan(turunan / BERKAS_WAJIB['admin'])
            if target_policy:
                import policy_schema
                policy_schema.migrasikan(turunan / BERKAS_WAJIB['admin'])
            admin_backup_pesanan.migrasikan(turunan / BERKAS_WAJIB['admin'],
                                            target_pesanan_transfer, sebelum.cutoff)
            if target_refund:
                admin_backup_pesanan.migrasikan_refund(turunan / BERKAS_WAJIB['admin'])
            if target_nominal:
                admin_backup_pesanan.migrasikan_nominal(turunan / BERKAS_WAJIB['admin'])
            if target_kelas:
                admin_backup_pesanan.migrasikan_kelas(turunan / BERKAS_WAJIB['admin'])
            if target_pengembalian:
                admin_backup_pesanan.migrasikan_pengembalian_kelas(turunan / BERKAS_WAJIB['admin'])
            if target_jadwal:
                admin_backup_pesanan.migrasikan_jadwal(turunan / BERKAS_WAJIB['admin'])
            if target_harga:
                admin_backup_pesanan.migrasikan_harga(turunan / BERKAS_WAJIB['admin'])
            if target_tagihan:
                admin_backup_pesanan.migrasikan_tagihan(turunan / BERKAS_WAJIB['admin'])
            migrator_ai(turunan / BERKAS_WAJIB["ai"])
            assistant_schema.siapkan(turunan / BERKAS_WAJIB["pendamping"]) 
        foto_akhir = _validasi_foto(turunan / BERKAS_WAJIB['belajar'])
        if foto_akhir != (target_foto, sebelum.operasi_foto_pending, sebelum.operasi_foto_unknown):
            raise BackupTidakSah('state foto berubah selama rehearsal')
        registrasi_akhir = _validasi_registrasi_profil(turunan / BERKAS_WAJIB['belajar'], turunan / BERKAS_WAJIB['auth'])
        if registrasi_akhir != (target_registrasi, sebelum.operasi_registrasi_profil_pending):
            raise BackupTidakSah('state registrasi berubah selama rehearsal')
        if belajar_awal and _belajar_berubah(belajar_awal, _baris_belajar(turunan / BERKAS_WAJIB['belajar'])):
            raise BackupTidakSah('state belajar berubah selama rehearsal foto')
        if _sha256(turunan / BERKAS_WAJIB['auth']) != auth_awal:
            raise BackupTidakSah('auth berubah selama rehearsal')
        for jenis, tabel_awal in privat_awal.items():
            if _belajar_berubah(tabel_awal, ledger(turunan / BERKAS_WAJIB[jenis])):
                raise BackupTidakSah('state privat berubah selama rehearsal kuota')
        billing_akhir = ledger(turunan / BERKAS_WAJIB['admin'])
        if _belajar_berubah(billing_awal, billing_akhir):
            raise BackupTidakSah('ledger berubah selama rehearsal')
        if (_penutupan_ada(turunan / BERKAS_WAJIB['admin']) != target_penutupan
                or (target_penutupan and not penutupan_awal
                    and billing_akhir.get('penutupan_tagihan', ((), ()))[1])):
            raise BackupTidakSah('state penutupan berubah selama rehearsal')
        with admin_store.buka_baca(turunan / BERKAS_WAJIB['admin']) as kon:
            import subscription_store
            import support_settings
            subscription_store.validasi_ledger(kon)
            if support_settings.validasi_schema(kon) != target_dukungan:
                raise BackupTidakSah('state dukungan berubah selama rehearsal')
            import sensor_schema
            if sensor_schema.validasi(kon) != target_sensor:
                raise BackupTidakSah('state sensor berubah selama rehearsal')
            import policy_schema
            if policy_schema.validasi(kon) != target_policy:
                raise BackupTidakSah('state policy berubah selama rehearsal')
            if admin_backup_pesanan.deteksi(kon) != target_pesanan_transfer:
                raise BackupTidakSah('state pesanan berubah selama rehearsal')
            if admin_backup_pesanan.deteksi_kelas(kon) != target_kelas:
                raise BackupTidakSah('state kelas berubah selama rehearsal')
            if admin_backup_pesanan.deteksi_jadwal(kon) != target_jadwal:
                raise BackupTidakSah('state jadwal berubah selama rehearsal')
            if admin_backup_pesanan.deteksi_harga(kon) != target_harga:
                raise BackupTidakSah('state harga berubah selama rehearsal')
            if admin_backup_pesanan.deteksi_tagihan(kon) != target_tagihan:
                raise BackupTidakSah('state tagihan berubah selama rehearsal')
            if admin_backup_pesanan.deteksi_refund(kon) != target_refund:
                raise BackupTidakSah('state refund berubah selama rehearsal')
            if admin_backup_pesanan.deteksi_nominal(kon) != target_nominal:
                raise BackupTidakSah('state nominal refund berubah selama rehearsal')
            if admin_backup_pesanan.deteksi_pengembalian_kelas(kon) != target_pengembalian:
                raise BackupTidakSah('state pengembalian kelas berubah selama rehearsal')
            if target_admin == 9:
                import assistant_quota_store
                assistant_quota_store.validasi_sumber(kon)
        versi_admin = _versi_sqlite(
            turunan / BERKAS_WAJIB["admin"],
            tabel_wajib=("konfigurasi_pendaftaran", "operasi_admin", "receipt_admin"),
        )
        versi_ai = _versi_sqlite(
            turunan / BERKAS_WAJIB["ai"],
            tabel_wajib=(
                "konfigurasi", "batas_fitur", "ledger", "audit_uji_admin",
                "operasi_pengaturan_admin",
            ),
        )
        _versi_sqlite(
            turunan / BERKAS_WAJIB["belajar"],
            tabel_wajib=("siswa", "sesi", "operasi_admin_siswa"),
        )
        versi_pendamping = _versi_pendamping(turunan / BERKAS_WAJIB["pendamping"])
        if (
            versi_admin != target_admin
            or versi_ai != VERSI_TARGET["ai"]
            or versi_pendamping != assistant_schema.VERSI_SKEMA
        ):
            raise BackupTidakSah("versi hasil rehearsal tidak sesuai target")
    return RingkasanBackup(
        sebelum.bundle_id, sebelum.cutoff, sebelum.berkas,
        versi_admin, versi_ai, versi_pendamping,
        sebelum.revisi_auth_min, sebelum.revisi_auth_max,
        sebelum.operasi_admin_pending, sebelum.operasi_admin_uncertain,
        sebelum.perlu_rekonsiliasi, sebelum.operasi_kuota_pending, sebelum.operasi_kuota_unknown,
        target_foto, sebelum.operasi_foto_pending, sebelum.operasi_foto_unknown,
        target_registrasi, sebelum.operasi_registrasi_profil_pending,
        target_dukungan, target_sensor, target_policy, target_pesanan_transfer,
        target_kelas, target_jadwal, target_harga, target_tagihan,
        target_refund, target_nominal, target_pengembalian,
    )

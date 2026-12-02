"""Penyimpanan berkas contoh soal Lomba (P7g-2): pola `bukti_berkas`, folder dan env TERPISAH.

Aturan yang ditegakkan di sini:
- Nama tersimpan = 32 hex acak dari server; nama, ekstensi, dan Content-Type klien tidak pernah dipakai.
  Setiap fungsi yang menerima nama memvalidasi `POLA_NAMA` SEBELUM menyentuh OS.
- Tipe dari magic bytes saja. PNG wajib chunk IHDR di offset 12; PDF wajib `%%EOF` dan JPEG wajib `FFD9` di
  `UKURAN_EKOR` byte terakhir, supaya berkas terpotong ditolak.
- Tulis atomik: `.tmp-*` (O_EXCL|O_NOFOLLOW, 0600), lalu `os.link` ke nama akhir (tidak menimpa), lalu sementara
  dihapus. Folder 0700 dan bukan symlink. Galat tidak pernah memuat path.
"""
from __future__ import annotations

import os
import re
import secrets
import stat
import time
from pathlib import Path
from typing import BinaryIO, Optional, Tuple

import lomba_contoh_bentuk as B

POLA_NAMA = re.compile(r"[0-9a-f]{32}")
POLA_SEMENTARA = re.compile(r"\.tmp-[0-9a-f]{32}")
AWALAN_SEMENTARA = ".tmp-"
PANJANG_TOKEN_BYTE = 16
MODE_FOLDER = 0o700
MODE_BERKAS = 0o600
PERCOBAAN_NAMA = 3
AWAL_DIPERIKSA = 16
UKURAN_EKOR = 1024
EKSTENSI = {"application/pdf": "pdf", "image/png": "png", "image/jpeg": "jpg"}
_MAGIC = ((b"%PDF-", "application/pdf"), (b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"))
_BENDERA_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


class BerkasContohError(Exception):
    """Dasar galat penyimpanan berkas contoh; pesan tetap tanpa path."""


class NamaBerkasTidakSah(BerkasContohError, ValueError):
    def __init__(self):
        super().__init__("nama berkas contoh tidak sah")


class BerkasTidakSah(BerkasContohError, ValueError):
    """Isi bukan PDF, PNG, atau JPG yang utuh, atau ukurannya di luar batas."""


def folder() -> Path:
    """Folder contoh: env `OSN_DIREKTORI_CONTOH_LOMBA` (dibaca saat dipanggil), atau `contoh-lomba` di samping DB admin."""
    ling = os.environ.get(B.ENV_FOLDER, "").strip()
    if ling:
        return Path(ling)
    import admin_store  # impor lambat: BAWAAN bisa diganti saat uji
    return Path(admin_store.BAWAAN).resolve().parent / B.NAMA_FOLDER


def pastikan_folder(lokasi=None) -> Path:
    """Buat folder 0700 bila belum ada, perketat izin yang longgar; symlink ditolak."""
    lokasi = folder() if lokasi is None else Path(lokasi)
    _tolak_symlink(lokasi)
    os.makedirs(lokasi, mode=MODE_FOLDER, exist_ok=True)
    _tolak_symlink(lokasi)
    if stat.S_IMODE(os.lstat(lokasi).st_mode) != MODE_FOLDER:
        os.chmod(lokasi, MODE_FOLDER)
    return lokasi


def _tolak_symlink(lokasi: Path) -> None:
    if os.path.islink(lokasi):
        raise BerkasContohError("folder contoh tidak boleh berupa symlink")


def _periksa_nama(nama) -> str:
    if type(nama) is not str or POLA_NAMA.fullmatch(nama) is None:
        raise NamaBerkasTidakSah()
    return nama


def jalur(nama, lokasi=None) -> Path:
    """Path berkas untuk nama sah di dalam `lokasi`; nama tidak sah dihentikan sebelum OS disentuh."""
    return (folder() if lokasi is None else Path(lokasi)) / _periksa_nama(nama)


def mime_dari_awal(awal: bytes) -> Optional[str]:
    """MIME dari magic bytes (PDF, PNG, JPEG); selain itu None."""
    if type(awal) is not bytes:
        return None
    for magic, mime in _MAGIC:
        if awal.startswith(magic):
            return mime
    return None


def buat_sementara(lokasi) -> Tuple[int, Path]:
    """Berkas sementara baru `.tmp-<32 hex>` (O_EXCL, tanpa ikut symlink, 0600); kembalikan (fd, path)."""
    jalur_tmp = Path(lokasi) / (AWALAN_SEMENTARA + secrets.token_hex(PANJANG_TOKEN_BYTE))
    bendera = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _BENDERA_NOFOLLOW
    fd = os.open(jalur_tmp, bendera, MODE_BERKAS)
    return fd, jalur_tmp


def struktur_sah(jalur_berkas, mime: str) -> bool:
    """Ekor dan kepala sesuai tipe: PNG ada IHDR di offset 12, PDF ada %%EOF, JPEG ada FFD9 di ekor."""
    with open(jalur_berkas, "rb") as f:
        awal = f.read(AWAL_DIPERIKSA)
        ukuran = f.seek(0, os.SEEK_END)
        f.seek(max(0, ukuran - UKURAN_EKOR))
        ekor = f.read()
    if mime == "image/png":
        return awal[12:16] == b"IHDR"
    if mime == "application/pdf":
        return b"%%EOF" in ekor
    if mime == "image/jpeg":
        return b"\xff\xd9" in ekor
    return False


def resmikan(sementara: Path, lokasi) -> str:
    """Pindahkan sementara ke nama akhir acak 32 hex tanpa menimpa; tabrakan dicoba lagi (maks `PERCOBAAN_NAMA`)."""
    lokasi = Path(lokasi)
    for _ in range(PERCOBAAN_NAMA):
        nama = secrets.token_hex(PANJANG_TOKEN_BYTE)
        try:
            os.link(sementara, lokasi / nama)
        except FileExistsError:
            continue
        try:
            os.unlink(sementara)
        except OSError:
            (lokasi / nama).unlink(missing_ok=True)
            raise
        return nama
    raise BerkasContohError("nama berkas contoh bentrok berulang kali")


def buka_baca(nama, lokasi=None) -> BinaryIO:
    """Buka berkas untuk dibaca biner; symlink dan nama tidak sah ditolak."""
    fd = os.open(jalur(nama, lokasi), os.O_RDONLY | _BENDERA_NOFOLLOW)
    try:
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def hapus(nama, lokasi=None) -> bool:
    """Hapus berkas; idempoten (False bila sudah tiada)."""
    try:
        jalur(nama, lokasi).unlink()
    except FileNotFoundError:
        return False
    return True


def sapu_sementara(lokasi, umur_detik: int, sekarang: Optional[float] = None) -> int:
    """Hapus `.tmp-<32 hex>` yang lebih tua dari `umur_detik`; nama lain tidak pernah disentuh."""
    lokasi = Path(lokasi)
    if not lokasi.is_dir():
        return 0
    batas = (time.time() if sekarang is None else sekarang) - umur_detik
    with os.scandir(lokasi) as entri_semua:
        entri = list(entri_semua)
    dihapus = 0
    for entri_satu in entri:
        if POLA_SEMENTARA.fullmatch(entri_satu.name) is None or not entri_satu.is_file(follow_symlinks=False):
            continue
        if entri_satu.stat(follow_symlinks=False).st_mtime > batas:
            continue
        Path(entri_satu.path).unlink(missing_ok=True)
        dihapus += 1
    return dihapus

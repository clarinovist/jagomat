"""Unggah contoh soal Lomba (P7g-2): tubuh streaming ke berkas sementara, lalu urai multipart sempit dari mmap.

- `tulis_tubuh`: baca body per potongan ke fd, wajib tepat `panjang` byte. EOF dini, galat socket, atau waktu total
  habis (`BATAS_TUNGGU_BODY_DETIK`) = `TubuhTerpotong`. Timeout socket tiap potongan dibatasi sisa waktu.
- `urai`: parser sempit. Tepat field token, sumber, kelas, bank; format_lomba opsional (teks, boleh kosong); field berkas
  1..`MAKS_BERKAS_PER_KIRIM` yang WAJIB punya filename. Mengembalikan offset isi berkas, tidak menyalin isinya.
- `salin_berkas`: salin satu berkas ke berkas sementara baru sambil hash; ukuran per berkas dicek di sini.
- Semafor global (satu unggahan aktif per proses): `kunci_tidak_blok` / `lepas_kunci`.
"""
from __future__ import annotations

import contextlib
import dataclasses
import email.message
import hashlib
import os
import re
import threading
import time
from pathlib import Path
from typing import Callable, Iterator, Optional, Tuple

import lomba_contoh_bentuk as B
import lomba_contoh_berkas as berkas

BATAS_TUNGGU_BODY_DETIK = 120
BATAS_TIMEOUT_POTONGAN_DETIK = 15
TAMBAHAN_TUBUH = 64 * 1024
BATAS_KEPALA = 1024
BATAS_NILAI = 256
MAKS_BAGIAN = 64  # batas keamanan jumlah bagian; jumlah berkas dicek terpisah (BerkasTerlaluBanyak)
NAMA_TAMPIL_MAKS = 100
NAMA_TAMPIL_KOSONG = "contoh"
SKALAR_WAJIB = ("token", "sumber", "kelas", "bank")
KUNCI_FORMAT_LOMBA = "format_lomba"
KUNCI_BANK_BARU = "bank_baru"
PESAN_BERKAS = "Berkas harus PDF, JPG, atau PNG, paling besar 20 MB."
_CRLF = b"\r\n"
_POLA_BOUNDARY = re.compile(r"[0-9A-Za-z'()+_,./:=?-]{1,70}")
_POLA_DISPOSISI = re.compile(
    rb'form-data;\s*name="(token|sumber|kelas|bank|bank_baru|format_lomba|berkas)"(?:;\s*filename="([^"\r\n]*)")?')
_SEMAFOR = threading.Semaphore(1)


class TubuhTerpotong(ValueError):
    """Body terputus, melewati waktu, atau tidak sesuai Content-Length."""


class UnggahTidakSah(ValueError):
    """Bentuk multipart tidak sesuai parser sempit."""


class BerkasTerlaluBanyak(UnggahTidakSah):
    """Jumlah berkas melewati `B.MAKS_BERKAS_PER_KIRIM`; pesan HTTP menyebut batasnya."""


@dataclasses.dataclass(frozen=True)
class BagianBerkas:
    nama_tampil: bytes
    awal: int
    akhir: int


@dataclasses.dataclass(frozen=True)
class UnggahForm:
    token: str
    sumber: str
    kelas: str
    bank: str
    berkas: Tuple[BagianBerkas, ...]
    bank_baru: Optional[str] = None  # nama bank draf baru; opsional, hanya bermakna bila bank = "baru"
    format_lomba: Optional[str] = None  # teks "Format lomba" mentah; dinormalisasi di HTTP


@dataclasses.dataclass(frozen=True)
class SalinanBerkas:
    sementara: Path
    ukuran: int
    sha256: str
    mime: str


def boundary_dari(content_type) -> Optional[str]:
    """Boundary dari Content-Type multipart/form-data yang memenuhi pola; selain itu None."""
    if type(content_type) is not str or not content_type:
        return None
    pesan = email.message.Message()
    pesan["Content-Type"] = content_type
    if pesan.get_content_type() != "multipart/form-data":
        return None
    nilai = pesan.get_param("boundary")
    if type(nilai) is not str or _POLA_BOUNDARY.fullmatch(nilai) is None:
        return None
    return nilai


def _tulis_semua(fd: int, data: bytes) -> None:
    dikirim = 0
    while dikirim < len(data):
        dikirim += os.write(fd, data[dikirim:])


def _baca_potongan(rfile, soket, minta: int, tenggat: float, sekarang: Callable[[], float]) -> bytes:
    sisa_waktu = tenggat - sekarang()
    if sisa_waktu <= 0:
        raise TubuhTerpotong("waktu membaca unggahan habis")
    if soket is not None:
        soket.settimeout(min(BATAS_TIMEOUT_POTONGAN_DETIK, sisa_waktu))
    try:
        return rfile.read1(minta)
    except OSError as galat:
        raise TubuhTerpotong("unggahan terputus") from galat


def tulis_tubuh(rfile, panjang: int, fd: int, soket=None, sekarang: Callable[[], float] = time.monotonic) -> int:
    """Salin tepat `panjang` byte dari `rfile` ke `fd` per potongan lalu fsync; kurang/lebih = TubuhTerpotong."""
    tenggat = sekarang() + BATAS_TUNGGU_BODY_DETIK
    timeout_awal = soket.gettimeout() if soket is not None else None
    tertulis = 0
    try:
        while tertulis < panjang:
            potongan = _baca_potongan(rfile, soket, min(B.POTONGAN_BACA, panjang - tertulis), tenggat, sekarang)
            if not potongan:
                raise TubuhTerpotong("body lebih pendek dari Content-Length")
            _tulis_semua(fd, potongan)
            tertulis += len(potongan)
        os.fsync(fd)
    finally:
        if soket is not None:
            soket.settimeout(timeout_awal)
    return tertulis


@contextlib.contextmanager
def mmap_baca(lokasi) -> Iterator:
    """mmap read-only berkas sementara; mmap ditutup dan FD dilepas di semua jalur keluar."""
    import mmap
    with open(lokasi, "rb") as f:
        if os.fstat(f.fileno()).st_size == 0:
            raise UnggahTidakSah("tubuh unggahan kosong")
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            yield mm
        finally:
            mm.close()


def _nilai_skalar(isi: bytes) -> str:
    if len(isi) > BATAS_NILAI:
        raise UnggahTidakSah("nilai isian terlalu panjang")
    try:
        return isi.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise UnggahTidakSah("nilai isian bukan UTF-8") from None


def _nama_bagian(kepala: bytes) -> Tuple[str, Optional[bytes]]:
    """Nama field dan filename (None bila tanpa filename). Hanya Content-Disposition dan Content-Type yang diterima."""
    baris = kepala.split(_CRLF) if kepala else []
    disposisi = [b for b in baris if b.lower().startswith(b"content-disposition:")]
    tipe = [b for b in baris if b.lower().startswith(b"content-type:")]
    if len(disposisi) != 1 or len(tipe) > 1 or len(baris) != len(disposisi) + len(tipe):
        raise UnggahTidakSah("header bagian tidak sah")
    cocok = _POLA_DISPOSISI.fullmatch(disposisi[0].split(b":", 1)[1].strip())
    if cocok is None:
        raise UnggahTidakSah("disposisi bagian tidak sah")
    return cocok.group(1).decode("ascii"), cocok.group(2)


def _periksa_ekor(mm, pos: int) -> None:
    sisa = len(mm) - pos
    if sisa == 0 or (sisa == len(_CRLF) and mm[pos:] == _CRLF):
        return
    raise UnggahTidakSah("epilog tidak diizinkan")


def _pembuka(mm, boundary: str) -> Tuple[bytes, bytes]:
    pembuka = b"--" + boundary.encode("ascii")
    if mm[:len(pembuka) + len(_CRLF)] != pembuka + _CRLF:
        raise UnggahTidakSah("preamble tidak sah")
    return pembuka, _CRLF + pembuka


def _kumpul_bagian(mm, boundary: str) -> list:
    """Pecah tubuh menjadi (kepala, awal isi, akhir isi); penutup harus tepat di akhir."""
    pembuka, pemisah = _pembuka(mm, boundary)
    pos = len(pembuka) + len(_CRLF)
    bagian = []
    while True:
        if len(bagian) >= MAKS_BAGIAN:
            raise UnggahTidakSah("terlalu banyak bagian")
        akhir_kepala = mm.find(_CRLF + _CRLF, pos, pos + BATAS_KEPALA + 4)
        if akhir_kepala < 0:
            raise UnggahTidakSah("header bagian tidak sah")
        awal_isi = akhir_kepala + 4
        akhir_isi = mm.find(pemisah, awal_isi)
        if akhir_isi < 0:
            raise UnggahTidakSah("penutup bagian tidak ada")
        bagian.append((bytes(mm[pos:akhir_kepala]), awal_isi, akhir_isi))
        sesudah = akhir_isi + len(pemisah)
        if mm[sesudah:sesudah + 2] == b"--":
            _periksa_ekor(mm, sesudah + 2)
            return bagian
        if mm[sesudah:sesudah + len(_CRLF)] != _CRLF:
            raise UnggahTidakSah("pemisah bagian tidak sah")
        pos = sesudah + len(_CRLF)


def _bentuk_form(mm, bagian: list) -> UnggahForm:
    skalar: dict = {}
    berkas_bagian = []
    for kepala, awal, akhir in bagian:
        nama, nama_berkas = _nama_bagian(kepala)
        if nama == "berkas":
            if nama_berkas is None:
                raise UnggahTidakSah("berkas tanpa filename")
            berkas_bagian.append(BagianBerkas(nama_tampil=nama_berkas, awal=awal, akhir=akhir))
            continue
        if nama_berkas is not None or nama in skalar:
            raise UnggahTidakSah("field ganda atau berfilename")
        skalar[nama] = bytes(mm[awal:akhir])
    if len(berkas_bagian) > B.MAKS_BERKAS_PER_KIRIM:
        raise BerkasTerlaluBanyak("jumlah berkas melewati batas")
    if not berkas_bagian:
        raise UnggahTidakSah("jumlah berkas tidak sah")
    if any(wajib not in skalar for wajib in SKALAR_WAJIB):
        raise UnggahTidakSah("field wajib hilang")
    nilai = {k: _nilai_skalar(v) for k, v in skalar.items()}
    return UnggahForm(
        token=nilai["token"], sumber=nilai["sumber"], kelas=nilai["kelas"], bank=nilai["bank"],
        berkas=tuple(berkas_bagian), bank_baru=nilai.get(KUNCI_BANK_BARU),
        format_lomba=nilai.get(KUNCI_FORMAT_LOMBA))


def urai(mm, boundary: str) -> UnggahForm:
    """Urai tubuh multipart (bytes atau mmap) dengan parser sempit; bentuk lain = UnggahTidakSah."""
    return _bentuk_form(mm, _kumpul_bagian(mm, boundary))


def urai_berkas_sementara(lokasi, boundary: str) -> UnggahForm:
    """Buka tubuh sementara sebagai mmap, urai, lalu tutup mmap dan FD apa pun hasilnya."""
    with mmap_baca(lokasi) as mm:
        return urai(mm, boundary)


def _salin_ke_fd(mm, awal: int, akhir: int, fd: int) -> str:
    sha = hashlib.sha256()
    try:
        for pos in range(awal, akhir, B.POTONGAN_BACA):
            potongan = mm[pos:min(pos + B.POTONGAN_BACA, akhir)]
            sha.update(potongan)
            _tulis_semua(fd, potongan)
        os.fsync(fd)
    finally:
        os.close(fd)
    return sha.hexdigest()


def salin_berkas(mm, awal: int, akhir: int, lokasi) -> SalinanBerkas:
    """Salin satu berkas ke sementara baru sambil hash; ukuran, magic, dan struktur diperiksa per berkas."""
    ukuran = akhir - awal
    if not 0 < ukuran <= B.BATAS_BERKAS:
        raise berkas.BerkasTidakSah(PESAN_BERKAS)
    mime = berkas.mime_dari_awal(bytes(mm[awal:awal + berkas.AWAL_DIPERIKSA]))
    if mime is None:
        raise berkas.BerkasTidakSah(PESAN_BERKAS)
    fd, sementara = berkas.buat_sementara(lokasi)
    try:
        sha = _salin_ke_fd(mm, awal, akhir, fd)
        if not berkas.struktur_sah(sementara, mime):
            raise berkas.BerkasTidakSah(PESAN_BERKAS)
    except BaseException:
        sementara.unlink(missing_ok=True)
        raise
    return SalinanBerkas(sementara=sementara, ukuran=ukuran, sha256=sha, mime=mime)


def bersihkan_nama_tampil(mentah) -> str:
    """Nama tampil dari klien: basename, tanpa karakter kontrol, maks. 100 karakter; kosong = "contoh"."""
    teks = mentah.decode("utf-8", "replace") if isinstance(mentah, bytes) else str(mentah)
    dasar = re.split(r"[\\/]", teks)[-1]
    tercetak = "".join(ch for ch in dasar if ch.isprintable())
    potong = tercetak.strip()[:NAMA_TAMPIL_MAKS].strip()
    return potong or NAMA_TAMPIL_KOSONG


def kunci_tidak_blok() -> bool:
    """True bila semafor unggahan didapat sekarang; False = unggahan lain sedang berjalan."""
    return _SEMAFOR.acquire(blocking=False)


def lepas_kunci() -> None:
    _SEMAFOR.release()


def batas_tubuh() -> int:
    """Batas Content-Length: semua berkas maksimum ditambah ruang kepala multipart."""
    return B.MAKS_BERKAS_PER_KIRIM * B.BATAS_BERKAS + TAMBAHAN_TUBUH


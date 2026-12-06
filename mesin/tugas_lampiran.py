"""Lampiran cara mengerjakan tugas guru (Ruang Anak les 1c): coretan papan coret (PNG) dan foto kertas (JPEG/PNG).

TANPA AI: berkas hanya disimpan, tidak pernah dikirim ke layanan pihak ketiga. Penyimpanan memakai tabel `lampiran` dan
direktori lampiran yang sudah ada (ikut backup operasional dan penghapusan keluarga), dengan nama berkas buatan server
berawalan `tugas-` (pola nama yang diterima validator backup). `attachments.baca_ulang` menolak berkas `tugas-` supaya
tombol baca AI guru tidak pernah menyentuhnya.

Validasi: magic bytes JPEG/PNG (klaim klien diabaikan), batas ukuran, metadata DIBUANG (JPEG: APP1 EXIF/XMP, APP13
IPTC, komentar, dan APPn lain kecuali JFIF/ICC/Adobe; PNG: hanya chunk daftar-putih yang disimpan), lalu divalidasi
ulang. Berkas
0600 di direktori sesi 0700, nama acak. Pemanggil wajib sudah memeriksa sesi milik anak dari sesi murid DAN sesi tugas.
"""
from __future__ import annotations

import base64
import binascii
import os
import re
import secrets
import struct
from typing import Dict, List, Optional

import attachments
import database

BATAS_FOTO = attachments.BATAS_UKURAN
MAKS_LEBAR_CORETAN, MAKS_TINGGI_CORETAN = 1200, 600   # kanvas 600x300; dimensi raksasa = bom memori browser guru
BATAS_CORETAN = 400 * 1024       # coretan sangat padat 600x300 = +-220 KB (diukur 29 Nov 2026)
MAKS_FOTO_PER_SESI = 3
AWALAN_FOTO = "tugas-foto-"
AWALAN_CORETAN = "tugas-coretan-"
AWALAN_DATA_URL = "data:image/png;base64,"
MIME_JPEG = "image/jpeg"
MIME_PNG = "image/png"
_POLA_CORETAN = re.compile(r"tugas-coretan-([0-9]{1,3})-[0-9a-f]{16}\.png")
_SIG_PNG = b"\x89PNG\r\n\x1a\n"
_JPEG_SIMPAN_APP = {0xE0, 0xEE}                # APP0 JFIF, APP14 Adobe (APP2 hanya bila ICC)
_ICC = b"ICC_PROFILE\x00"
# Daftar-putih chunk PNG: chunk kritis + ancillary tampilan saja. Selain itu (eXIf, tEXt/zTXt/iTXt, tIME, chunk privat
# atau tak dikenal yang bisa menyelipkan data) dibuang.
_PNG_SIMPAN = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"sBIT", b"pHYs",
               b"bKGD"}
_IZIN_DIREKTORI = 0o700
_IZIN_BERKAS = 0o600


class LampiranDitolak(ValueError):
    """Berkas tidak diterima; `kode` tetap dipetakan pemanggil ke pesan (tanpa gema isi)."""

    def __init__(self, pesan: str, kode: str = "rusak") -> None:
        super().__init__(pesan)
        self.kode = kode


# --- buang metadata -------------------------------------------------------------------------

def _segmen(isi: bytes, i: int) -> int:
    """Indeks akhir segmen berpanjang yang mulai di `i` (penanda FFxx); rusak = LampiranDitolak."""
    if i + 4 > len(isi):
        raise LampiranDitolak("Berkas JPEG rusak.")
    panjang = struct.unpack(">H", isi[i + 2:i + 4])[0]
    if panjang < 2 or i + 2 + panjang > len(isi):
        raise LampiranDitolak("Berkas JPEG rusak.")
    return i + 2 + panjang


def _simpan_segmen(penanda: int, segmen: bytes) -> bool:
    """APPn/COM dibuang kecuali JFIF (APP0), ICC (APP2 berawalan ICC_PROFILE), dan Adobe (APP14). Sisanya disimpan."""
    if penanda == 0xFE:
        return False
    if 0xE0 <= penanda <= 0xEF:
        if penanda == 0xE2:
            return segmen[4:16] == _ICC
        return penanda in _JPEG_SIMPAN_APP
    return True


def _jpeg_bersih(isi: bytes) -> bytes:
    """Salin JPEG sampai EOI pertama gambar utama; metadata dan semua data SETELAH EOI (Motion Photo, gambar MPF
    kedua dengan EXIF-nya sendiri, gain map) dibuang. Data entropi dipindai byte demi byte (FF00, RST0-7 = data)."""
    if not isi.startswith(b"\xff\xd8"):
        raise LampiranDitolak("Berkas bukan gambar JPEG yang utuh.")
    keluar, i, dalam_scan = bytearray(b"\xff\xd8"), 2, False
    while i < len(isi):
        if isi[i] != 0xFF:
            if not dalam_scan:
                raise LampiranDitolak("Berkas JPEG rusak.")
            keluar.append(isi[i])
            i += 1
            continue
        if i + 1 >= len(isi):
            break
        penanda = isi[i + 1]
        if penanda == 0xFF:                       # pengisi
            i += 1
            continue
        if dalam_scan and (penanda == 0x00 or 0xD0 <= penanda <= 0xD7):
            keluar += isi[i:i + 2]
            i += 2
            continue
        if penanda == 0xD9:
            keluar += b"\xff\xd9"
            return bytes(keluar)                  # data setelah EOI dibuang
        if 0xD0 <= penanda <= 0xD7 or penanda == 0x01:
            keluar += isi[i:i + 2]
            i += 2
            continue
        ujung = _segmen(isi, i)
        if _simpan_segmen(penanda, isi[i:ujung]):
            keluar += isi[i:ujung]
        dalam_scan = penanda == 0xDA            # data entropi hanya sah tepat setelah header SOS
        i = ujung
    raise LampiranDitolak("Berkas JPEG rusak.")


def _png_bersih(isi: bytes) -> bytes:
    if not isi.startswith(_SIG_PNG):
        raise LampiranDitolak("Berkas bukan gambar PNG yang utuh.")
    keluar, i, pertama, akhir = [_SIG_PNG], len(_SIG_PNG), True, False
    while i + 12 <= len(isi):
        panjang = struct.unpack(">I", isi[i:i + 4])[0]
        jenis = isi[i + 4:i + 8]
        ujung = i + 12 + panjang
        if ujung > len(isi) or (pertama and jenis != b"IHDR"):
            raise LampiranDitolak("Berkas PNG rusak.")
        pertama = False
        if jenis in _PNG_SIMPAN:
            keluar.append(isi[i:ujung])
        i = ujung
        if jenis == b"IEND":
            akhir = True
            break
    if not akhir:
        raise LampiranDitolak("Berkas PNG rusak.")
    return b"".join(keluar)


def bersihkan(isi: bytes) -> tuple:
    """(isi tanpa metadata, mime) dari magic bytes; selain JPEG/PNG = LampiranDitolak."""
    if isi.startswith(b"\xff\xd8\xff"):
        return _jpeg_bersih(isi), MIME_JPEG
    if isi.startswith(_SIG_PNG):
        return _png_bersih(isi), MIME_PNG
    raise LampiranDitolak("Foto harus berupa gambar JPEG atau PNG.", "jenis")


# --- tulis ----------------------------------------------------------------------------------

def _direktori_sesi(sesi_id: int):
    akar = attachments.direktori_lampiran()
    akar.mkdir(parents=True, exist_ok=True)
    direktori = akar / str(int(sesi_id))
    direktori.mkdir(mode=_IZIN_DIREKTORI, exist_ok=True)
    os.chmod(direktori, _IZIN_DIREKTORI)
    return direktori


def _tulis(sesi_id: int, nama: str, isi: bytes) -> None:
    tujuan = _direktori_sesi(sesi_id) / nama
    fd = os.open(tujuan, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), _IZIN_BERKAS)
    with os.fdopen(fd, "wb") as berkas:
        berkas.write(isi)


def _akhiran(mime: str) -> str:
    return ".png" if mime == MIME_PNG else ".jpg"


def jumlah_foto(kon, sesi_id: int) -> int:
    return kon.execute("SELECT COUNT(*) FROM lampiran WHERE sesi_id=? AND nama_berkas LIKE 'tugas-foto-%'",
                       (sesi_id,)).fetchone()[0]


def jumlah_bukan_coretan(kon, sesi_id: int) -> int:
    """Jumlah lampiran sesi selain papan coret (foto kertas dan foto tugas), untuk hitungan yang dilihat anak dan guru."""
    return kon.execute("SELECT COUNT(*) FROM lampiran WHERE sesi_id=? AND nama_berkas NOT LIKE ?",
                       (sesi_id, f"{AWALAN_CORETAN}%")).fetchone()[0]


def simpan_foto(kon, sesi_id: int, isi: bytes) -> int:
    """Simpan satu foto kertas. Kosong, terlalu besar, bukan JPEG/PNG, rusak, atau melewati batas = LampiranDitolak."""
    if not isi:
        raise LampiranDitolak("Belum ada foto yang dipilih.", "kosong")
    if len(isi) > BATAS_FOTO:
        raise LampiranDitolak("Fotonya terlalu besar (maksimal 8 MB).", "besar")
    if jumlah_foto(kon, sesi_id) >= MAKS_FOTO_PER_SESI:
        raise LampiranDitolak(f"Paling banyak {MAKS_FOTO_PER_SESI} foto untuk satu tugas.", "batas")
    bersih, mime = bersihkan(isi)
    nama = f"{AWALAN_FOTO}{secrets.token_hex(8)}{_akhiran(mime)}"
    _tulis(sesi_id, nama, bersih)
    return database.simpan_lampiran(kon, sesi_id, nama, mime=mime, hasil_json="")


def _dekode_coretan(data_url: str) -> Optional[bytes]:
    """Isi PNG dari data URL kanvas; kosong = None (soal tanpa coretan baru)."""
    if data_url == "":
        return None
    if not data_url.startswith(AWALAN_DATA_URL):
        raise LampiranDitolak("Coretan tidak dikenali.")
    try:
        isi = base64.b64decode(data_url[len(AWALAN_DATA_URL):], validate=True)
    except (binascii.Error, ValueError):
        raise LampiranDitolak("Coretan tidak dikenali.") from None
    if len(isi) > BATAS_CORETAN:
        raise LampiranDitolak("Coretan terlalu besar.")
    return isi


def _buang_coretan_lama(kon, sesi_id: int, nomor: int) -> None:
    """Satu coretan per soal: coretan lama soal itu (baris + berkas) diganti, supaya simpan berulang tidak menumpuk."""
    for lid, nama in kon.execute("SELECT id, nama_berkas FROM lampiran WHERE sesi_id=? AND nama_berkas LIKE ?",
                                 (sesi_id, f"{AWALAN_CORETAN}{int(nomor)}-%")).fetchall():
        if _POLA_CORETAN.fullmatch(nama) and int(_POLA_CORETAN.fullmatch(nama).group(1)) == int(nomor):
            kon.execute("DELETE FROM lampiran WHERE id=?", (lid,))
            try:
                (attachments.direktori_lampiran() / str(int(sesi_id)) / nama).unlink()
            except FileNotFoundError:
                pass


def _cek_dimensi_coretan(png: bytes) -> None:
    """IHDR (chunk pertama, dijamin _png_bersih) tidak boleh melebihi batas kanvas; selain itu LampiranDitolak."""
    if len(png) < 24 or png[12:16] != b"IHDR":
        raise LampiranDitolak("Berkas PNG rusak.")
    lebar, tinggi = struct.unpack(">II", png[16:24])
    if not (0 < lebar <= MAKS_LEBAR_CORETAN and 0 < tinggi <= MAKS_TINGGI_CORETAN):
        raise LampiranDitolak("Ukuran coretan tidak sah.", kode="ukuran")


def simpan_coretan(kon, sesi_id: int, nomor: int, data_url: str) -> Optional[int]:
    """Simpan coretan satu soal (PNG dari kanvas), MENGGANTI coretan lama soal itu. Kosong = None tanpa tulis."""
    isi = _dekode_coretan(data_url)
    if isi is None:
        return None
    bersih = _png_bersih(isi)
    _cek_dimensi_coretan(bersih)
    _buang_coretan_lama(kon, sesi_id, nomor)
    nama = f"{AWALAN_CORETAN}{int(nomor)}-{secrets.token_hex(8)}.png"
    _tulis(sesi_id, nama, bersih)
    return database.simpan_lampiran(kon, sesi_id, nama, mime=MIME_PNG, hasil_json="")


# --- baca -----------------------------------------------------------------------------------

def daftar(kon, sesi_id: int) -> Dict[str, object]:
    """`{"foto": [id...], "coretan": {nomor: id terbaru}}` untuk satu sesi (pemanggil sudah memeriksa akses)."""
    foto: List[int] = []
    coretan: Dict[int, int] = {}
    for b in kon.execute("SELECT id, nama_berkas FROM lampiran WHERE sesi_id=? AND nama_berkas LIKE 'tugas-%' "
                         "ORDER BY id", (sesi_id,)):
        nama = b[1]
        if nama.startswith(AWALAN_FOTO):
            foto.append(int(b[0]))
            continue
        cocok = _POLA_CORETAN.fullmatch(nama)
        if cocok:
            coretan[int(cocok.group(1))] = int(b[0])
    return {"foto": foto, "coretan": coretan}


def adalah_berkas_tugas(nama_berkas) -> bool:
    return isinstance(nama_berkas, str) and nama_berkas.startswith("tugas-")


def ambil(kon, sesi_id: int, lampiran_id: int) -> Optional[tuple]:
    """(isi, mime) lampiran tugas milik sesi ini, atau None. Nama berkas dari DB dicek ulang sebelum dibaca."""
    baris = kon.execute("SELECT nama_berkas, mime FROM lampiran WHERE id=? AND sesi_id=?",
                        (lampiran_id, sesi_id)).fetchone()
    if baris is None or not adalah_berkas_tugas(baris[0]) or not re.fullmatch(r"[A-Za-z0-9_-]+\.(?:jpg|png)", baris[0]):
        return None
    try:
        isi = (attachments.direktori_lampiran() / str(int(sesi_id)) / baris[0]).read_bytes()
    except OSError:
        return None
    return isi, (MIME_PNG if baris[0].endswith(".png") else MIME_JPEG)

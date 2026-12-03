"""Pembaca PNG untuk PDF Peta Kemampuan (F6): RGB, RGBA, dan palet 8-bit dengan tRNS, dengan stdlib saja.

Keluaran berupa byte RGB dan byte alfa per piksel, siap dibungkus objek gambar PDF. Format di luar dukungan (abu-abu,
16-bit, interlaced, CRC rusak, tRNS pada RGB) ditolak dengan ValueError, supaya tidak ada gambar salah yang diam-diam.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass

SIGNATURE = b"\x89PNG\r\n\x1a\n"
WARNA_RGB = 2
WARNA_RGBA = 6
WARNA_PALET = 3
BYTE_PER_PIKSEL = {WARNA_RGB: 3, WARNA_RGBA: 4, WARNA_PALET: 1}
KEDALAMAN_DIDUKUNG = 8
MAKS_PIKSEL = 1_000_000  # batas untuk aset merek; gambar lebih besar ditolak
ALFA_PENUH = 255
PENYARING_DIDUKUNG = range(5)


@dataclass(frozen=True)
class GambarPng:
    lebar: int
    tinggi: int
    rgb: bytes
    alfa: bytes


def _chunk_png(data: bytes) -> list:
    """Daftar (tipe, isi) tiap chunk sampai IEND; CRC tiap chunk diperiksa."""
    if not data.startswith(SIGNATURE):
        raise ValueError("bukan berkas PNG")
    keluar, posisi = [], len(SIGNATURE)
    while posisi + 12 <= len(data):
        panjang = struct.unpack(">I", data[posisi:posisi + 4])[0]
        tipe = data[posisi + 4:posisi + 8]
        akhir = posisi + 8 + panjang
        if akhir + 4 > len(data):
            raise ValueError("chunk PNG terpotong")
        isi = data[posisi + 8:akhir]
        crc = struct.unpack(">I", data[akhir:akhir + 4])[0]
        if zlib.crc32(tipe + isi) & 0xFFFFFFFF != crc:
            raise ValueError("CRC chunk PNG tidak cocok")
        keluar.append((tipe, isi))
        posisi = akhir + 4
        if tipe == b"IEND":
            return keluar
    raise ValueError("PNG tanpa chunk IEND")


def _isi_opsional(chunk: list, tipe: bytes):
    return next((isi for nama, isi in chunk if nama == tipe), None)


def _header(chunk: list) -> tuple:
    isi = _isi_opsional(chunk, b"IHDR")
    if isi is None or len(isi) != 13:
        raise ValueError("IHDR PNG tidak valid")
    lebar, tinggi, kedalaman, warna, kompresi, penyaring, interlace = struct.unpack(">IIBBBBB", isi)
    if kedalaman != KEDALAMAN_DIDUKUNG or warna not in BYTE_PER_PIKSEL or kompresi or penyaring:
        raise ValueError("format PNG tidak didukung (hanya RGB, RGBA, atau palet 8-bit)")
    if interlace:
        raise ValueError("PNG interlaced tidak didukung")
    if lebar <= 0 or tinggi <= 0 or lebar * tinggi > MAKS_PIKSEL:
        raise ValueError("ukuran PNG di luar batas")
    return lebar, tinggi, warna


def _paeth(kiri: int, atas: int, kiri_atas: int) -> int:
    prediksi = kiri + atas - kiri_atas
    jarak_kiri, jarak_atas, jarak_pojok = abs(prediksi - kiri), abs(prediksi - atas), abs(prediksi - kiri_atas)
    if jarak_kiri <= jarak_atas and jarak_kiri <= jarak_pojok:
        return kiri
    return atas if jarak_atas <= jarak_pojok else kiri_atas


def _pulihkan_baris(penyaring: int, mentah: bytes, sebelum: bytes, bpp: int) -> bytes:
    if penyaring not in PENYARING_DIDUKUNG:
        raise ValueError("penyaring PNG tidak dikenal")
    keluar = bytearray(len(mentah))
    for i, nilai in enumerate(mentah):
        kiri = keluar[i - bpp] if i >= bpp else 0
        atas = sebelum[i]
        pojok = sebelum[i - bpp] if i >= bpp else 0
        prediksi = (0, kiri, atas, (kiri + atas) // 2, _paeth(kiri, atas, pojok))[penyaring]
        keluar[i] = (nilai + prediksi) & 0xFF
    return bytes(keluar)


def _baris_piksel(aliran: bytes, lebar_baris: int, bpp: int, tinggi: int) -> list:
    panjang = lebar_baris + 1
    if len(aliran) != panjang * tinggi:
        raise ValueError("data piksel PNG tidak sesuai ukuran")
    keluar, sebelum = [], bytes(lebar_baris)
    for indeks in range(tinggi):
        awal = indeks * panjang
        sebelum = _pulihkan_baris(aliran[awal], aliran[awal + 1:awal + panjang], sebelum, bpp)
        keluar.append(sebelum)
    return keluar


def _dari_truecolor(baris: list, warna: int, lebar: int) -> tuple:
    bpp = BYTE_PER_PIKSEL[warna]
    rgb_bagian, alfa_bagian = [], []
    for piksel in baris:
        campur = bytearray(lebar * 3)
        campur[0::3], campur[1::3], campur[2::3] = piksel[0::bpp], piksel[1::bpp], piksel[2::bpp]
        rgb_bagian.append(bytes(campur))
        alfa_bagian.append(piksel[3::4] if warna == WARNA_RGBA else bytes([ALFA_PENUH]) * lebar)
    return b"".join(rgb_bagian), b"".join(alfa_bagian)


def _dari_palet(baris: list, chunk: list) -> tuple:
    plte = _isi_opsional(chunk, b"PLTE")
    if not plte or len(plte) % 3:
        raise ValueError("palet PNG (PLTE) tidak ada atau tidak lengkap")
    trns = _isi_opsional(chunk, b"tRNS") or b""
    jumlah = len(plte) // 3
    tabel_rgb = [plte[3 * i:3 * i + 3] for i in range(jumlah)]
    tabel_alfa = [trns[i] if i < len(trns) else ALFA_PENUH for i in range(jumlah)]
    rgb_bagian, alfa_bagian = [], []
    for piksel in baris:
        if piksel and max(piksel) >= jumlah:
            raise ValueError("indeks palet di luar daftar warna")
        rgb_bagian.append(b"".join(tabel_rgb[i] for i in piksel))
        alfa_bagian.append(bytes(tabel_alfa[i] for i in piksel))
    return b"".join(rgb_bagian), b"".join(alfa_bagian)


def _aliran_idat(chunk: list) -> bytes:
    idat = b"".join(isi for nama, isi in chunk if nama == b"IDAT")
    if not idat:
        raise ValueError("PNG tanpa data IDAT")
    try:
        return zlib.decompress(idat)
    except zlib.error as galat:
        raise ValueError("data IDAT PNG rusak") from galat


def muat_png(data: bytes) -> GambarPng:
    """Dekode PNG RGB, RGBA, atau palet 8-bit menjadi RGB dan alfa; format lain ditolak dengan ValueError."""
    chunk = _chunk_png(bytes(data))
    lebar, tinggi, warna = _header(chunk)
    if warna != WARNA_PALET and _isi_opsional(chunk, b"tRNS") is not None:
        raise ValueError("tRNS hanya didukung untuk palet")
    bpp = BYTE_PER_PIKSEL[warna]
    baris = _baris_piksel(_aliran_idat(chunk), lebar * bpp, bpp, tinggi)
    if warna == WARNA_PALET:
        rgb, alfa = _dari_palet(baris, chunk)
    else:
        rgb, alfa = _dari_truecolor(baris, warna, lebar)
    return GambarPng(lebar=lebar, tinggi=tinggi, rgb=rgb, alfa=alfa)

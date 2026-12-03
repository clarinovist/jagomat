"""Penyusun berkas PDF untuk Peta Kemampuan (F6) dengan stdlib: objek, aliran konten, gambar, dan xref.

Aliran konten tidak dikompres supaya operator teks tetap terbaca. Gambar dan alfanya dikompres FlateDecode dengan
objek SMask terpisah. Nomor objek berurutan mulai 1; xref memakai entri 20 byte. Halaman A4 dengan font merek
TrueType tersemat (`peta_pdf_ttf`, WinAnsi) dan resource yang sama.
"""
from __future__ import annotations

import zlib
from typing import Mapping, Sequence

import peta_pdf_ttf as ttf
from peta_pdf_gambar import FONT as NAMA_FONT, LEBAR_HALAMAN, TINGGI_HALAMAN
from peta_pdf_png import GambarPng

HEADER = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
NOMOR_KATALOG = 1
NOMOR_HALAMAN_INDUK = 2


def _aliran(kamus: str, data: bytes) -> bytes:
    return f"<< {kamus} /Length {len(data)} >>\nstream\n".encode("ascii") + data + b"\nendstream"


def _gambar_objek(gbr: GambarPng, nomor_smask: int | None, rgb: bool) -> bytes:
    kamus = (f"/Type /XObject /Subtype /Image /Width {gbr.lebar} /Height {gbr.tinggi} "
             f"/ColorSpace /{'DeviceRGB' if rgb else 'DeviceGray'} /BitsPerComponent 8 /Filter /FlateDecode")
    if nomor_smask is not None:
        kamus += f" /SMask {nomor_smask} 0 R"
    return _aliran(kamus, zlib.compress(gbr.rgb if rgb else gbr.alfa))


class _Daftar:
    """Objek PDF berurutan; nomor 1 dan 2 dicadangkan untuk katalog dan induk halaman."""

    def __init__(self):
        self.objek = [b"", b""]

    def tambah(self, isi: bytes) -> int:
        self.objek.append(isi)
        return len(self.objek)

    def tulis(self) -> bytes:
        keluar = bytearray(HEADER)
        posisi = []
        for nomor, isi in enumerate(self.objek, start=1):
            posisi.append(len(keluar))
            keluar += f"{nomor} 0 obj\n".encode("ascii") + isi + b"\nendobj\n"
        mulai_xref = len(keluar)
        total = len(self.objek) + 1
        keluar += f"xref\n0 {total}\n".encode("ascii") + b"0000000000 65535 f \n"
        keluar += b"".join(f"{p:010d} 00000 n \n".encode("ascii") for p in posisi)
        keluar += (f"trailer\n<< /Size {total} /Root {NOMOR_KATALOG} 0 R >>\n"
                   f"startxref\n{mulai_xref}\n%%EOF\n").encode("ascii")
        return bytes(keluar)


def _tulis_gambar(daftar: _Daftar, gambar: Mapping[str, GambarPng]) -> dict:
    """Nomor objek XObject per nama; tiap gambar punya objek SMask (alfa) sebelum objek RGB-nya."""
    nomor = {}
    for nama, gbr in gambar.items():
        nomor_smask = daftar.tambah(_gambar_objek(gbr, None, rgb=False))
        nomor[nama] = daftar.tambah(_gambar_objek(gbr, nomor_smask, rgb=True))
    return nomor


def _kamus_halaman(nomor_font: dict, nomor_gambar: dict, nomor_konten: int) -> bytes:
    fonts = " ".join(f"/{nama} {nomor} 0 R" for nama, nomor in nomor_font.items())
    xobject = " ".join(f"/{nama} {nomor} 0 R" for nama, nomor in nomor_gambar.items())
    resources = f"/Font << {fonts} >>" + (f" /XObject << {xobject} >>" if xobject else "")
    return (f"<< /Type /Page /Parent {NOMOR_HALAMAN_INDUK} 0 R /MediaBox [0 0 {LEBAR_HALAMAN:.2f} {TINGGI_HALAMAN:.2f}] "
            f"/Resources << {resources} >> /Contents {nomor_konten} 0 R >>").encode("ascii")


def _tulis_font(daftar: _Daftar) -> dict:
    """Nomor objek font per nama resource (F1 biasa, F2 tebal, F3 judul): berkas FontFile2, deskriptor, lalu kamus font."""
    nomor = {}
    for tebal, nama in NAMA_FONT.items():
        f = ttf.font(tebal)
        kamus, isi = ttf.data_berkas(f)
        nomor_berkas = daftar.tambah(_aliran(kamus, isi))
        nomor_deskriptor = daftar.tambah(ttf.objek_deskriptor(f, nomor_berkas))
        nomor[nama] = daftar.tambah(ttf.objek_font(f, nomor_deskriptor))
    return nomor


def tulis_pdf(halaman: Sequence[str], gambar: Mapping[str, GambarPng]) -> bytes:
    """Berkas PDF dari perintah content stream tiap halaman (berurutan) dan gambar bernama (XObject)."""
    daftar = _Daftar()
    nomor_font = _tulis_font(daftar)
    nomor_gambar = _tulis_gambar(daftar, gambar)
    nomor_halaman = []
    for perintah in halaman:
        nomor_konten = daftar.tambah(_aliran("", perintah.encode("cp1252")))
        nomor_halaman.append(daftar.tambah(_kamus_halaman(nomor_font, nomor_gambar, nomor_konten)))
    kids = " ".join(f"{nomor} 0 R" for nomor in nomor_halaman)
    daftar.objek[NOMOR_KATALOG - 1] = f"<< /Type /Catalog /Pages {NOMOR_HALAMAN_INDUK} 0 R >>".encode("ascii")
    daftar.objek[NOMOR_HALAMAN_INDUK - 1] = (f"<< /Type /Pages /Kids [{kids}] /Count {len(nomor_halaman)} >>"
                                             ).encode("ascii")
    return daftar.tulis()

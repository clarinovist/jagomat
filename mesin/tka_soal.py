"""Bank soal Tryout TKA kelas 6: bentuk data, pemeriksaan, dan sakelar tayang. Murni, tanpa DB.

Soal asli ada di modul data `tka_data_<n>` (dibuat `scripts/tka_impor.py`). Selama data atau berkas PDF belum lengkap
dipakai soal contoh, dan halaman TKA tertutup (`terbuka()` False) kecuali env `TKA_PRATINJAU=1`.
`publik()` tidak pernah memuat kunci atau pembahasan.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import logging
import os
import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterator, Optional

import tka_bahan
import tka_gambar
import tka_keliru
import tka_langkah

_log = logging.getLogger(__name__)

KELAS_TKA = 6
JUMLAH_SOAL = 30
MENIT = 75
NOMOR_TRYOUT = (1, 2, 3)
ENV_PRATINJAU = "TKA_PRATINJAU"
# Merek dan kalimat tetap yang dipakai semua halaman TKA.
NAMA_TRYOUT = "Tryout TKA Jagomat"
CATATAN_MAPEL = "Matematika · Bahasa Indonesia menyusul"
KALIMAT_JUAL = "Jagonya Matematika, lengkap untuk TKA."
BUKAN_PENYELENGGARA = "Jagomat bukan penyelenggara TKA dan tidak berafiliasi dengan Kemendikdasmen."
KELOMPOK = ("Bilangan", "Geometri dan pengukuran", "Data")
BENTUK = ("pg", "banyak", "bs")
# bentuk -> (jumlah opsi, jumlah kunci yang sah). "bs": kunci = pernyataan BENAR, boleh tidak ada atau semua.
ATURAN_BENTUK = MappingProxyType({"pg": (4, range(1, 2)), "banyak": (4, range(2, 4)), "bs": (3, range(0, 4))})

_MATERI_PER_KELOMPOK = (
    (KELOMPOK[0], (
        "Pecahan senilai, dengan gambar dan simbol",
        "Membandingkan dan mengurutkan pecahan",
        "Hubungan pecahan, desimal, dan persen",
        "Tambah, kurang, kali, bagi bilangan cacah",
        "Tambah dan kurang pecahan",
        "Kali dan bagi pecahan dengan bilangan asli",
        "Kelipatan, faktor, KPK, dan FPB",
    )),
    (KELOMPOK[1], (
        "Bentuk segitiga, segiempat, segi banyak",
        "Bangun ruang dilihat dari atas, depan, samping",
        "Panjang benda dengan satuan baku",
        "Hubungan satuan panjang (mm sampai km)",
        "Volume benda dengan satuan baku",
        "Hubungan satuan volume (ml sampai kl)",
        "Berat benda dengan satuan baku",
        "Hubungan satuan berat (mg sampai kg)",
        "Waktu",
        "Hubungan satuan waktu",
        "Kecepatan",
        "Keliling dan luas bangun datar",
        "Volume kubus, balok, dan gabungannya",
        "Besar sudut",
        "Menaksir ukuran",
    )),
    (KELOMPOK[2], (
        "Penyajian data: gambar, piktogram, diagram batang, tabel",
        "Mengambil informasi dan memakai data",
    )),
)
# Materi -> kelompok; urutannya = urutan saran belajar.
MATERI = MappingProxyType({materi: kelompok for kelompok, daftar in _MATERI_PER_KELOMPOK for materi in daftar})

# "<" atau ">" sebagai pembanding boleh; yang ditolak hanya yang berbentuk tag/komentar HTML.
_POLA_TAG = re.compile(r"<(?:/?[A-Za-z]|!|\?)[^<>]*>")
_PENANDA_GAMBAR = "[gambar"
PANJANG_SIDIK = 12


@dataclass(frozen=True)
class Soal:
    no: int
    materi: str
    kelompok: str
    bentuk: str
    tanya: str
    opsi: tuple
    kunci: tuple
    bahas: str
    gambar: str = ""


def _tipe_sah(butir) -> bool:
    if not isinstance(butir, Soal):
        return False
    teks = (butir.materi, butir.kelompok, butir.bentuk, butir.tanya, butir.bahas, butir.gambar)
    return (type(butir.no) is int and all(isinstance(nilai, str) for nilai in teks)
            and isinstance(butir.opsi, tuple) and all(isinstance(nilai, str) for nilai in butir.opsi)
            and isinstance(butir.kunci, tuple) and all(type(nilai) is int for nilai in butir.kunci))


def _masalah_opsi(butir: Soal) -> Iterator[str]:
    if butir.bentuk not in BENTUK:
        yield "bentuk soal tidak dikenal"
        return
    jumlah_opsi, jumlah_kunci = ATURAN_BENTUK[butir.bentuk]
    rapi = [" ".join(opsi.split()) for opsi in butir.opsi]
    if len(rapi) != jumlah_opsi:
        yield "jumlah pilihan harus %d, ada %d" % (jumlah_opsi, len(rapi))
    if not all(rapi):
        yield "ada pilihan kosong"
    if len(set(rapi)) != len(rapi):
        yield "ada pilihan kembar"
    if len(set(butir.kunci)) != len(butir.kunci) or not all(0 <= i < jumlah_opsi for i in butir.kunci):
        yield "kunci menunjuk pilihan yang tidak ada atau berulang"
    elif len(butir.kunci) not in jumlah_kunci:
        yield "jumlah kunci tidak cocok dengan bentuk soal"


def _masalah_teks(butir: Soal) -> Iterator[str]:
    if not butir.tanya.strip():
        yield "teks soal kosong"
    if not butir.bahas.strip():
        yield "pembahasan kosong"
    semua = (butir.tanya, butir.bahas) + butir.opsi
    if any(_PENANDA_GAMBAR in teks.lower() for teks in semua):
        yield "masih memuat penanda [GAMBAR"
    if any(_POLA_TAG.search(teks) for teks in semua):
        yield "memuat tag HTML"


def _masalah_butir(butir: Soal) -> Iterator[str]:
    if butir.materi not in MATERI:
        yield "materi tidak dikenal"
    elif MATERI[butir.materi] != butir.kelompok:
        yield "kelompok tidak cocok dengan materi"
    yield from _masalah_opsi(butir)
    yield from _masalah_teks(butir)
    if butir.gambar and butir.gambar not in tka_gambar.GAMBAR:
        yield "gambar tidak dikenal"


def _masalah_paket(soal: tuple) -> Iterator[str]:
    if len(soal) != JUMLAH_SOAL:
        yield "jumlah soal harus %d, ada %d" % (JUMLAH_SOAL, len(soal))
    for urutan, butir in enumerate(soal, 1):
        if not _tipe_sah(butir):
            yield "Soal %d: susunan data tidak sah" % urutan
            continue
        if butir.no != urutan:
            yield "Soal %d: nomor harus urut, tertulis %d" % (urutan, butir.no)
        yield from ("Soal %d: %s" % (urutan, masalah) for masalah in _masalah_butir(butir))


def periksa(soal: tuple) -> tuple:
    """Daftar masalah satu tryout; kosong berarti sah."""
    return tuple(_masalah_paket(soal))


def _dari_data(nomor: int) -> Optional[tuple]:
    """Soal asli dari `tka_data_<nomor>`; None bila modulnya belum ada atau isinya tidak sah."""
    nama = "tka_data_%d" % nomor
    try:
        soal = tuple(importlib.import_module(nama).SOAL)
    except ModuleNotFoundError as galat:
        if galat.name != nama:
            _log.error("data tryout %d gagal dimuat: modul lain tidak ditemukan", nomor)
        return None
    except Exception as galat:  # batas modul data: berkas rusak tidak boleh menjatuhkan halaman lain
        _log.error("data tryout %d gagal dimuat: %s", nomor, type(galat).__name__)
        return None
    masalah = periksa(soal)
    if masalah:
        _log.error("data tryout %d tidak sah: %d masalah", nomor, len(masalah))
        return None
    return soal


def _nomor_sah(nomor: int) -> int:
    if nomor not in NOMOR_TRYOUT:
        raise ValueError("nomor tryout tidak dikenal")
    return nomor


def tryout(nomor: int) -> tuple:
    soal = _dari_data(_nomor_sah(nomor))
    if soal is not None:
        return soal
    import tka_contoh  # modul itu memakai `Soal` dari sini

    return tka_contoh.SOAL


def contoh(nomor: int) -> bool:
    """True bila yang dipakai soal contoh."""
    return _dari_data(_nomor_sah(nomor)) is None


def pratinjau() -> bool:
    return os.environ.get(ENV_PRATINJAU) == "1"


def siap() -> bool:
    """Ketiga tryout dari data yang sah DAN semua berkas PDF ada."""
    return (all(_dari_data(nomor) is not None for nomor in NOMOR_TRYOUT)
            and all(tka_bahan.ada(kode) for kode in tka_bahan.BERKAS))


def terbuka() -> bool:
    return pratinjau() or siap()


def publik(nomor: int) -> list:
    """Soal untuk halaman tryout: TANPA kunci dan pembahasan."""
    return [{"no": s.no, "materi": s.materi, "kelompok": s.kelompok, "bentuk": s.bentuk, "tanya": s.tanya,
             "opsi": list(s.opsi), "gambar": tka_gambar.svg(s.gambar)} for s in tryout(nomor)]


def _kunci_sumber(nomor: int) -> dict:
    soal = tryout(nomor)
    return {"kunci": [list(s.kunci) for s in soal], "bahas": [s.bahas for s in soal]}


def kunci(nomor: int) -> dict:
    """Kunci, pembahasan sumber, langkah singkat, dan keterangan pilihan salah, urut nomor. `bahas` tetap ada untuk
    halaman versi lama yang masih terbuka di HP anak dan untuk soal yang belum punya langkah."""
    soal, sidik_soal = tryout(nomor), sidik(nomor)
    return {**_kunci_sumber(nomor), "langkah": tka_langkah.untuk(nomor, soal, sidik_soal),
            "keliru": tka_keliru.untuk(nomor, soal, sidik_soal)}


def sidik(nomor: int) -> str:
    """Sidik isi tryout, supaya jawaban tersimpan tidak menempel ke soal yang sudah direvisi.

    Langkah singkat dan keterangan pilihan salah tidak ikut: mengubah cara menjelaskan tidak boleh menghapus jawaban
    anak yang sedang mengerjakan."""
    isi = json.dumps([publik(nomor), _kunci_sumber(nomor)], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(isi.encode("utf-8")).hexdigest()[:PANJANG_SIDIK]

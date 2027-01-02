"""Bank soal Tryout TKA Bahasa Indonesia kelas 6: bentuk data, pemeriksaan, dan sakelar tayang. Murni, tanpa DB.

Kisi-kisi: Perka BSKAP 047/H/AN/2025. Yang diuji hanya membaca, pada teks informasi dan teks fiksi 150-200 kata (puisi
dikecualikan). Soal ada di `tka_bindo_data_<n>` (`TEKS` dan `SOAL`), terbuka sejak keputusan
Pemilik 2 Jan 2027 selama semua paket sah; env `TKA_BINDO=0` menutupnya tanpa rilis kode. `publik()` tidak pernah memuat kunci, pembahasan, bukti, atau alasan pengecoh.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import logging
import os
import re
from collections import Counter
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterator, Mapping, Optional

_log = logging.getLogger(__name__)

JUMLAH_SOAL = 30
MENIT = 75
NOMOR_TRYOUT = (1, 2, 3)
ENV_TAYANG = "TKA_BINDO"  # tidak diisi = terbuka; nilai selain "1" menutup
KELOMPOK = ("Pemahaman tekstual", "Pemahaman inferensial", "Evaluasi dan apresiasi")
# Jumlah soal per kompetensi: rancangan Jagomat, dokumen resmi tidak menyebutnya.
SEBARAN = MappingProxyType({KELOMPOK[0]: 12, KELOMPOK[1]: 11, KELOMPOK[2]: 7})
SEBARAN_BENTUK = MappingProxyType({"pg": 18, "banyak": 6, "bs": 6})
JENIS_TEKS = ("informasi", "fiksi", "puisi")
SOAL_PER_TEKS = 3
KATA_TEKS = range(150, 201)
KATA_PUISI = range(40, 121)
ATURAN_BENTUK = MappingProxyType({"pg": (4, range(1, 2)), "banyak": (4, range(2, 4)), "bs": (3, range(0, 4))})
KUNCI_TERPANJANG_MAKS = 7  # dari 18 soal pilihan ganda; lebih dari ini kuncinya bisa ditebak dari panjangnya
LETAK_KUNCI_MIN = 3  # tiap huruf A-D menjadi kunci paling sedikit sekian kali
PANJANG_SIDIK = 12

_MATERI_PER_KELOMPOK = (
    (KELOMPOK[0], (
        "Arti kosakata umum dan khusus",
        "Mengenali benda atau tokoh dari kata dalam teks",
        "Menyusun kembali isi teks (ikhtisar atau bagan)",
        "Menemukan informasi yang tertulis",
    )),
    (KELOMPOK[1], (
        "Menyimpulkan ide pokok, amanat, tokoh, dan peristiwa",
        "Menyimpulkan perubahan tokoh, benda, atau latar",
        "Menjelaskan makna ungkapan",
    )),
    (KELOMPOK[2], (
        "Menghubungkan isi teks dengan kehidupan sehari-hari",
        "Menilai kesesuaian antarbagian teks",
        "Menyimpulkan perasaan terhadap isi cerita",
    )),
)
MATERI = MappingProxyType({materi: kelompok for kelompok, daftar in _MATERI_PER_KELOMPOK for materi in daftar})
_POLA_KATA = re.compile(r"[\w\-/]+", re.UNICODE)
_POLA_TAG = re.compile(r"<(?:/?[A-Za-z]|!|\?)[^<>]*>")


@dataclass(frozen=True)
class Teks:
    """Satu bacaan. `isi` = paragraf (puisi: bait, baris dipisah "\\n"). `rujukan` = dasar fakta teks informasi, untuk guru."""
    kode: str
    jenis: str
    judul: str
    isi: tuple
    rujukan: str = ""


@dataclass(frozen=True)
class Soal:
    """`bukti` = kutipan persis dari bacaan yang mendasari kunci. `pengecoh` = {indeks pilihan salah: salah baca yang
    melahirkannya}; `bukti` dan `pengecoh` hanya untuk pemeriksa soal."""
    no: int
    teks: str
    materi: str
    kelompok: str
    bentuk: str
    tanya: str
    opsi: tuple
    kunci: tuple
    bahas: str
    bukti: tuple
    pengecoh: Mapping[int, str]


def jumlah_kata(teks: Teks) -> int:
    return sum(len(_POLA_KATA.findall(bagian)) for bagian in teks.isi)


def _masalah_teks(teks: Teks) -> Iterator[str]:
    if teks.jenis not in JENIS_TEKS:
        yield "jenis bacaan tidak dikenal"
    batas = KATA_PUISI if teks.jenis == "puisi" else KATA_TEKS
    if jumlah_kata(teks) not in batas:
        yield "panjang bacaan %d kata, harus %d-%d" % (jumlah_kata(teks), batas[0], batas[-1])
    if not teks.judul.strip() or not all(bagian.strip() for bagian in teks.isi):
        yield "judul atau paragraf kosong"
    if teks.jenis == "informasi" and not teks.rujukan.strip():
        yield "teks informasi tanpa rujukan fakta"
    if any(_POLA_TAG.search(bagian) for bagian in (teks.judul,) + teks.isi):
        yield "bacaan memuat tag HTML"


def _masalah_opsi(soal: Soal) -> Iterator[str]:
    if soal.bentuk not in ATURAN_BENTUK:
        yield "bentuk soal tidak dikenal"
        return
    jumlah_opsi, jumlah_kunci = ATURAN_BENTUK[soal.bentuk]
    rapi = [" ".join(opsi.split()).lower() for opsi in soal.opsi]
    if len(rapi) != jumlah_opsi or not all(rapi) or len(set(rapi)) != len(rapi):
        yield "pilihan kurang, kosong, atau kembar"
    if len(set(soal.kunci)) != len(soal.kunci) or not all(0 <= i < jumlah_opsi for i in soal.kunci):
        yield "kunci menunjuk pilihan yang tidak ada atau berulang"
    elif len(soal.kunci) not in jumlah_kunci:
        yield "jumlah kunci tidak cocok dengan bentuk soal"
    if set(soal.pengecoh) != set(range(jumlah_opsi)) - set(soal.kunci):
        yield "alasan pengecoh tidak lengkap"


def _masalah_isi(soal: Soal, teks: Optional[Teks]) -> Iterator[str]:
    if MATERI.get(soal.materi) != soal.kelompok:
        yield "materi dan kelompok tidak cocok"
    if not soal.tanya.strip() or not soal.bahas.strip():
        yield "pertanyaan atau pembahasan kosong"
    if any(_POLA_TAG.search(t) for t in (soal.tanya, soal.bahas) + soal.opsi):
        yield "memuat tag HTML"
    if teks is None:
        yield "bacaan tidak ada"
        return
    utuh = " ".join(" ".join(teks.isi).split())
    if not soal.bukti or not all(kutipan.strip() and " ".join(kutipan.split()) in utuh for kutipan in soal.bukti):
        yield "bukti tidak dikutip persis dari bacaan"


def _masalah_susunan(teks: tuple, soal: tuple) -> Iterator[str]:
    if [s.no for s in soal] != list(range(1, JUMLAH_SOAL + 1)):
        yield "nomor soal harus 1 sampai %d berurutan" % JUMLAH_SOAL
    if [s.teks for s in soal] != [t.kode for t in teks for _ in range(SOAL_PER_TEKS)]:
        yield "tiap bacaan harus diikuti %d soal berurutan" % SOAL_PER_TEKS
    if Counter(s.kelompok for s in soal) != SEBARAN:
        yield "sebaran kompetensi tidak sesuai"
    if Counter(s.bentuk for s in soal) != SEBARAN_BENTUK:
        yield "sebaran bentuk soal tidak sesuai"
    if {s.materi for s in soal} != set(MATERI):
        yield "ada subkompetensi yang belum ditanyakan"
    jenis = Counter(t.jenis for t in teks)
    if jenis["informasi"] != 5 or jenis["puisi"] != 1:
        yield "bacaan harus 5 informasi, 4 cerita, dan 1 puisi"


def _masalah_tebakan(soal: tuple) -> Iterator[str]:
    ganda = [s for s in soal if s.bentuk == "pg" and len(s.opsi) == 4 and len(s.kunci) == 1]
    terpanjang = sum(all(len(s.opsi[s.kunci[0]]) > len(o) for i, o in enumerate(s.opsi) if i != s.kunci[0]) for s in ganda)
    if terpanjang > KUNCI_TERPANJANG_MAKS:
        yield "kunci terlalu sering menjadi pilihan terpanjang (%d)" % terpanjang
    letak = Counter(s.kunci[0] for s in ganda)
    if any(letak[i] < LETAK_KUNCI_MIN for i in range(4)):
        yield "letak kunci tidak merata"


def periksa(teks: tuple, soal: tuple) -> tuple:
    """Daftar masalah satu tryout; kosong berarti sah."""
    peta = {t.kode: t for t in teks}
    return (tuple("Bacaan %s: %s" % (t.kode, m) for t in teks for m in _masalah_teks(t))
            + tuple("Soal %d: %s" % (s.no, m) for s in soal
                    for m in (*_masalah_opsi(s), *_masalah_isi(s, peta.get(s.teks))))
            + tuple(_masalah_susunan(teks, soal)) + tuple(_masalah_tebakan(soal)))


def _paket(nomor: int) -> Optional[tuple]:
    """(TEKS, SOAL) dari `tka_bindo_data_<nomor>`; None bila belum ada atau isinya tidak sah."""
    if nomor not in NOMOR_TRYOUT:
        raise ValueError("nomor tryout tidak dikenal")
    nama = "tka_bindo_data_%d" % nomor
    try:
        modul = importlib.import_module(nama)
        teks, soal = tuple(modul.TEKS), tuple(modul.SOAL)
        masalah = periksa(teks, soal)
    except ModuleNotFoundError as galat:
        if galat.name != nama:
            _log.error("data Bahasa Indonesia %d gagal dimuat: modul lain tidak ditemukan", nomor)
        return None
    except Exception as galat:  # batas modul data: berkas rusak tidak boleh menjatuhkan halaman lain
        _log.error("data Bahasa Indonesia %d gagal dimuat: %s", nomor, type(galat).__name__)
        return None
    if masalah:
        _log.error("data Bahasa Indonesia %d tidak sah: %d masalah", nomor, len(masalah))
        return None
    return teks, soal


def terbuka() -> bool:
    return os.environ.get(ENV_TAYANG, "1") == "1" and all(_paket(nomor) is not None for nomor in NOMOR_TRYOUT)


def _isi(nomor: int) -> tuple:
    paket = _paket(nomor)
    if paket is None:
        raise LookupError("tryout Bahasa Indonesia %d belum siap" % nomor)
    return paket


def bacaan(nomor: int) -> list:
    """Bacaan urut, tanpa rujukan: {"kode", "jenis", "judul", "isi"}."""
    return [{"kode": t.kode, "jenis": t.jenis, "judul": t.judul, "isi": list(t.isi)} for t in _isi(nomor)[0]]


def publik(nomor: int) -> list:
    return [{"no": s.no, "teks": s.teks, "materi": s.materi, "kelompok": s.kelompok, "bentuk": s.bentuk,
             "tanya": s.tanya, "opsi": list(s.opsi), "gambar": ""} for s in _isi(nomor)[1]]


def kunci(nomor: int) -> dict:
    soal = _isi(nomor)[1]
    return {"kunci": [list(s.kunci) for s in soal], "bahas": [s.bahas for s in soal]}


def sidik(nomor: int) -> str:
    """Sidik isi tryout, supaya jawaban tersimpan tidak menempel ke soal yang sudah direvisi."""
    isi = json.dumps([bacaan(nomor), publik(nomor), kunci(nomor)], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(isi.encode("utf-8")).hexdigest()[:PANJANG_SIDIK]

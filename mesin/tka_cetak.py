"""Kerangka pembuat soal TKA berparameter: bentuk cetakan, saringan angka, dan susunan butir jadi.

Pola sama dengan `contest_core`: sampel parameter -> bangun soal -> hitung ulang kunci dengan cara kedua. Bedanya, tiap
cetakan juga mendaftar SEMUA cara salah yang umum (`jebakan`), termasuk yang tidak jadi pilihan. Parameter ditolak bila
ada cara salah yang kebetulan menghasilkan jawaban benar, atau ada dua pilihan yang senilai.

Modul murni: tanpa DB, jaringan, atau LLM. Hasilnya draf: belum dipakai halaman mana pun sampai diperiksa guru.
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable, Iterator, Mapping, Optional

import tka_langkah
import tka_soal
from catalog_exact import format_angka

MAKS_PERCOBAAN = 400
MAKS_KETERANGAN = 40
MAKS_HITUNGAN = 48
MAKS_TANYA = 420
# Bagian soal "bs" yang boleh berjawaban seragam (semua benar atau semua salah); selebihnya angkanya diganti.
PELUANG_SERAGAM = 1 / 3


class ParameterTidakSah(ValueError):
    """Angka acak tidak memenuhi syarat soal; coba angka lain."""


class GagalMembuatSoal(RuntimeError):
    """Cetakan tidak menghasilkan soal sah dalam batas percobaan."""


@dataclass(frozen=True)
class Pilihan:
    """Satu pilihan atau pernyataan.

    `nilai`: nilai kanonik untuk membandingkan (Fraction/int/tuple/str), bukan teksnya: 1/2 dan 2/4 bernilai sama.
    `keliru`: (keterangan singkat, hitungan keliru); wajib untuk pilihan yang tidak benar, kosong untuk yang benar.
    `cara`: hitungan singkat per pilihan, wajib untuk bentuk "banyak" dan "bs".
    """

    teks: str
    nilai: object
    benar: bool = False
    keliru: tuple = ()
    cara: str = ""


@dataclass(frozen=True)
class Bahan:
    """Isi soal sebelum pilihannya diacak. `langkah`: pasangan (keterangan, hitungan), wajib untuk "pg"."""

    tanya: str
    pilihan: tuple
    langkah: tuple = ()
    gambar: str = ""
    alt: str = ""


@dataclass(frozen=True)
class Cetakan:
    """`hitung(p)` = kunci lewat cara KEDUA (bukan rumus yang dipakai `bangun`).

    "pg": nilai kanonik jawaban. "banyak"/"bs": tuple bool per pilihan, urut seperti `Bahan.pilihan`.
    `jebakan(p)` = ((nama cara salah, jawaban menurut cara itu), ...) dengan bentuk jawaban yang sama seperti `hitung`.
    """

    id: str
    materi: str
    bentuk: str
    sampel: Callable[[random.Random], Mapping]
    bangun: Callable[[Mapping], Bahan]
    hitung: Callable[[Mapping], object]
    jebakan: Callable[[Mapping], tuple]


@dataclass(frozen=True)
class Butir:
    """Soal jadi: isi publik, kunci, langkah, dan salah langkah per pilihan (indeks -> pasangan)."""

    cetakan: str
    materi: str
    kelompok: str
    bentuk: str
    tanya: str
    opsi: tuple
    kunci: tuple
    langkah: tuple
    keliru: Mapping
    gambar: str = ""
    alt: str = ""


def angka(nilai) -> str:
    """Angka Indonesia: titik ribuan, koma desimal, pecahan berulang a/b."""
    teks = format_angka(nilai)
    if "/" in teks:
        return teks
    bulat, koma, pecahan = teks.partition(",")
    return "{:,}".format(int(bulat)).replace(",", ".") + koma + pecahan


def pecahan(pembilang: int, penyebut: int) -> str:
    """Pecahan apa adanya (tidak disederhanakan), untuk menampilkan hasil antara."""
    return "%d/%d" % (pembilang, penyebut)


def rupiah(nilai: int) -> str:
    return "Rp" + angka(nilai)


def campuran(nilai) -> str:
    """Pecahan di atas 1 ditulis campuran ("3 1/4"), untuk cerita; yang lain sama dengan `angka`."""
    pecah = Fraction(nilai)
    utuh, sisa = divmod(pecah.numerator, pecah.denominator)
    if not sisa:
        return angka(utuh)
    bagian = "%d/%d" % (sisa, pecah.denominator)
    return "%s %s" % (angka(utuh), bagian) if utuh else bagian


def syarat(benar: bool, alasan: str) -> None:
    if not benar:
        raise ParameterTidakSah(alasan)


def _kunci_bahan(bentuk: str, pilihan: tuple):
    if bentuk == "pg":
        benar = [p.nilai for p in pilihan if p.benar]
        syarat(len(benar) == 1, "pilihan ganda harus punya tepat satu jawaban")
        return benar[0]
    return tuple(p.benar for p in pilihan)


def _masalah_pilihan(bentuk: str, p: Pilihan) -> Iterator[str]:
    if p.benar and p.keliru:
        yield "pilihan benar tidak boleh punya salah langkah: %s" % p.teks
    if not p.benar and len(p.keliru) != 2:
        yield "pilihan salah tanpa salah langkah: %s" % p.teks
    if p.keliru and (len(p.keliru[0]) > MAKS_KETERANGAN or len(p.keliru[1]) > MAKS_HITUNGAN):
        yield "salah langkah terlalu panjang: %s" % (p.keliru,)
    if bentuk != "pg" and not p.cara:
        yield "pilihan tanpa hitungan: %s" % p.teks


def _masalah_bahan(cetakan: Cetakan, bahan: Bahan) -> Iterator[str]:
    """Kesalahan penulis cetakan; bukan soal angka yang kurang beruntung."""
    jumlah, _ = tka_soal.ATURAN_BENTUK[cetakan.bentuk]
    if len(bahan.pilihan) != jumlah:
        yield "jumlah pilihan harus %d" % jumlah
    for p in bahan.pilihan:
        yield from _masalah_pilihan(cetakan.bentuk, p)
    if not 0 < len(bahan.tanya) <= MAKS_TANYA:
        yield "panjang teks soal tidak wajar"
    if cetakan.bentuk == "pg" and not 1 <= len(bahan.langkah) <= tka_langkah.LANGKAH_MAKS:
        yield "langkah harus 1 sampai %d" % tka_langkah.LANGKAH_MAKS
    if bool(bahan.gambar) != bool(bahan.alt):
        yield "gambar dan teks alternatif harus berpasangan"


def saring(cetakan: Cetakan, p: Mapping, bahan: Bahan) -> None:
    """ParameterTidakSah bila angkanya membuat soal tidak bisa membedakan anak yang paham dan yang keliru."""
    kunci = _kunci_bahan(cetakan.bentuk, bahan.pilihan)
    jebakan = cetakan.jebakan(p)
    if not jebakan:
        raise ValueError("%s: daftar cara salah kosong" % cetakan.id)
    for nama, jawaban in jebakan:
        syarat(jawaban != kunci, "cara salah '%s' menghasilkan jawaban benar" % nama)
    nilai = [x.nilai for x in bahan.pilihan]
    syarat(len(set(nilai)) == len(nilai), "dua pilihan senilai")
    teks = [" ".join(x.teks.split()).casefold() for x in bahan.pilihan]
    syarat(len(set(teks)) == len(teks), "dua pilihan berteks sama")
    _, jumlah_kunci = tka_soal.ATURAN_BENTUK[cetakan.bentuk]
    syarat(sum(x.benar for x in bahan.pilihan) in jumlah_kunci, "jumlah jawaban benar tidak cocok")


def _jadikan(cetakan: Cetakan, bahan: Bahan, rng: random.Random) -> Butir:
    """Acak urutan pilihan; kunci, hitungan, dan salah langkah ikut berpindah."""
    acak = rng.sample(bahan.pilihan, len(bahan.pilihan))
    return Butir(
        cetakan=cetakan.id, materi=cetakan.materi, kelompok=tka_soal.MATERI[cetakan.materi], bentuk=cetakan.bentuk,
        tanya=bahan.tanya, opsi=tuple(x.teks for x in acak),
        kunci=tuple(i for i, x in enumerate(acak) if x.benar),
        langkah=bahan.langkah if cetakan.bentuk == "pg" else tuple(x.cara for x in acak),
        keliru={i: x.keliru for i, x in enumerate(acak) if not x.benar},
        gambar=bahan.gambar, alt=bahan.alt)


def _satu_kali(cetakan: Cetakan, rng: random.Random) -> Butir:
    p = cetakan.sampel(rng)
    bahan = cetakan.bangun(p)
    masalah = tuple(_masalah_bahan(cetakan, bahan))
    if masalah:
        raise ValueError("%s: %s" % (cetakan.id, "; ".join(masalah)))
    if cetakan.hitung(p) != _kunci_bahan(cetakan.bentuk, bahan.pilihan):
        raise ValueError("%s: kunci berbeda dari hitungan kedua, parameter %r" % (cetakan.id, p))
    saring(cetakan, p, bahan)
    return _jadikan(cetakan, bahan, rng)


def _batasi_seragam(butir: Butir, boleh: bool) -> None:
    """Anak yang mendapat "semua salah" bisa mengira belum menjawab, jadi soal seperti itu dibuat jarang."""
    syarat(butir.bentuk != "bs" or boleh or 0 < len(butir.kunci) < len(butir.opsi), "jawaban seragam dibatasi")


def buat(cetakan: Cetakan, benih) -> Butir:
    """Satu soal yang lolos saringan. Benih yang sama selalu menghasilkan soal yang sama."""
    rng = random.Random("%s|%s" % (cetakan.id, benih))
    boleh_seragam = random.Random("%s|%s|seragam" % (cetakan.id, benih)).random() < PELUANG_SERAGAM
    alasan: Optional[ParameterTidakSah] = None
    for _ in range(MAKS_PERCOBAAN):
        try:
            butir = _satu_kali(cetakan, rng)
            _batasi_seragam(butir, boleh_seragam)
            return butir
        except ParameterTidakSah as galat:
            alasan = galat
    raise GagalMembuatSoal("%s gagal: %s" % (cetakan.id, alasan))


def setara(a, b) -> bool:
    """Dua nilai angka sama besar, apa pun bentuk tulisannya."""
    return Fraction(a) == Fraction(b)

"""Pencarian jenis soal untuk admin Lomba > Video: murni, tanpa I/O.

Pembuat video memegang daftar video (`lomba_video_daftar`) yang judulnya sering beda dari nama jenis di aplikasi, jadi tiap
jenis dicari lewat nomor, judul, dan judul YouTube videonya, plus kode, nama jenis, id template, dan nama bank. Aturan:
kueri hanya dibaca sampai "|" pertama (judul unggahan lengkap membawa "| Kelas 3-4 SD"); kueri berupa satu angka (boleh
didahului "video"/"nomor"/"no") cocok persis dengan nomor video; selain itu semua kata harus cocok, angka murni harus sama
utuh, kata lain cukup sebagai potongan kata.
"""
from __future__ import annotations

import re
from itertools import dropwhile
from typing import Optional, Sequence, Tuple

import admin_lomba_video_pages as pages
import lomba_video_daftar

PEMISAH_JUDUL = "|"
KATA_DEPAN_NOMOR = frozenset({"video", "nomor", "no"})
_ANGKA_KALI_ANGKA = re.compile(r"(?<=[0-9])\s*x\s*(?=[0-9])")
_BUKAN_KATA = re.compile(r"[\W_]+")
_ANGKA = re.compile(r"[0-9]+")


def rapikan(kueri: str) -> str:
    """Kueri seperti yang ditampilkan kembali ke admin: tanpa spasi tepi, paling panjang `MAKS_PANJANG_CARI`."""
    return kueri.strip()[:pages.MAKS_PANJANG_CARI]


def _kata(teks: str) -> Tuple[str, ...]:
    """Kata ternormalisasi, dipakai sama untuk kueri dan indeks: "4 × 4" = "4x4", tanda baca dan "_" = spasi."""
    rapat = _ANGKA_KALI_ANGKA.sub("x", teks.casefold().replace("×", "x"))
    return tuple(k for k in _BUKAN_KATA.split(rapat) if k)


def _nomor_dicari(kata: Sequence[str]) -> Optional[int]:
    """Nomor video bila kueri hanya satu angka (sesudah kata depan dibuang); None bila kueri berupa kata."""
    sisa = tuple(dropwhile(lambda k: k in KATA_DEPAN_NOMOR, kata))
    if len(sisa) != 1 or _ANGKA.fullmatch(sisa[0]) is None:
        return None
    return int(sisa[0])


def _indeks(jenis: pages.Jenis) -> Tuple[str, ...]:
    video = lomba_video_daftar.video_untuk(jenis.template_id)
    teks = (jenis.nama, jenis.template_id, pages.nama_bank_pendek(jenis.bank_id))
    if video is not None:
        teks += ("video nomor", str(video.nomor), video.judul, video.judul_youtube, video.keluarga)
    return tuple(k for bagian in teks for k in _kata(bagian))


def _ada_di(kata: str, indeks: Sequence[str]) -> bool:
    if _ANGKA.fullmatch(kata) is not None:
        return kata in indeks
    return any(kata in k for k in indeks)


def _cocok_kata(jenis: pages.Jenis, kata: Sequence[str]) -> bool:
    indeks = _indeks(jenis)
    return all(_ada_di(k, indeks) for k in kata)


def _cocok_nomor(jenis: pages.Jenis, nomor: int) -> bool:
    video = lomba_video_daftar.video_untuk(jenis.template_id)
    return video is not None and video.nomor == nomor


def cari(kueri: str, semua: Sequence[pages.Jenis]) -> Optional[Tuple[pages.Jenis, ...]]:
    """Jenis yang cocok, urutan mengikuti `semua`; None bila kueri tanpa satu kata pun (tampilkan daftar bank biasa)."""
    kata = _kata(kueri.split(PEMISAH_JUDUL, 1)[0])
    if not kata:
        return None
    nomor = _nomor_dicari(kata)
    if nomor is not None:
        return tuple(j for j in semua if _cocok_nomor(j, nomor))
    return tuple(j for j in semua if _cocok_kata(j, kata))

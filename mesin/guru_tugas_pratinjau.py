"""Pratinjau soal Buat tugas v2 (T4d-4): seed dipilih server, soal dibangkitkan tanpa menulis apa pun.

Soal pratinjau memakai generator yang sama dengan pembuatan sesi (`database.buat_lembar`) dan level yang sama dengan
`teacher_pages.buat_sesi_seed_baru`, jadi soal yang tampil = soal yang tersimpan bila "Kirim tugas ini" memakai seed
itu. Token pratinjau mengikat seed ke isian yang dipratinjau (target, topik, kesulitan, jumlah), sehingga seed tidak
bisa dipakai dengan isian lain. Tenggat sengaja tidak ikut diikat: boleh diubah setelah pratinjau.
"""
from __future__ import annotations

import re
import secrets
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

import database
import form_token
import guru_jadwal_http as jadwal_http
import guru_tugas_buat as gtb
import guru_tugas_kompetensi as gkom
import question_context
from generator import Lembar

AKSI_PRATINJAU = "pratinjau"
AKSI_KIRIM = "kirim"
AKSI_SAH = (AKSI_PRATINJAU, AKSI_KIRIM)
DOMAIN_PRATINJAU = b"guru-tugas-pratinjau-v1:"
SEED_MAKS = 9_999_999
POLA_SEED = re.compile(r"[1-9][0-9]{0,6}")
KALI_COBA_SEED = 500

Sasaran = Sequence[Tuple[int, Optional[str]]]


def aksi_token(isian: Mapping, seed: int) -> str:
    """Pengikat token pratinjau: isian yang dipratinjau beserta seed-nya. Kompetensi kosong = format lama persis."""
    dasar = "pratinjau:%s|%s|%s|%d|%d" % (isian["untuk"], isian["topik"], isian["kesulitan"], isian["jumlah"], seed)
    kompetensi = isian.get("kompetensi", gkom.KOSONG)
    return dasar if kompetensi == gkom.KOSONG else "%s|%s" % (dasar, kompetensi)


def buat_token(principal, sesi, isian: Mapping, seed: int) -> str:
    return form_token.buat_token(principal, sesi, domain=DOMAIN_PRATINJAU, aksi=aksi_token(isian, seed))


def token_sah(principal, sesi, token, isian: Mapping, seed: int) -> bool:
    return form_token.token_sah(principal, sesi, token, domain=DOMAIN_PRATINJAU, aksi=aksi_token(isian, seed))


def seed_terpakai(siswa_ids: Sequence[int]) -> Set[int]:
    """Seed yang sudah dipakai salah satu anak itu. Baca saja."""
    if not siswa_ids:
        return set()
    tanda = ",".join("?" * len(siswa_ids))
    with jadwal_http._buka_belajar_baca() as kon:
        baris = kon.execute(f"SELECT DISTINCT seed FROM sesi WHERE siswa_id IN ({tanda})", tuple(siswa_ids)).fetchall()
    return {int(r[0]) for r in baris}


def pilih_seed(siswa_ids: Sequence[int], kecuali: Optional[int] = None) -> Optional[int]:
    """Seed acak 1..SEED_MAKS yang belum dipakai anak sasaran mana pun; None bila tak ketemu."""
    terpakai = seed_terpakai(siswa_ids)
    for _ in range(KALI_COBA_SEED):
        kandidat = secrets.randbelow(SEED_MAKS) + 1
        if kandidat not in terpakai and kandidat != kecuali:
            return kandidat
    return None


def level_pakai(siswa_id: int, level: Optional[str]) -> Optional[str]:
    """Level yang dipakai pembuatan sesi: level target bila ada, atau level kelas anak (jalur Sedang, level None)."""
    return level if level is not None else gtb.tingkat_anak(siswa_id)


def _lembar_level(seed: int, topik: str, jumlah: int, level: str, kompetensi: str) -> Lembar:
    """Lembar satu level: jalur lama memakai komposisi level; kompetensi memakai urutan template yang sama dengan kirim."""
    if kompetensi == gkom.KOSONG:
        return database.buat_lembar(seed, level=level, topik=topik, jumlah_soal=jumlah)
    return database.buat_lembar(seed, urutan=gkom.urutan(kompetensi, jumlah), level=level, topik=topik,
                                jumlah_soal=jumlah)


def blok_per_level(seed: int, topik: str, jumlah: int, sasaran: Sasaran,
                   kompetensi: str = gkom.KOSONG) -> List[Tuple[str, Lembar]]:
    """Soal per level efektif, semua dari `seed` yang sama. Murni: tidak menulis apa pun.

    Dipanggil dengan palang yang sama seperti `session_store.buat_sesi`; ValueError bila materi/templat belum dibuka.
    """
    question_context.pastikan_materi_dibuka([topik])
    hasil: Dict[str, Lembar] = {}
    for level in dict.fromkeys(level_pakai(sid, lv) for sid, lv in sasaran):
        lembar = _lembar_level(seed, topik, jumlah, level, kompetensi)
        hasil.setdefault(lembar.level, lembar)
    return list(hasil.items())

"""Aturan murni antrean periksa guru (D2a): nomor soal, komentar, aksi, dan bentuk baris tinjauan. Tanpa I/O.

Penanda "selesai diperiksa" disimpan sebagai baris nomor `NOMOR_PENANDA_SELESAI` dengan bahas=1 dan komentar kosong
(tabel `tinjauan_tugas` tidak punya kolom khusus). Nomor soal nyata selalu mulai dari 1.
"""
from __future__ import annotations

from typing import List, Mapping, Sequence, Tuple

import guru_catatan_aturan as catatan_aturan
from guru_catatan_bentuk import MAKS_KOMENTAR_TINJAU

MAKS_KOMENTAR = MAKS_KOMENTAR_TINJAU
MAKS_NOMOR = 60  # batas CHECK `soal_ke` di DDL; latihan biasa 10 soal
NOMOR_PENANDA_SELESAI = 0
AKSI_SIMPAN = "simpan"
AKSI_SELESAI = "selesai"
AKSI_SAH = (AKSI_SIMPAN, AKSI_SELESAI)
STATUS_BENAR = "benar"
STATUS_SALAH = "salah"
STATUS_BELUM_DINILAI = "belum_dinilai"
STATUS_TIDAK_DIKERJAKAN = "tidak_dikerjakan"


def periksa_nomor(nomor) -> None:
    """Nomor soal bilangan bulat murni (bool ditolak) dalam 1..MAKS_NOMOR."""
    if type(nomor) is not int or not 1 <= nomor <= MAKS_NOMOR:
        raise ValueError("Nomor soal tidak sah.")


def normalisasi_komentar(teks) -> str:
    """Komentar bersih; lebih dari MAKS_KOMENTAR atau berisi karakter kontrol = ValueError."""
    return catatan_aturan.normalisasi_teks(teks, MAKS_KOMENTAR)


def bentuk_soal(soal: Sequence[Mapping]) -> List[Tuple[int, bool, str]]:
    """(nomor, bahas, komentar) per soal, urut nomor. Nomor ganda atau daftar kosong = ValueError."""
    if not soal:
        raise ValueError("Daftar soal tidak boleh kosong.")
    baris = []
    for item in soal:
        periksa_nomor(item["nomor"])
        if type(item["bahas"]) is not bool:
            raise ValueError("Tanda bahas harus bool.")
        baris.append((item["nomor"], item["bahas"], normalisasi_komentar(item["komentar"])))
    nomor = [n for n, _bahas, _komentar in baris]
    if len(set(nomor)) != len(nomor):
        raise ValueError("Nomor soal ganda.")
    return sorted(baris)


def status_soal(jawaban_id, benar) -> str:
    """Status satu soal dari hasil latihan. `benar` sama artinya dengan `skor_ringkas` (1 = benar)."""
    if jawaban_id is None:
        return STATUS_TIDAK_DIKERJAKAN
    if benar == 1:
        return STATUS_BENAR
    if benar == 0:
        return STATUS_SALAH
    return STATUS_BELUM_DINILAI

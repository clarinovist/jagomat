"""Rute admin baca-saja `/admin/kurikulum` (papan Kurikulum Merdeka per kelas) dan `/admin/kurikulum/buat`.

Papan hanya merender bab kelas terpilih (`?kelas=`, bawaan 1) dan menyiapkan token form CP per grup bila
sesinya berkuki; `Pratinjau soal` (dulu "Buat soal") membangkitkan contoh dari generator tanpa menulis apa pun.
Semua hanya membaca DB (agregat COUNT tabel `soal`, peta CP): DB tak terbaca = kolom "–",
halaman tetap 200. Non-admin mendapat 404 identik. Query di luar kunci yang dikenal atau bernilai tak sah = 404.
"""
from __future__ import annotations

import logging
import random
import sqlite3
from typing import Dict, Optional, Tuple

import admin_http as h
import admin_kurikulum_buat_pages as buat_ui
import admin_kurikulum_cp_http as cp_http
import admin_kurikulum_cp_pages as cp_ui
import admin_kurikulum_merdeka_pages as ui
import admin_kurikulum_pages as peta_ui
import cetakan_ai
import cetakan_ai_store as kuota_ai
import kurikulum_buat_soal as buat
import kurikulum_kelas as kk
import kurikulum_kelas_hitung as hitung
import kurikulum_override as override

RUTE = ui.RUTE
RUTE_BUAT = buat_ui.RUTE
JUDUL = "Kurikulum"
SUBJUDUL = "Materi per kurikulum dan kelas, serta jenis soal Jagomat yang melatihnya."
JUDUL_BUAT = "Pratinjau soal"
KUNCI_QUERY_PAPAN = frozenset({"kelas"})
KUNCI_QUERY_BUAT = frozenset({"kelas", "bab", "jumlah", "seed"})
MAKS_DIGIT = 10
PESAN_GAGAL_BUAT = "Soal belum dapat dibuat untuk bab ini."
_LOG = logging.getLogger(__name__)


def _angka_ketat(nilai: Optional[str]) -> int:
    """Bilangan bulat desimal kanonik (tanpa nol di depan, tanda, atau spasi); selain itu ValueError."""
    if nilai is None or not nilai.isascii() or not nilai.isdigit() or len(nilai) > MAKS_DIGIT or str(int(nilai)) != nilai:
        raise ValueError("angka tidak sah")
    return int(nilai)


def _parameter_buat(query: Dict[str, str]) -> Tuple[kk.Kelas, kk.Bab, int, Optional[int]]:
    """(kelas, bab, jumlah, seed|None) tervalidasi ketat; apa pun yang tak sah = ValueError (404)."""
    kelas, nomor = _angka_ketat(query.get("kelas")), _angka_ketat(query.get("bab"))
    ditemukan = hitung.cari_bab(kelas, nomor)
    if ditemukan is None:
        raise ValueError("bab tidak ada")
    jumlah = _angka_ketat(query["jumlah"]) if "jumlah" in query else buat.JUMLAH_BAWAAN
    if jumlah not in buat.JUMLAH_PILIHAN:
        raise ValueError("jumlah tidak sah")
    seed = None
    if "seed" in query:
        seed = _angka_ketat(query["seed"])
        if not buat.SEED_MIN <= seed <= buat.SEED_MAKS:
            raise ValueError("seed tidak sah")
    return ditemukan[0], ditemukan[1], jumlah, seed


def _draf_ai_tersedia() -> bool:
    """Tautan draf AI hanya bila kunci ada DAN kuota terbaca dan tersisa; dihitung sekali per render."""
    return cetakan_ai.aktif() and (kuota_ai.sisa_hari_ini() or 0) > 0


def _kelas_dari_query(query: Dict[str, str]) -> int:
    """Kelas aktif dari `?kelas=` (bawaan 1); nilai di luar 1–6 atau bentuk tak sah = ValueError (404)."""
    if "kelas" not in query:
        return kk.KELAS[0].kelas
    kelas = _angka_ketat(query["kelas"])
    if not any(k.kelas == kelas for k in kk.KELAS):
        raise ValueError("kelas tidak ada")
    return kelas


def _tokens_cp(penangan, principal, items):
    """{(topik, grup): (csrf, tinjauan)} untuk form CP per baris; None = sesi baca-saja (tanpa kuki)."""
    if principal.metode != "cookie":
        return None
    hasil = {}
    for item in items:
        kunci = (item.topik_id, item.grup_kode)
        try:
            tokens = cp_http._tokens(penangan, principal, kunci, item.revisi)
        except PermissionError:
            return None
        if tokens:
            hasil[kunci] = tokens[cp_ui.AKSI_UBAH_CP]
    return hasil


def _isi_papan(penangan, principal, kelas_aktif: int) -> str:
    pemakaian = hitung.pemakaian_per_template_level()
    # Variasi (enumerasi generator, mahal saat cache dingin) hanya untuk kelas yang dibuka; kelas lain cukup status.
    per_kelas = tuple((k.kelas, hitung.ringkasan_kelas(k, pemakaian, hitung_variasi=k.kelas == kelas_aktif))
                      for k in kk.KELAS)
    peta_cp = override.daftar_cp()
    celah = len(peta_ui.butir_sd_tanpa_soal(peta_cp))
    return ui.halaman(per_kelas, pemakaian is not None, _draf_ai_tersedia(), kelas_aktif=kelas_aktif,
                      cp=peta_cp, token_cp=_tokens_cp(penangan, principal, peta_cp),
                      celah_sd=celah, total_soal=None if pemakaian is None else sum(pemakaian.values()))


def _tabel(penangan, principal, kelas_aktif: int) -> None:
    try:
        isi = _isi_papan(penangan, principal, kelas_aktif)
    except (sqlite3.Error, OSError) as galat:
        _LOG.warning("Katalog kurikulum tak terbaca: %s", galat)
        isi = ui.galat_halaman()
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "kurikulum", isi, penangan=penangan, judul=JUDUL, subjudul=SUBJUDUL))


def _halaman_buat(penangan, principal) -> None:
    try:
        kelas, bab, jumlah, seed = _parameter_buat(h._query(penangan, diizinkan=KUNCI_QUERY_BUAT))
    except ValueError:
        h._tidak_ada(penangan)
        return
    if seed is None:
        seed = random.SystemRandom().randint(buat.SEED_MIN, buat.SEED_MAKS)
    try:
        hasil = buat.buat_soal_bab(kelas.kelas, bab, jumlah, seed)
        isi = buat_ui.halaman(kelas.kelas, bab, hasil, jumlah, seed)
    except (RuntimeError, ValueError, KeyError):
        h._galat(penangan, 500, PESAN_GAGAL_BUAT)
        return
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "kurikulum", isi, penangan=penangan, judul=JUDUL_BUAT, subjudul=buat_ui.subjudul(bab),
        aksi_header=buat_ui.aksi_kepala(kelas.kelas, bab.nomor, jumlah), jejak=buat_ui.jejak()))


def tangani_get(penangan, jalur) -> bool:
    if jalur not in (RUTE, RUTE_BUAT):
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    if jalur == RUTE_BUAT:
        _halaman_buat(penangan, principal)
        return True
    try:
        kelas_aktif = _kelas_dari_query(h._query(penangan, diizinkan=KUNCI_QUERY_PAPAN))
    except ValueError:
        h._tidak_ada(penangan)
        return True
    _tabel(penangan, principal, kelas_aktif)
    return True

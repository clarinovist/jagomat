"""Rute admin `/admin/cek-topik`: topik Cek Kemampuan gratis per kelas + ubah label orang tua.

Satu-satunya tindakan tulis di halaman ini adalah label untuk orang tua. Formnya sama dengan
`/admin/kurikulum/label` (POST ke rute yang sudah ada: csrf, tinjauan terikat sesi, `label`, dan sandi
admin), satu form per topik kelas yang dibuka. Handler label lama tidak berubah. GET hanya membaca.

`?ubah=<kelas>` membuka baris kelas itu tanpa JavaScript. Nilai di luar kelas cek atau kunci query asing =
404 identik rute admin tak dikenal. Data yang tak terbaca menampilkan kartu galat (200), bukan daftar kosong.
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Dict, Optional, Tuple

import admin_cek_topik_pages as ui
import admin_http as h
import admin_security
import cek_gratis_skor as skor
import kurikulum_override as override
import question_context

_LOG = logging.getLogger(__name__)
RUTE = ui.RUTE
JUDUL = "Topik Cek Kemampuan"
SUBJUDUL = ui.COPY_KEPALA
AKSI_UBAH_LABEL = "ubah_label_kurikulum"
KUNCI_QUERY = frozenset({ui.KUNCI_UBAH})
KELAS_UBAH = frozenset(str(k) for k in ui.KELAS_CEK)
PESAN_TERLARANG = "Masuk melalui formulir untuk mengubah label."


def _ubah_dari_query(query: dict) -> Optional[int]:
    """Kelas yang baris labelnya terbuka; nilai di luar kelas cek = ValueError (404)."""
    if ui.KUNCI_UBAH not in query:
        return None
    kelas = query[ui.KUNCI_UBAH]
    if type(kelas) is not str or kelas not in KELAS_UBAH:
        raise ValueError("kelas tidak dikenal")
    return int(kelas)


def _peta_label() -> dict:
    return {item.topik_id: item for item in override.daftar_label()}


def _jumlah_per_kelas() -> dict:
    """Jumlah soal cek per kelas; sakelar blueprint dibaca dari DB, jadi dihitung di handler, bukan di renderer."""
    return {kelas: skor.jumlah_soal_untuk_kelas(kelas) for kelas in ui.KELAS_CEK}


def _tinjauan_topik(akun, sesi, item) -> str:
    return admin_security.buat_tinjauan(akun, sesi, AKSI_UBAH_LABEL, {
        "target_id": item.topik_id, "target_revisi": item.revisi})


def _token_label(penangan, principal, ubah: Optional[int], label: dict) -> Optional[Dict[str, Tuple[str, str]]]:
    """{topik_id: (csrf, tinjauan)} untuk tiap topik kelas yang dibuka; None untuk sesi tanpa kuki (baca-saja)."""
    if ubah is None or principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    csrf = h._csrf(akun, sesi)
    return {t: (csrf, _tinjauan_topik(akun, sesi, label[t])) for t in ui.topik_kelas(ubah) if t in label}


def _kirim(penangan, principal, isi: str) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "cek-topik", isi, penangan=penangan, judul=JUDUL, subjudul=SUBJUDUL))


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        query = h._query(penangan, diizinkan=KUNCI_QUERY)
        ubah = _ubah_dari_query(query)
        dasar_aktif = question_context.materi_dasar_aktif()
        jumlah = _jumlah_per_kelas()
        label = _peta_label()
        boleh_ubah = principal.metode == "cookie"
        token_label = _token_label(penangan, principal, ubah, label)
    except PermissionError:
        h._galat(penangan, 403, PESAN_TERLARANG)
        return True
    except ValueError:
        h._tidak_ada(penangan)
        return True
    except (sqlite3.Error, OSError) as galat:
        _LOG.warning("Data topik cek tak terbaca: %s", galat)
        _kirim(penangan, principal, ui.galat_halaman())
        return True
    _kirim(penangan, principal, ui.halaman(
        dasar_aktif, label=label, ubah=ubah, token_label=token_label, boleh_ubah=boleh_ubah, jumlah=jumlah))
    return True

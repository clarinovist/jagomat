"""Rute admin `/admin/cek-topik`: topik Cek Kemampuan gratis per kelas + ubah label orang tua.

Satu-satunya tindakan tulis di halaman ini adalah label untuk orang tua. Formnya sama
dengan `/admin/kurikulum/label` (POST ke rute yang sudah ada: csrf, tinjauan terikat sesi,
`label`, dan sandi admin); handler label lama tidak berubah. GET hanya membaca.

`?ubah=<topik_id>` membuka satu baris `<details>` tanpa JavaScript. Nilai di luar daftar
topik berlabel atau kunci query asing = 404 identik rute admin tak dikenal.
"""
from __future__ import annotations

from typing import Optional, Tuple

import admin_cek_topik_pages as ui
import admin_http as h
import admin_security
import cek_gratis_skor as skor
import kurikulum_katalog as kat
import kurikulum_override as override
import question_context

RUTE = ui.RUTE
JUDUL = "Topik Cek Kemampuan"
SUBJUDUL = ui.COPY_KEPALA
AKSI_UBAH_LABEL = "ubah_label_kurikulum"
KUNCI_QUERY = frozenset({ui.KUNCI_UBAH})


def _ubah_dari_query(query: dict) -> Optional[str]:
    """Topik yang baris labelnya terbuka; nilai di luar daftar topik berlabel = ValueError (404)."""
    if ui.KUNCI_UBAH not in query:
        return None
    topik_id = query[ui.KUNCI_UBAH]
    if type(topik_id) is not str or topik_id not in kat.label_awam():
        raise ValueError("topik tidak dikenal")
    return topik_id


def _peta_label() -> dict:
    return {item.topik_id: item for item in override.daftar_label()}


def _jumlah_per_kelas() -> dict:
    """Jumlah soal cek per kelas; sakelar blueprint dibaca dari DB, jadi dihitung di handler, bukan di renderer."""
    return {kelas: skor.jumlah_soal_untuk_kelas(kelas) for kelas in ui.KELAS_CEK}


def _token_label(penangan, principal, ubah: Optional[str], label: dict) -> Optional[Tuple[str, str]]:
    """(csrf, tinjauan) untuk baris terbuka; None untuk sesi tanpa kuki (halaman baca-saja)."""
    if ubah is None or principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    item = label[ubah]
    tinjauan = admin_security.buat_tinjauan(akun, sesi, AKSI_UBAH_LABEL, {
        "target_id": ubah, "target_revisi": item.revisi})
    return h._csrf(akun, sesi), tinjauan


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
        h._galat(penangan, 403, "Masuk melalui formulir untuk mengubah label.")
        return True
    except ValueError:
        h._tidak_ada(penangan)
        return True
    h._kirim_privat(penangan, h._halaman_admin(
        principal, "cek-topik",
        ui.halaman(dasar_aktif, label=label, ubah=ubah, token_label=token_label,
                   boleh_ubah=boleh_ubah, jumlah=jumlah),
        penangan=penangan, judul=JUDUL, subjudul=SUBJUDUL,
    ))
    return True

"""Rute guru Lomba Panel Guru v2 (7d): GET `/guru/lomba` dan POST `/guru/lomba/tugaskan`.

Gerbang yang gagal = 404 identik rute tak dikenal (`lembaga_http._tidak_ada`), tanpa tulis: principal bukan guru,
sakelar Panel Guru v2 mati, sakelar `OSN_LOMBA` mati, atau (GET) tak ada anak ditugaskan ke event aktif (KP-26).
Asal sama untuk POST dicek dispatcher `web.py` sebelum modul ini.

POST, berhenti tanpa tulis pada langkah pertama yang gagal: gerbang (404), isian (400), event bawaan harus aktif (404),
token terikat event (403), tiap id lolos `guru_akses` (404 untuk SEMUA id bila satu gagal), kelas peserta dan event lain
(400). Tanpa anak dipilih: PRG 303 `?galat=pilih`. Sukses: tulis dalam satu transaksi lalu PRG 303 `?hasil=ditugaskan`.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import time
import urllib.parse
from typing import Dict, List, Optional

import contest_assignment_store as AS
import contest_event as CE
import contest_gate
import database
import form_token
import guru_akses
import guru_jadwal_http as jadwal_http
import guru_lomba_baca as baca
import guru_lomba_pages as halaman
import guru_lomba_tugas as tugas
import guru_panel_http
import lembaga_http

_log = logging.getLogger(__name__)
RUTE = halaman.RUTE
RUTE_TUGASKAN = halaman.RUTE_TUGASKAN
DOMAIN = b"guru-lomba-tugaskan-v1:"
AWAL_AKSI = "tugaskan:"
_POLA_ID = re.compile(r"[1-9][0-9]{0,9}")
KUNCI_FORM = frozenset({"token", "siswa"})
BATAS_FORM = 4096
MAKS_ISIAN = tugas.MAKS_ANAK_PER_TUGAS + 2   # id + token + satu cadangan; lebih dari itu ditolak parser


class _Tolak(Exception):
    """Permintaan ditolak tanpa tulis; `kode` = status HTTP (404 identik, 403 token, 400 isian atau aturan)."""

    def __init__(self, kode: int):
        super().__init__(kode)
        self.kode = kode


def _hidup() -> bool:
    return guru_panel_http.v2_aktif() and contest_gate.aktif()


def _sekarang() -> int:
    return int(time.time())


def _aksi(event_id: str) -> str:
    return AWAL_AKSI + event_id


def _buat_token(principal, penangan, event_id: str) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN, aksi=_aksi(event_id))


def _menu(principal) -> list:
    gerbang = guru_panel_http._gerbang(principal)
    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
    catatan, periksa = guru_panel_http._lencana(principal, gerbang)
    return guru_panel_http.item_menu(gerbang, catatan=catatan, periksa=periksa, v2=True)


def _parameter(jalur_penuh: str) -> Dict[str, str]:
    kueri = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query)
    return {nama: nilai[0] for nama, nilai in kueri.items() if len(nilai) == 1}


def _halaman(penangan, principal, params: Dict[str, str]) -> Optional[bytes]:
    """Isi halaman, atau None bila event tak aktif / tak ada anak ditugaskan / baca gagal (404 identik)."""
    epoch = _sekarang()
    baku = jadwal_http._kini()
    try:
        with database.buka() as kon:
            data = baca.muat_halaman(kon, principal, epoch, baku)
            if data is None:
                return None
            token = _buat_token(principal, penangan, data.event_id)
    except sqlite3.Error as galat:
        _log.warning("halaman lomba guru tidak terbaca: %s", type(galat).__name__)
        return None
    return halaman.halaman(
        data, token=token, menu=_menu(principal), nama_guru=guru_panel_http._nama_guru(principal),
        wa=guru_panel_http._wa_guru(principal) or "", hasil=params.get("hasil", ""), galat=params.get("galat", ""))


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    """GET `/guru/lomba`; False bila bukan jalur ini."""
    if jalur != RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not _hidup():
        lembaga_http._tidak_ada(penangan)
        return True
    isi = _halaman(penangan, principal, _parameter(jalur_penuh))
    if isi is None:
        lembaga_http._tidak_ada(penangan)
        return True
    penangan._kirim_privat(isi)
    return True


# --- POST Tugaskan -----------------------------------------------------------------------------

def _baca_isian(penangan) -> Optional[Dict[str, List[str]]]:
    """Isian urlencoded dengan kunci yang dikenal dan tepat satu token; None bila bentuknya tidak sah."""
    if penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    tubuh = penangan._baca_tubuh(BATAS_FORM)
    if tubuh is None:
        return None
    try:
        pasangan = urllib.parse.parse_qs(tubuh.decode("utf-8", "strict"), keep_blank_values=True,
                                         max_num_fields=MAKS_ISIAN)
    except (UnicodeDecodeError, ValueError):
        return None
    if not set(pasangan) <= KUNCI_FORM or len(pasangan.get("token", [])) != 1:
        return None
    return pasangan


def _ids_dari_isian(pasangan: Dict[str, List[str]]) -> List[int]:
    """Id anak unik dan urut; format salah atau lebih dari batas = 400 tanpa tulis."""
    mentah = pasangan.get("siswa", [])
    if any(_POLA_ID.fullmatch(nilai) is None for nilai in mentah):
        raise _Tolak(400)
    ids = list(dict.fromkeys(int(nilai) for nilai in mentah))
    if len(ids) > tugas.MAKS_ANAK_PER_TUGAS:
        raise _Tolak(400)
    return ids


def _event_aktif(kon) -> str:
    """Event yang dipakai Tugaskan (`CE.id_bawaan`); tidak aktif = rute tak tersedia (404)."""
    event_id = CE.id_bawaan(kon)
    if not CE.aktif(kon, event_id):
        raise _Tolak(404)
    return event_id


def _periksa_token(penangan, principal, pasangan: Dict[str, List[str]], event_id: str) -> None:
    if not form_token.token_sah(principal, penangan._ambil_token(), pasangan["token"][0],
                                domain=DOMAIN, aksi=_aksi(event_id)):
        raise _Tolak(403)


def _periksa_akses(kon, principal, ids: List[int]) -> None:
    """Setiap anak WAJIB lolos `guru_akses`; satu saja gagal = 404 untuk seluruh permintaan."""
    if not all(guru_akses.boleh_siswa(kon, principal, sid) for sid in ids):
        raise _Tolak(404)


def _periksa_penugasan(kon, ids: List[int], event_id: str) -> None:
    """Kelas di luar rentang event, atau anak sudah aktif di event lain = 400 (tidak dipindahkan diam-diam)."""
    rentang = baca.rentang_kelas(kon, event_id)
    kelas = baca.kelas_anak(kon, ids)
    for sid in ids:
        if tugas.sudah_event_lain(AS.ambil(kon, sid), event_id, kon) or tugas.di_luar_rentang(kelas.get(sid), rentang):
            raise _Tolak(400)


def _tulis(kon, principal, ids: List[int], event_id: str) -> None:
    if not kon.in_transaction:
        kon.execute("BEGIN IMMEDIATE")
    tugas.atur_ke_event(kon, ids, event_id, principal.pengguna, _sekarang())


def _tugaskan(penangan, principal, pasangan: Dict[str, List[str]]) -> str:
    """Query tujuan PRG bila berhasil atau tanpa pilihan; melempar `_Tolak` bila ditolak (tanpa tulis)."""
    ids_mentah = _ids_dari_isian(pasangan)
    with database.buka() as kon:
        event_id = _event_aktif(kon)
        _periksa_token(penangan, principal, pasangan, event_id)
        if not ids_mentah:
            return "?galat=pilih"
        _periksa_akses(kon, principal, ids_mentah)
        _periksa_penugasan(kon, ids_mentah, event_id)
        _tulis(kon, principal, ids_mentah, event_id)
    return "?hasil=ditugaskan"


def _jawab_tolak(penangan, kode: int) -> None:
    if kode == 404:
        lembaga_http._tidak_ada(penangan)
    else:
        penangan._tolak_isian(kode)


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/guru/lomba/tugaskan`; False bila bukan jalur ini."""
    if jalur != RUTE_TUGASKAN:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not _hidup():
        lembaga_http._tidak_ada(penangan)
        return True
    pasangan = _baca_isian(penangan)
    if pasangan is None:
        penangan._tolak_isian()
        return True
    try:
        query = _tugaskan(penangan, principal, pasangan)
    except _Tolak as tolak:
        _jawab_tolak(penangan, tolak.kode)
        return True
    lembaga_http._alihkan(penangan, RUTE + query)
    return True

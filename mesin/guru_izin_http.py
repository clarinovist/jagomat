"""Ketersediaan pekan + izin guru di halaman `/guru/jadwal-tetap`; POST `/guru/izin` dan `/guru/izin/batal` (Fase 1-2).

Identitas HANYA dari sesi (`id_akun` principal peran guru). Bukan guru, gerbang jadwal tetap mati, atau sakelar izin mati
= 404 identik rute tak dikenal (`lembaga_http._tidak_ada`) tanpa membaca/membuat DB. Urutan POST: gerbang + principal
(404), laju (429), form persis kunci (400), token (403), domain (`guru_izin`: tanggal >= H-minimal, alasan <= 200,
batal hanya izin milik sendiri yang menunggu; milik guru lain = 404 identik tanpa tulis). Sukses = PRG 303.
"""
from __future__ import annotations

import logging
import sqlite3
import urllib.parse
from datetime import timedelta
from typing import Optional

import admin_store_core
import form_token
import guru_izin
import guru_izin_aturan
import guru_jadwal_http as jadwal_http
import guru_jadwal_tetap_dasar as tetap
import guru_ketersediaan_pages as halaman
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import kapasitas
import kapasitas_baca as kb
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju
from support_pages import halaman_pesan

_log = logging.getLogger(__name__)
DOMAIN_TOKEN = b"guru-izin-v1:"
AKSI_AJUKAN = "ajukan"
BATAS_FORM = 1024
RUTE_KEMBALI = "/guru/jadwal-tetap"
JUDUL_TOLAK = "Izin belum bisa disimpan"
_GALAT_BACA = (dsr.GalatJadwalPrivate, tetap.GalatTetap, admin_store_core.StoreBelumSiap, sqlite3.Error, OSError,
               ValueError)


def _token(principal, penangan, aksi: str) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN, aksi=aksi)


def _token_sah(principal, penangan, token, aksi: str) -> bool:
    return form_token.token_sah(principal, penangan._ambil_token(), token, domain=DOMAIN_TOKEN, aksi=aksi)


def _pekan(guru: str, senin):
    peta, _gm, _sesi = kb.baca_pekan(senin)
    return [(senin + timedelta(days=i), kapasitas.ruas_hari(peta, guru, senin + timedelta(days=i))) for i in range(7)]


def _izin_view(penangan, principal) -> Optional[dict]:
    if not guru_izin_aturan.aktif():
        return None
    import guru_izin_penanganan
    import guru_kalender_baca
    daftar = guru_izin.izin_guru(principal.id_akun)
    minimal = guru_izin_aturan.hari_minimal()
    disetujui = [i.id for i in daftar if i.status == guru_izin.PUTUSAN_SETUJU]
    kini = jadwal_http._kini()
    dampak = {i.id: guru_kalender_baca.hitung_sesi_terdampak(principal.id_akun, i.tanggal, kini) for i in daftar}
    return {"daftar": daftar, "token_ajukan": _token(principal, penangan, AKSI_AJUKAN),
            "penanganan": guru_izin_penanganan.teks_per_izin(disetujui),
            "dampak": dampak,
            "token_batal": {i.id: _token(principal, penangan, "batal:%d" % i.id) for i in daftar
                            if i.status == guru_izin.STATUS_MENUNGGU},
            "hari_minimal": minimal, "tanggal_min": (kb.hari_ini() + timedelta(days=minimal)).isoformat()}


def pekan_aman(guru: str, senin):
    """Ruas tujuh hari pekan `senin` untuk guru; None bila galat baca (bagian itu diganti pesan aman)."""
    try:
        return _pekan(guru, senin)
    except _GALAT_BACA as galat:
        _log.warning("ketersediaan guru tidak terbaca: %s", type(galat).__name__)
        return None


def izin_aman(penangan, principal):
    """(view izin atau None bila sakelar mati, galat baca?)."""
    try:
        return _izin_view(penangan, principal), False
    except _GALAT_BACA as galat:
        _log.warning("izin guru tidak terbaca: %s", type(galat).__name__)
        return None, True


def _tolak(penangan, kode: int, teks: str) -> None:
    import html
    isi = halaman_pesan(JUDUL_TOLAK, "<h1>%s</h1><p>%s</p>" % (html.escape(JUDUL_TOLAK), html.escape(teks)))
    penangan._kirim_privat(isi, kode)


def _form(penangan) -> Optional[dict]:
    tubuh = penangan._baca_tubuh(BATAS_FORM)
    if tubuh is None or penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    try:
        pasangan = urllib.parse.parse_qs(tubuh.decode("utf-8", "strict"), keep_blank_values=True,
                                         strict_parsing=bool(tubuh), max_num_fields=4)
    except (UnicodeDecodeError, ValueError):
        return None
    if any(len(v) != 1 for v in pasangan.values()):
        return None
    return {k: v[0] for k, v in pasangan.items()}


def _ajukan(penangan, principal) -> None:
    data = _form(penangan)
    if data is None or set(data) != {"token", "tanggal", "alasan"}:
        penangan._tolak_isian()
        return
    if not _token_sah(principal, penangan, data["token"], AKSI_AJUKAN):
        penangan._tolak_isian(403)
        return
    try:
        guru_izin.ajukan(principal.id_akun, data["tanggal"], data["alasan"], kini=jadwal_http._kini(),
                         hari_minimal=guru_izin_aturan.hari_minimal())
    except jd.JadwalKonflik as galat:
        return _tolak(penangan, 409, str(galat))
    except jd.JadwalTidakSah as galat:
        return _tolak(penangan, 400, str(galat))
    except dsr.GalatJadwalPrivate:
        return _tolak(penangan, 503, "Coba lagi sebentar.")
    lembaga_http._alihkan(penangan, RUTE_KEMBALI)


def _batal(penangan, principal) -> None:
    data = _form(penangan)
    if data is None or set(data) != {"token"}:
        penangan._tolak_isian()
        return
    milik = [i for i in guru_izin.izin_guru(principal.id_akun, batas=50) if i.status == guru_izin.STATUS_MENUNGGU]
    cocok = [i for i in milik if _token_sah(principal, penangan, data["token"], "batal:%d" % i.id)]
    if len(cocok) != 1:
        penangan._tolak_isian(403)
        return
    try:
        guru_izin.putus(cocok[0].id, guru_izin.PUTUSAN_BATAL, oleh=principal.id_akun, kini=jadwal_http._kini(),
                        guru_pemilik=principal.id_akun)
    except jd.JadwalTidakDitemukan:
        return lembaga_http._tidak_ada(penangan)
    except jd.JadwalKonflik as galat:
        return _tolak(penangan, 409, str(galat))
    except dsr.GalatJadwalPrivate:
        return _tolak(penangan, 503, "Coba lagi sebentar.")
    lembaga_http._alihkan(penangan, RUTE_KEMBALI)


def tangani_post(penangan, jalur: str) -> bool:
    if jalur not in (halaman.RUTE_IZIN, halaman.RUTE_IZIN_BATAL):
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not guru_izin_aturan.aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        if galat.status == 429:
            _tolak(penangan, 429, "Coba lagi sebentar.")
        else:
            penangan._tolak_isian(galat.status)
        return True
    (_ajukan if jalur == halaman.RUTE_IZIN else _batal)(penangan, principal)
    return True

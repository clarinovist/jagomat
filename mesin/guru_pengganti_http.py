"""Rute POST guru untuk kelas pengganti (Fase 5): terima/tolak tawaran & catatan persiapan guru utama."""
from __future__ import annotations

import logging
import re
import sqlite3

import admin_store
import admin_store_core
import form_token
import guru_jadwal_baca as jb
import guru_jadwal_http as jadwal_http
import guru_pengganti_tawar as gpt
import jadwal_dasar as jd
import jadwal_store as js
import kontak_http
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju

_log = logging.getLogger(__name__)
RUTE_TERIMA = "/guru/pengganti/terima"
RUTE_TOLAK = "/guru/pengganti/tolak"
_POLA_PERSIAPAN = re.compile(r"/guru/pertemuan/([1-9][0-9]{0,17})/persiapan")
DOMAIN_TOKEN_TAWAR = b"guru-pengganti-v1:"
DOMAIN_TOKEN_PERSIAPAN = b"guru-persiapan-v1:"


def buat_token_tawar(principal, penangan, tawaran_id: int) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN_TAWAR,
                                 aksi="tawar:%d" % int(tawaran_id))


def buat_token_persiapan(principal, penangan, pertemuan_id: int) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN_PERSIAPAN,
                                 aksi="persiapan:%d" % int(pertemuan_id))


def _tangani_tawar(penangan, principal, terima: bool) -> None:
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        penangan._tolak_isian(galat.status)
        return
    data = kontak_http._baca_form(penangan)
    if data is None or set(data) != {"token", "tawaran_id"}:
        penangan._tolak_isian()
        return
    tid_str = data["tawaran_id"]
    if not re.fullmatch(r"[1-9][0-9]{0,17}", tid_str):
        lembaga_http._tidak_ada(penangan)
        return
    tawaran_id = int(tid_str)
    milik = next((t for t in gpt.tawaran_untuk_guru(principal.id_akun) if t["id"] == tawaran_id), None)
    if milik is None:
        lembaga_http._tidak_ada(penangan)
        return
    if not form_token.token_sah(principal, penangan._ambil_token(), data["token"],
                                domain=DOMAIN_TOKEN_TAWAR, aksi="tawar:%d" % tawaran_id):
        penangan._tolak_isian(403)
        return
    try:
        gpt.respons_guru(tawaran_id, principal.id_akun, terima, jadwal_http._kini())
    except jd.JadwalTidakDitemukan:
        lembaga_http._tidak_ada(penangan)
        return
    except jd.JadwalKonflik:
        penangan._tolak_isian(409)
        return
    lembaga_http._alihkan(penangan, "/guru")


def _tangani_persiapan(penangan, principal, pertemuan_id: int) -> None:
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        penangan._tolak_isian(galat.status)
        return
    data = kontak_http._baca_form(penangan)
    if data is None or set(data) != {"token", "catatan"}:
        penangan._tolak_isian()
        return
    kini = jadwal_http._kini()
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            milik = jb.pertemuan_milik(kon, principal.id_akun, pertemuan_id, kini)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError):
        milik = None
    if milik is None:
        lembaga_http._tidak_ada(penangan)
        return
    if not form_token.token_sah(principal, penangan._ambil_token(), data["token"],
                                domain=DOMAIN_TOKEN_PERSIAPAN, aksi="persiapan:%d" % pertemuan_id):
        penangan._tolak_isian(403)
        return
    try:
        gpt.simpan_persiapan(pertemuan_id, principal.id_akun, data["catatan"], kini)
    except jd.JadwalTidakSah:
        penangan._tolak_isian(400)
        return
    lembaga_http._alihkan(penangan, "/guru/jadwal-mengajar?sesi=%d" % pertemuan_id)


def tangani_post(penangan, jalur: str) -> bool:
    if jalur in (RUTE_TERIMA, RUTE_TOLAK):
        principal = jadwal_http._principal_guru(penangan)
        if principal is None or not gpt.aktif():
            lembaga_http._tidak_ada(penangan)
            return True
        _tangani_tawar(penangan, principal, jalur == RUTE_TERIMA)
        return True
    m = _POLA_PERSIAPAN.fullmatch(jalur)
    if m is not None:
        principal = jadwal_http._principal_guru(penangan)
        if principal is None or not gpt.aktif():
            lembaga_http._tidak_ada(penangan)
            return True
        _tangani_persiapan(penangan, principal, int(m.group(1)))
        return True
    return False

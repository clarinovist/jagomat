"""Fase 7-1: POST guru pasang/lepas kunci tingkat Latihan Harian untuk murid miliknya.

Urutan: laju -> baca form -> milik (404 identik) -> token -> kode tingkat -> tulis. Siswa_id selalu diambil
dari `murid_milik`, tidak pernah dari form. Satu aksi = satu baris log; tanpa kunci jawaban/malrule/diagnosis.
"""
from __future__ import annotations

import re

import admin_store
import form_token
import guru_jadwal_http as jadwal_http
import guru_murid_baca as baca
import harian_kunci_store
import harian_tingkat
import jadwal_store as js
import kontak_http
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju

RUTE = "/guru/murid/kunci-tingkat"
DOMAIN = b"guru-harian-kunci-v1:"
AKSI_PASANG = "pasang"
AKSI_LEPAS = "lepas"
_POLA_ORDER = re.compile(r"kor_[0-9a-f]{32}")


def buat_token(principal, penangan, order_id: str) -> str:
    sesi = penangan._ambil_token() if penangan is not None else None
    return form_token.buat_token(principal, sesi, domain=DOMAIN,
                                 aksi="kunci:%s" % order_id)


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None:
        lembaga_http._tidak_ada(penangan)
        return True
    import guru_panel_http
    if not guru_panel_http.aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        penangan._tolak_isian(galat.status)
        return True
    data = kontak_http._baca_form(penangan)
    if data is None or set(data) != {"token", "order", "tingkat", "aksi"}:
        penangan._tolak_isian()
        return True
    order_id, aksi = data["order"], data["aksi"]
    if not _POLA_ORDER.fullmatch(order_id) or aksi not in (AKSI_PASANG, AKSI_LEPAS):
        penangan._tolak_isian()
        return True
    kini = jadwal_http._kini()
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            murid = baca.murid_milik(kon, principal.id_akun, order_id, kini)
    except (ValueError, OSError):
        murid = None
    if murid is None:
        lembaga_http._tidak_ada(penangan)
        return True
    if not form_token.token_sah(principal, penangan._ambil_token(), data["token"],
                                domain=DOMAIN, aksi="kunci:%s" % order_id):
        penangan._tolak_isian(403)
        return True
    if aksi == AKSI_PASANG:
        kode = data["tingkat"]
        if kode not in harian_tingkat.KODE_SAH:
            penangan._tolak_isian()
            return True
        try:
            harian_kunci_store.pasang(int(murid["siswa_id"]), kode, principal.pengguna, kini)
        except harian_kunci_store.KunciTidakSah:
            penangan._tolak_isian()
            return True
    else:
        try:
            harian_kunci_store.lepas(int(murid["siswa_id"]), principal.pengguna, kini)
        except harian_kunci_store.KunciTidakSah:
            penangan._tolak_isian()
            return True
    lembaga_http._alihkan(penangan, "/guru/murid/%s?tab=ringkasan" % order_id)
    return True

"""Rute admin POST `/admin/guru/kontak`: sunting / hapus nomor WhatsApp guru (Fase 0b).

Non-admin = 404 identik rute tak dikenal. Memakai pola uang admin (`aksi.terima_form`: CSRF, tinjauan terikat aksi
dan sesi, sandi ulang). Target guru hanya dari tinjauan bertanda tangan (`target_id`), diverifikasi ada di daftar
guru (`admin_guru_akun.satu_guru`). Nomor divalidasi lewat `kontak_akun.normalisasi_wa` dan disimpan di `kontak_akun`.
Nomor tidak pernah masuk URL, log, pesan galat, atau jurnal audit.
"""
from __future__ import annotations

from datetime import datetime, timezone
import logging
import sqlite3
import time

import admin_guru_akun as G
import admin_guru_akun_pages as P
import admin_http as h
import admin_pesanan_aksi as aksi
import auth
import database
import guru_kontak_jurnal
import kontak_akun
import schema_contact

_log = logging.getLogger(__name__)

RUTE = "/admin/guru/kontak"
AKSI_KONTAK = "admin_guru_kontak"
FIELD_WA = "wa"
FORM_KUNCI = frozenset({FIELD_WA})
COPY_ISIAN = "Nomor WhatsApp tidak sah. Gunakan format 08…, +628…, atau 628… (atau kosongkan untuk menghapus)."
COPY_KONFLIK = "Data akun guru berubah di tab lain. Muat ulang halaman."
COPY_LAYANAN = "Nomor WhatsApp belum bisa disimpan. Coba lagi sebentar."


def _guru_terverifikasi(kon, id_akun, revisi) -> G.GuruRingkas:
    if not auth.id_akun_sah(id_akun) or type(revisi) is not int:
        raise LookupError("guru tidak ada")
    target = h._target_akun(id_akun)
    if target is None or target.get("peran") != "guru":
        raise LookupError("guru tidak ada")
    guru = G.satu_guru(kon, auth.muat_akun(), auth.muat_sandi(), id_akun)
    if guru is None:
        raise LookupError("guru tidak ada")
    if auth.revisi_auth(target) != revisi:
        raise aksi._KONFLIK[1]("akun berubah")
    return guru


def _catat_jurnal(principal, id_akun: str, aksi_kode: str) -> None:
    try:
        guru_kontak_jurnal.catat(aksi_kode, id_akun, principal.id_akun, int(time.time()))
    except (sqlite3.Error, OSError, ValueError, guru_kontak_jurnal.GalatJurnal) as galat:
        _log.error("Jurnal kontak guru gagal dicatat: %s", type(galat.__cause__ or galat).__name__)


def _simpan(penangan, principal) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, AKSI_KONTAK)
    aksi.wajib_field(data, FORM_KUNCI)
    meta = tinjauan["data"]
    if meta.get("target_peran") != "guru":
        raise LookupError("guru tidak ada")
    id_akun, revisi = meta.get("target_id"), meta.get("target_revisi")
    mentah = data[FIELD_WA].strip()
    if mentah == "":
        wa_baru = None
    else:
        wa_baru = kontak_akun.normalisasi_wa(mentah)
        if wa_baru is None:
            raise ValueError("nomor wa tidak sah")
    sekarang = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    with database.buka() as kon:
        guru = _guru_terverifikasi(kon, id_akun, revisi)
        kon.execute("BEGIN IMMEDIATE")
        kon.execute(schema_contact.SKEMA_KONTAK_AKUN)
        if wa_baru is None:
            berubah = kontak_akun.hapus(kon, guru.id_akun)
            aksi_jurnal = guru_kontak_jurnal.AKSI_HAPUS if berubah else None
        else:
            kontak_akun.simpan(kon, guru.id_akun, wa_baru, sekarang)
            aksi_jurnal = guru_kontak_jurnal.AKSI_UBAH
        kon.commit()
    if aksi_jurnal is not None:
        _catat_jurnal(principal, guru.id_akun, aksi_jurnal)
    h._redirect(penangan, P.alamat_guru(guru.id_akun) + "&pesan=kontak")


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(
        penangan,
        lambda: _simpan(penangan, principal),
        copy_konflik=COPY_KONFLIK,
        copy_isian=COPY_ISIAN,
        copy_layanan=COPY_LAYANAN,
    )
    return True

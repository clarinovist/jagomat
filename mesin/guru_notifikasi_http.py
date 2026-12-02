"""Rute POST guru untuk Notifikasi & Ringkasan Serah Terima (Fase 6)."""
from __future__ import annotations

import re

import form_token
import guru_jadwal_http as jadwal_http
import guru_notifikasi_dasar as nd
import jadwal_dasar as jd
import kontak_http
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju

RUTE_NOTIF_BACA = "/guru/notifikasi/baca"
RUTE_SERAH_BACA = "/guru/serah-terima/baca"
DOMAIN_NOTIF = b"guru-notif-v1:"
DOMAIN_SERAH = b"guru-serah-v1:"
KEMBALI_BERANDA = "beranda"


def buat_token_notif(principal, penangan) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_NOTIF, aksi="baca")


def buat_token_serah(principal, penangan, st_id: int) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_SERAH, aksi="serah:%d" % int(st_id))


def tangani_get(penangan, jalur: str) -> bool:
    """GET `/guru/notifikasi` (P8a): hanya guru, Panel Guru v2 dan notifikasi hidup; selain itu 404 identik."""
    import guru_notifikasi_pages as ui
    if jalur != ui.RUTE:
        return False
    import guru_panel_http as panel_http
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not panel_http.v2_aktif() or not nd.aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    import guru_notifikasi_baca as nb
    gerbang = panel_http._gerbang(principal)
    gerbang["lembaga"] = panel_http._pemilik_lembaga(principal)
    cat, periksa = panel_http._lencana(principal, gerbang)
    penangan._kirim_privat(ui.halaman(
        nb.daftar_notifikasi(principal.id_akun), buat_token_notif(principal, penangan),
        menu=panel_http.item_menu(gerbang, catatan=cat, periksa=periksa, v2=True),
        nama_guru=panel_http._nama_guru(principal), wa=panel_http._wa_guru(principal) or ""))
    return True


def _tujuan_setelah_baca() -> str:
    """v2 hidup: kembali ke layar Notifikasi (tempat tombolnya); selain itu beranda seperti semula."""
    import guru_panel_http as panel_http
    return "/guru/notifikasi" if panel_http.v2_aktif() else "/guru"


def tangani_post(penangan, jalur: str) -> bool:
    if jalur not in (RUTE_NOTIF_BACA, RUTE_SERAH_BACA):
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not nd.aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        penangan._tolak_isian(galat.status)
        return True

    data = kontak_http._baca_form(penangan)
    if jalur == RUTE_NOTIF_BACA:
        if data is None or set(data) != {"token", "kunci"}:
            penangan._tolak_isian()
            return True
        if not form_token.token_sah(principal, penangan._ambil_token(), data["token"],
                                    domain=DOMAIN_NOTIF, aksi="baca"):
            penangan._tolak_isian(403)
            return True
        try:
            nd.tandai_notifikasi_dibaca(principal.id_akun, data["kunci"], jadwal_http._kini())
        except jd.JadwalTidakSah:
            penangan._tolak_isian()
            return True
        lembaga_http._alihkan(penangan, _tujuan_setelah_baca())
        return True

    # RUTE_SERAH_BACA; `kembali` opsional hanya "beranda" (tombol Mengerti di beranda v2, P6f)
    if data is None or set(data) not in ({"token", "id"}, {"token", "id", "kembali"}) \
            or data.get("kembali", KEMBALI_BERANDA) != KEMBALI_BERANDA:
        penangan._tolak_isian()
        return True
    if not re.fullmatch(r"[1-9][0-9]{0,17}", data["id"]):
        lembaga_http._tidak_ada(penangan)
        return True
    st_id = int(data["id"])
    milik = next((s for s in nd.serah_terima_untuk_guru(principal.id_akun) if s["id"] == st_id), None)
    if milik is None:
        lembaga_http._tidak_ada(penangan)
        return True
    if not form_token.token_sah(principal, penangan._ambil_token(), data["token"],
                                domain=DOMAIN_SERAH, aksi="serah:%d" % st_id):
        penangan._tolak_isian(403)
        return True
    try:
        st = nd.tandai_serah_terima_dibaca(st_id, principal.id_akun, jadwal_http._kini())
    except jd.JadwalTidakDitemukan:
        lembaga_http._tidak_ada(penangan)
        return True
    lembaga_http._alihkan(penangan, "/guru" if "kembali" in data else "/guru/murid/%s" % st["order_id"])
    return True

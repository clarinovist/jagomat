"""Rute GET Panel Guru `/guru/honor` (Fase 5b)."""
from __future__ import annotations

import urllib.parse

import admin_store
import admin_store_core
import guru_honor_dasar as hd
import guru_honor_hitung as hitung
import guru_honor_pages as ui
import guru_jadwal_http as jadwal_http
import guru_panel_http as panel_http
import jadwal_store as js
import kelas_store as ks
import lembaga_http


def tangani_get(penangan, jalur: str) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not panel_http.v2_aktif() or not hd.aktif():
        lembaga_http._tidak_ada(penangan)
        return True

    params = urllib.parse.parse_qs(urllib.parse.urlparse(penangan.path).query)
    periode = (params.get("periode") or [hitung.periode_kini(panel_http._kini())])[0]
    if not hd.periode_sah(periode):
        lembaga_http._tidak_ada(penangan)
        return True

    try:
        with js.buka(admin_store.BAWAAN) as kon_j, ks.buka(admin_store.BAWAAN) as kon_k:
            data = hitung.hitung_guru(kon_j, kon_k, principal.id_akun, periode)
    except admin_store_core.StoreBelumSiap:
        data = {
            "guru_id": principal.id_akun, "periode": periode,
            "tanggal_bayar": hd.TANGGAL_BAYAR_BAWAAN, "jumlah_sesi": 0, "total_rupiah": 0,
            "status": "dihitung", "rekening_bank": None, "rekening_samar": None, "rincian": [],
        }
    ident = jadwal_http._ident(principal)
    riwayat = hd.riwayat_bayar_guru(principal.id_akun)
    if panel_http.v2_aktif():
        import guru_v2_pages
        gerbang = panel_http._gerbang(principal)
        gerbang["lembaga"] = panel_http._pemilik_lembaga(principal)
        cat, periksa = panel_http._lencana(principal, gerbang)
        penangan._kirim_privat(guru_v2_pages.honor(
            data, riwayat, menu=panel_http.item_menu(gerbang, catatan=cat, periksa=periksa, v2=True),
            nama_guru=panel_http._nama_guru(principal), wa=panel_http._wa_guru(principal) or ""))
        return True
    menu_html = panel_http.menu_halaman(ui.RUTE, principal)
    penangan._kirim_privat(ui.render_halaman(data, riwayat, menu_html, ident))
    return True

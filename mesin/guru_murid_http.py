"""Rute guru baca-saja `/guru/murid` (daftar), `/guru/murid/<order_id>` (profil murid, Fase 5 sisa mockup), dan
`/guru/murid/<order_id>/laporan` (laporan Peta terbit, sama dengan yang dilihat orang tua; Panel Guru 30 Nov).

Identitas HANYA dari sesi (principal peran guru). Bukan guru, sakelar mati, id cacat, order bukan murid guru ini
(termasuk guru pengganti karena izin), atau order tidak aktif = 404 byte-identik dengan rute tak dikenal
(`lembaga_http._tidak_ada`), tanpa membaca DB belajar. Tanpa tulis apa pun.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import urllib.parse
from contextlib import closing

import admin_store
import admin_store_core
import guru_jadwal_http as jadwal_http
import guru_murid_baca as baca
import guru_murid_pages as halaman
import guru_murid_tab as tab_v2
import jadwal_store as js
import lembaga_http

import peta_laporan_store
from peta_browser import SKRIP_CETAK

_log = logging.getLogger(__name__)
PREFIX = halaman.RUTE + "/"
_POLA_ID = re.compile(r"kor_[0-9a-f]{32}")
PROFIL_MURID_AKTIF = True
AKHIRAN_LAPORAN = "/laporan"  # /guru/murid/<order>/laporan: kepemilikan sama persis dengan profil (murid_milik)
_GALAT = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError, ValueError)


def aktif() -> bool:
    if PROFIL_MURID_AKTIF is not True:
        return False
    import pengaturan_les
    return pengaturan_les.nilai("profil_murid_guru_aktif") is True


def _panel_aktif() -> bool:
    import guru_panel_http
    return guru_panel_http.aktif()


def _menu(aktif_href: str, principal=None) -> str:
    import guru_panel_http
    return guru_panel_http.menu_halaman(aktif_href, principal)


def _halaman_laporan(ident, murid: dict) -> bytes:
    """Laporan Peta terbit terakhir murid ini, renderer yang sama dengan halaman orang tua (baca-saja)."""
    import peta_laporan_ortu_pages
    from orang_tua_style import GAYA_ORTU
    from peta_style_laporan_v3 import GAYA_PETA_V3
    from peta_style_laporan_v4 import GAYA_PETA_V4
    sid = int(murid["siswa_id"])
    with closing(baca._belajar_ro()) as kon:
        baris = kon.execute("SELECT nama FROM siswa WHERE id=?", (sid,)).fetchone()
        try:
            terbit = peta_laporan_store.terbit_terakhir(kon, sid)
        except (ValueError, sqlite3.Error) as galat:
            _log.warning("laporan Peta murid tidak terbaca: %s", type(galat).__name__)
            terbit = None
    nama = baris[0] if baris else "Anak"
    blok = peta_laporan_ortu_pages.blok_peta(terbit)
    return halaman.halaman_laporan(ident, nama, murid["order_id"], blok, GAYA_ORTU + GAYA_PETA_V3 + GAYA_PETA_V4,
                                   _menu("/guru/murid"))


def _tautan_orang_tua(principal, murid: dict) -> str:
    """URL tautan orang tua yang sama untuk dikirim ulang guru (tanpa putar); '' bila tidak berhak/galat."""
    import brand
    import tautan_ortu_guru
    import tautan_ortu_token
    try:
        token = tautan_ortu_guru.tautan_untuk_kirim_ulang(principal, int(murid["siswa_id"]))
    except _GALAT + (tautan_ortu_token.KunciTidakAda, KeyError):
        _log.warning("tautan orang tua untuk guru tidak terbaca")
        return ""
    return "" if token is None else "%s/ortu/%s" % (brand.URL_SITUS, token)


def _v2_aktif() -> bool:
    import guru_panel_http
    return guru_panel_http.v2_aktif()


def _query(penangan) -> dict:
    return urllib.parse.parse_qs(urllib.parse.urlparse(penangan.path).query)


def _int_aman(teks: str, bawaan: int) -> int:
    return int(teks) if re.fullmatch(r"[1-9][0-9]{0,5}", teks) else bawaan


def tangani_get(penangan, jalur: str) -> bool:
    if jalur != halaman.RUTE and not jalur.startswith(PREFIX):
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    kini = jadwal_http._kini()
    ident = jadwal_http._ident(principal)
    v2 = _v2_aktif()
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            if jalur == halaman.RUTE:
                if v2:
                    import guru_panel_http
                    import guru_v2_pages
                    q = _query(penangan)
                    daftar = baca.daftar_tabel_v2(kon, principal.id_akun, kini)
                    gerbang = guru_panel_http._gerbang()
                    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
                    cat, periksa = guru_panel_http._lencana(principal, gerbang)
                    isi = guru_v2_pages.murid_daftar({
                        "semua_murid": daftar,
                        "kelas_aktif": (q.get("kelas") or [""])[0],
                        "status_aktif": (q.get("status") or [""])[0],
                        "per": _int_aman((q.get("per") or ["10"])[0], 10),
                        "hal": _int_aman((q.get("hal") or ["1"])[0], 1),
                        "menu": guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa, v2=True),
                        "nama": guru_panel_http._nama_guru(principal),
                        "wa": guru_panel_http._wa_guru(principal),
                    }, ident)
                else:
                    murid = baca.murid_saya(kon, principal.id_akun, kini)
                    isi = halaman.halaman_daftar(ident, murid, baca.nama_dan_kode(m["siswa_id"] for m in murid),
                                                 _menu("/guru/murid", principal))
            else:
                sisa = jalur[len(PREFIX):]
                order_id, laporan = (sisa[:-len(AKHIRAN_LAPORAN)], True) if sisa.endswith(AKHIRAN_LAPORAN) else (sisa, False)
                murid = baca.murid_milik(kon, principal.id_akun, order_id, kini) if _POLA_ID.fullmatch(order_id) else None
                if murid is None or (laporan and not _panel_aktif()):
                    lembaga_http._tidak_ada(penangan)
                    return True
                if laporan:
                    isi = _halaman_laporan(ident, murid)
                    penangan._kirim_privat(isi, skrip_cetak=SKRIP_CETAK.encode() in isi)
                    return True
                if v2:
                    import guru_panel_http
                    import guru_v2_pages
                    q = _query(penangan)
                    tab = (q.get("tab") or ["ringkasan"])[0]
                    data_v2 = baca.data_tab_v2(kon, murid, principal.id_akun, kini)
                    tok_serah = ""
                    if data_v2.get("serah_terima") and not data_v2["serah_terima"].get("dibaca_pada"):
                        import guru_notifikasi_http as nh
                        tok_serah = nh.buat_token_serah(principal, penangan, int(data_v2["serah_terima"]["id"]))
                    gerbang = guru_panel_http._gerbang()
                    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
                    cat, periksa = guru_panel_http._lencana(principal, gerbang)
                    import guru_harian_kunci_http as hk
                    import harian_kunci_store
                    with closing(baca._belajar_ro()) as kon_b:
                        kunci_aktif = harian_kunci_store.kunci_untuk(kon_b, int(murid["siswa_id"]))
                    data_v2.update({
                        "menu": guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa, v2=True),
                        "nama_guru": guru_panel_http._nama_guru(principal),
                        "wa": guru_panel_http._wa_guru(principal),
                        "token_kunci": hk.buat_token(principal, penangan, murid["order_id"]),
                        "kunci_tingkat": kunci_aktif,
                    })
                    isi = guru_v2_pages.murid_profil(
                        data_v2, tab, ident, laporan_aktif=_panel_aktif(),
                        tautan_ortu=_tautan_orang_tua(principal, murid), token_serah=tok_serah,
                    )
                else:
                    isi = halaman.halaman_profil(ident, baca.profil(kon, murid, principal.id_akun, kini),
                                                 _menu("/guru/murid", principal), laporan_aktif=_panel_aktif(),
                                                 tautan_ortu=_tautan_orang_tua(principal, murid))
    except _GALAT as galat:
        _log.warning("profil murid guru tidak terbaca: %s", type(galat).__name__)
        lembaga_http._tidak_ada(penangan)
        return True
    penangan._kirim_privat(isi)
    return True

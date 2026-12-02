"""Cari murid milik guru untuk Panel Guru v2: `GET /guru/cari?q=...` (HTML atau `format=json`).

Kepemilikan HANYA dari sesi (`principal.id_akun` peran guru) lewat `guru_murid_baca.murid_saya` (Private + Mini;
guru pengganti karena izin tidak mendapat akses murid). Sakelar `panel_guru_v2_aktif` mati atau bukan guru = 404
byte-identik dengan rute tak dikenal (`lembaga_http._tidak_ada`). Jawaban kosong identik untuk "tidak ada" dan
"milik guru lain". Tanpa kontak, tanpa `siswa_id`.
"""
from __future__ import annotations

import html
import logging
import sqlite3
import urllib.parse
from typing import List

import admin_store
import admin_store_core
import guru_jadwal_http as jadwal_http
import guru_murid_baca as murid_baca
import guru_panel_http as panel_http
import guru_panel_pages as panel_pages
import jadwal_store as js
import lembaga_http
from teacher_shell import _halaman_stitch

_log = logging.getLogger(__name__)
RUTE = "/guru/cari"
MAKS_KUERI = 60
MAKS_HASIL = 30
_NAMA_PAKET = {"private": "Private", "mini": "Mini Class"}


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def cari_murid(kon_jadwal, guru_id: str, q: str, kini: str) -> List[dict]:
    """Cari murid milik `guru_id` berdasarkan nama atau kode `JM-...`. Kosong bila `q` kosong."""
    kunci = q.strip()[:MAKS_KUERI].casefold()
    if not kunci:
        return []
    murid = murid_baca.murid_saya(kon_jadwal, guru_id, kini)
    if not murid:
        return []
    identitas = murid_baca.nama_dan_kode(m["siswa_id"] for m in murid)
    hasil = []
    for m in murid:
        info = identitas.get(m["siswa_id"], {})
        nama = info.get("nama", "Anak")
        kode = info.get("kode") or ""
        if kunci in nama.casefold() or (kode and kunci in kode.casefold()):
            paket = _NAMA_PAKET.get(m["paket"], m["paket"])
            if m.get("nama_kelompok"):
                paket = "%s (%s)" % (paket, m["nama_kelompok"])
            hasil.append({
                "nama": nama,
                "kode": kode or "Belum ada kode",
                "paket": paket,
                "href": "/guru/murid/%s" % m["order_id"],
            })
    hasil.sort(key=lambda r: (r["nama"].casefold(), r["kode"]))
    return hasil[:MAKS_HASIL]


def _render_html(ident, q: str, hasil: List[dict], menu_html: str) -> bytes:
    kotak_cari = panel_pages.kotak_cari(q)
    if not q.strip():
        isi_daftar = '<p class="pg-meta">Ketik nama atau kode murid (mis. JM-…) untuk mencari.</p>'
    elif not hasil:
        isi_daftar = '<p class="pg-meta">Tidak ada murid yang cocok.</p>'
    else:
        baris = "".join(
            '<li><span class="pg-ik-ubin pg-ik-teal" aria-hidden="true">%s</span>'
            '<div><a class="pg-lnk" href="%s">%s</a>'
            '<span class="pg-meta">%s &middot; %s</span></div></li>'
            % (_e((r["nama"] or "?")[:1]), _e(r["href"]), _e(r["nama"]),
               _e(r["kode"]), _e(r["paket"]))
            for r in hasil
        )
        isi_daftar = '<ul class="pg-perlu">%s</ul>' % baris
    utama = (
        '<div class="pg-tata">%s<main class="pg-isi" aria-labelledby="judul-cari">'
        '<header><h1 id="judul-cari">Cari murid</h1></header>%s'
        '<section class="pg-bagian" aria-label="Hasil pencarian">%s</section></main></div>'
        % (menu_html, kotak_cari, isi_daftar)
    )
    return _halaman_stitch("Cari murid", panel_pages.GAYA + utama, ident=ident,
                           kelas_bungkus=panel_pages.KELAS_BUNGKUS, privat=True)


def tangani_get(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not panel_http.v2_aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    parsed = urllib.parse.urlparse(penangan.path)
    params = urllib.parse.parse_qs(parsed.query)
    q = (params.get("q") or [""])[0][:MAKS_KUERI]
    fmt = (params.get("format") or [""])[0]
    kini = jadwal_http._kini()
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            hasil = cari_murid(kon, principal.id_akun, q, kini)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError) as galat:
        _log.warning("cari murid gagal baca: %s", type(galat).__name__)
        hasil = []
    if fmt == "json":
        penangan._kirim_json({"hasil": hasil})
        return True
    menu_html = panel_http.menu_halaman("/guru/murid", principal)
    penangan._kirim_privat(_render_html(jadwal_http._ident(principal), q, hasil, menu_html))
    return True

"""Rute guru baca-saja `/guru/murid` (daftar), `/guru/murid/<order_id>` (profil murid, Fase 5 sisa mockup), dan
`/guru/murid/<order_id>/laporan` (laporan Peta terbit, sama dengan yang dilihat orang tua; Panel Guru 30 Nov).

`/guru/anak/<siswa_id>` (P3 3b, K2): profil anak untuk pemilik keluarga atau penugasan aktif (`guru_akses`);
sakelar v2 mati / bukan guru / id cacat / tidak berhak = 404 identik.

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
import guru_akses
import guru_anak_pages as anak_pages
import guru_diagnosis_baca as diag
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
PREFIX_ANAK = "/guru/anak/"
_POLA_SID = re.compile(r"[1-9][0-9]{0,9}")  # id anak kanonis: ASCII, tanpa nol di depan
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
    return guru_panel_http.aktif()


def _query(penangan) -> dict:
    return urllib.parse.parse_qs(urllib.parse.urlparse(penangan.path).query)


def _int_aman(teks: str, bawaan: int) -> int:
    return int(teks) if re.fullmatch(r"[1-9][0-9]{0,5}", teks) else bawaan


def _menu_v2(principal) -> list:
    import guru_panel_http
    gerbang = guru_panel_http._gerbang(principal)
    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
    cat, periksa = guru_panel_http._lencana(principal, gerbang)
    return guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa)


def _halaman_anak(principal, siswa_id: int, penangan, q: dict):
    """Profil anak untuk guru yang lolos `guru_akses` (pemilik atau penugasan aktif). None = 404 identik, tanpa efek."""
    import guru_panel_http
    with closing(baca._belajar_ro()) as kon_b:
        if not guru_akses.boleh_siswa(kon_b, principal, siswa_id):
            return None
        data = baca.anak_profil(kon_b, siswa_id)
        if data is None:
            return None
        perlu = diag.jumlah_perlu_tinjauan(kon_b, siswa_id)
        diagnosis = _data_diagnosis(penangan, principal, kon_b, data, "/guru/anak/%d" % siswa_id, q)
    return anak_pages.profil_anak(
        data, jadwal_http._ident(principal), menu=_menu_v2(principal),
        nama_guru=guru_panel_http._nama_guru(principal), wa=guru_panel_http._wa_guru(principal),
        diagnosis=diagnosis, perlu_tinjauan=perlu,
    )


def _data_diagnosis(penangan, principal, kon_b, identitas, kembali: str, q: dict) -> dict:
    """Data tab Latihan & Diagnosis dan token form; hanya dipanggil setelah guard anak lolos."""
    import guru_sesi_v2_http as sesi_http
    siswa_id = int(identitas["siswa_id"])
    data = diag.data_tab(kon_b, siswa_id, jadwal_http._kini())
    return dict(data, siswa_id=siswa_id, nama=identitas["nama"], kembali=kembali,
                token=sesi_http.buat_token(principal, penangan, siswa_id),
                pesan=q.get("pesan", ""), sorot=q.get("sorot", ""), buka_buat=q.get("buat") == "1")


def _query_teks(penangan) -> dict:
    return {kunci: nilai[0] for kunci, nilai in _query(penangan).items()}


def _pilih_baris(jenis: str, daftar: list, anak_lepas: list, anak_semua: list, perlu: set) -> list:
    """Baris tabel untuk satu chip. Semua = Private + Mini Class + anak di luar keduanya; Perlu ditinjau memakai filter
    yang juga menghitung chip."""
    if jenis in ("private", "mini"):
        return [m for m in daftar if m.get("paket") == jenis]
    if jenis == "anak":
        return anak_semua
    if jenis == "tinjau":
        return [m for m in daftar if int(m["siswa_id"]) in perlu] + [a for a in anak_lepas if int(a["siswa_id"]) in perlu]
    return daftar + anak_lepas


def _perlu_tinjau(principal, kini: str, daftar: list, anak: list) -> set:
    """Id anak milik guru ini yang perlu ditinjau (`guru_murid_saring`); tidak pernah memuat id di luar milik guru."""
    import guru_murid_saring as saring
    milik = {int(m["siswa_id"]) for m in daftar} | {int(a["siswa_id"]) for a in anak}
    order_ke_siswa = {m["order_id"]: int(m["siswa_id"]) for m in daftar}
    return saring.perlu_ditinjau(principal.id_akun, kini, milik, order_ke_siswa)


def _dengan_diagnosis(baris: list) -> list:
    """Tambahkan 'terakhir' dan 'perlu' per baris dari satu kueri agregat (hanya id baris yang tampil)."""
    ringkasan = baca.ringkasan_diagnosis(m["siswa_id"] for m in baris)
    return [{**m, "terakhir": ringkasan.get(int(m["siswa_id"]), {}).get("terakhir"),
             "perlu": ringkasan.get(int(m["siswa_id"]), {}).get("perlu", 0)} for m in baris]


def _catatan_anak(jenis: str, baris: list, total_anak: int) -> str:
    """'Menampilkan n dari m anak.' bila daftar anak dipotong (MAKS_ANAK_AKUN); chip lain tidak memakainya."""
    tampil = sum(1 for m in baris if m.get("order_id") is None)
    if jenis not in ("", "anak") or tampil >= total_anak:
        return ""
    return "Menampilkan %d dari %d anak." % (tampil, total_anak)


def _data_daftar(principal, kon, kini: str, q: dict) -> dict:
    """Data halaman Murid v2: baris tabel per chip, hitungan chip, dan saringan dari query (nilai asing = bawaan)."""
    import guru_murid_saring as saring
    jenis = saring.jenis_sah(q.get("jenis", ""))
    urut, arah = baca.urut_sah(q.get("urut", ""), q.get("arah", ""))
    daftar = baca.daftar_tabel_v2(kon, principal.id_akun, kini)
    anak_semua, total_semua = baca.anak_akun_v2(principal.pengguna, ())
    anak_lepas, total_lepas = baca.anak_akun_v2(principal.pengguna, [m["siswa_id"] for m in daftar])
    perlu = _perlu_tinjau(principal, kini, daftar, anak_semua)
    baris = _pilih_baris(jenis, daftar, anak_lepas, anak_semua, perlu)
    hitung = {"": len(daftar) + total_lepas, "private": sum(1 for m in daftar if m.get("paket") == "private"),
              "mini": sum(1 for m in daftar if m.get("paket") == "mini"), "anak": total_semua,
              "tinjau": len(_pilih_baris("tinjau", daftar, anak_lepas, anak_semua, perlu))}
    total_anak = total_semua if jenis == "anak" else total_lepas
    return {
        "semua_murid": baca.urutkan_baris(_dengan_diagnosis(baris), arah),
        "jenis_aktif": jenis,
        "hitung_jenis": hitung,
        "catatan_anak": _catatan_anak(jenis, baris, total_anak),
        "urut_aktif": urut,
        "arah": arah,
        "kelas_aktif": q.get("kelas", ""),
        "status_aktif": q.get("status", ""),
        "per": _int_aman(q.get("per", ""), 10),
        "hal": _int_aman(q.get("hal", ""), 1),
    }


def _halaman_daftar_v2(principal, kon, kini: str, q: dict, ident) -> bytes:
    import guru_panel_http
    import guru_v2_pages
    gerbang = guru_panel_http._gerbang(principal)
    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
    cat, periksa = guru_panel_http._lencana(principal, gerbang)
    data = {**_data_daftar(principal, kon, kini, q),
            "menu": guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
            "nama": guru_panel_http._nama_guru(principal),
            "wa": guru_panel_http._wa_guru(principal)}
    return guru_v2_pages.murid_daftar(data, ident)


def _tangani_anak(penangan, siswa_teks: str) -> bool:
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not aktif() or not _v2_aktif() or not _POLA_SID.fullmatch(siswa_teks):
        lembaga_http._tidak_ada(penangan)
        return True
    try:
        isi = _halaman_anak(principal, int(siswa_teks), penangan, _query_teks(penangan))
    except _GALAT as galat:
        _log.warning("profil anak guru tidak terbaca: %s", type(galat).__name__)
        isi = None
    if isi is None:
        lembaga_http._tidak_ada(penangan)
        return True
    penangan._kirim_privat(isi)
    return True


def tangani_get(penangan, jalur: str) -> bool:
    if jalur.startswith(PREFIX_ANAK):
        return _tangani_anak(penangan, jalur[len(PREFIX_ANAK):])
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
                    isi = _halaman_daftar_v2(principal, kon, kini, _query_teks(penangan), ident)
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
                    gerbang = guru_panel_http._gerbang(principal)
                    gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
                    cat, periksa = guru_panel_http._lencana(principal, gerbang)
                    import guru_harian_kunci_http as hk
                    import harian_kunci_store
                    tab_diagnosis = tab == anak_pages.TAB_DIAGNOSIS
                    with closing(baca._belajar_ro()) as kon_b:
                        kunci_aktif = harian_kunci_store.kunci_untuk(kon_b, int(murid["siswa_id"]))
                        perlu = diag.jumlah_perlu_tinjauan(kon_b, int(murid["siswa_id"]))
                        diagnosis = _data_diagnosis(
                            penangan, principal, kon_b, data_v2, "/guru/murid/%s" % murid["order_id"],
                            _query_teks(penangan),
                        ) if tab_diagnosis else {}
                    data_v2.update({
                        "menu": guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
                        "nama_guru": guru_panel_http._nama_guru(principal),
                        "wa": guru_panel_http._wa_guru(principal),
                        "token_kunci": hk.buat_token(principal, penangan, murid["order_id"]),
                        "kunci_tingkat": kunci_aktif,
                        "perlu_tinjauan": perlu,
                        "diagnosis": diagnosis,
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

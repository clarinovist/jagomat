"""Rute admin Video cara mengerjakan Lomba (Tahap 2): `/admin/lomba/video-soal` dan `/admin/lomba/video-soal/<template_id>`.

Segmen berhubung (`video-soal`) sengaja tidak lolos `admin_lomba_store.POLA_ID`, jadi tidak pernah bentrok dengan id event;
modul ini didaftarkan SEBELUM rute contoh dan event di `admin_http`. Alat kerja admin: tetap terbuka walau Latihan Lomba
anak dimatikan. Tidak ada modul store baru: tabel `lomba_video` dikelola `lomba_video` (tulis tambah-saja).

Urutan POST; tiap langkah yang gagal berhenti tanpa tulis:
1 pengelola, jalur, dan jenis soal dikenal (selain itu 404 identik, tanpa membaca body); 2 sesi berkuki (Basic = 403);
3 body form terbaca, asal sama, bentuk sah (400); 4 aksi dikenal (400); 5 token terikat aksi dan jenis soal (403);
6 simpan/coba: link sah (400, form dikirim ulang dengan isian utuh) dan pilihan "Pakai di" hanya dari jenis serumpun (400);
7 simpan/hapus dalam satu transaksi (galat DB 503); 8 PRG 303 ke daftar bank dengan kode hasil. "Coba putar dulu" tidak menulis.
"""
from __future__ import annotations

import logging
import sqlite3
import time
from typing import List, Mapping, Optional, Tuple

import admin_http as h
import admin_lomba_pages as halaman
import admin_lomba_video_cari as video_cari
import admin_lomba_video_pages as pages
import admin_security
import contest_bank as BANK
import database
import form_token
import lomba_video
import lomba_video_pemutar as LVP

_log = logging.getLogger(__name__)

SEKSI = "lomba"
DOMAIN_TOKEN = b"admin-lomba-video-v1:"
MAKS_FIELD = 40
AKSI_SAH = frozenset({pages.AKSI_SIMPAN, pages.AKSI_COBA, pages.AKSI_HAPUS})
COPY_TOKEN = "Form kedaluwarsa atau tidak sah. Muat ulang halaman, lalu coba lagi."
COPY_ISIAN = "Isian tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang diubah."
COPY_PAKAI_ASING = "Pilihan Pakai di tidak sah. Muat ulang halaman, lalu coba lagi."
SKRIP_PEMUTAR = ";" + LVP.ISI_SKRIP_VIDEO   # digabung ke skrip admin berhash (satu blok, lihat admin_pages)
_GALAT_TULIS = (sqlite3.Error, OSError)


class _TidakAda(Exception):
    """Jalur, jenis soal, atau kueri tidak dikenal: 404 identik dengan rute tak dikenal."""


class _IsianTolak(Exception):
    """Isian form salah; form dikirim ulang (400) dengan pesan ini dan isian utuh."""

    def __init__(self, pesan: str):
        super().__init__(pesan)
        self.pesan = pesan


def _kini() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


def _pecah(jalur: str) -> Optional[Tuple[Optional[str]]]:
    """(template_id atau None untuk daftar,) untuk jalur milik modul ini; None bila bukan milik modul ini."""
    if jalur == pages.RUTE:
        return (None,)
    if not jalur.startswith(pages.RUTE + "/"):
        return None
    sisa = jalur[len(pages.RUTE) + 1:]
    return (sisa,)


def _aksi_token(aksi: str, template_id: str) -> str:
    return "%s:%s" % (aksi, template_id)


def _token(principal, sesi: str, aksi: str, template_id: str) -> str:
    return form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=_aksi_token(aksi, template_id))


def _sesi_cookie(penangan, principal) -> Optional[str]:
    """Sesi berkuki untuk membuat token; None untuk Basic (tampilan baca-saja)."""
    if principal.metode != "cookie":
        return None
    return h._wajib_cookie(penangan, principal)


def _tokens(penangan, principal, template_id: str) -> Optional[Mapping[str, str]]:
    sesi = _sesi_cookie(penangan, principal)
    if sesi is None:
        return None
    return {aksi: _token(principal, sesi, aksi, template_id) for aksi in (pages.AKSI_SIMPAN, pages.AKSI_HAPUS)}


def _peta() -> Mapping[str, str]:
    with database.buka() as kon:
        return lomba_video.baca(kon)


def _jenis_dari(semua, template_id: str) -> pages.Jenis:
    for jenis in semua:
        if jenis.template_id == template_id:
            return jenis
    raise _TidakAda()


def _kirim(penangan, principal, isi: str, kode: int = 200, *, pemutar: bool = False) -> None:
    tambahan = SKRIP_PEMUTAR if pemutar else ""
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SEKSI, isi, penangan=penangan, skrip=True, judul=halaman.JUDUL, subjudul=halaman.SUBJUDUL,
        skrip_tambahan=tambahan), kode, skrip=True, skrip_tambahan=tambahan)


# --- GET ---------------------------------------------------------------------------------------

def _query(penangan, diizinkan) -> Mapping[str, str]:
    try:
        return h._query(penangan, diizinkan=frozenset(diizinkan))
    except ValueError:
        raise _TidakAda() from None


def _get_daftar(penangan, principal) -> None:
    kueri = _query(penangan, {pages.KUNCI_BANK, pages.KUNCI_HASIL, pages.KUNCI_CARI})
    banks = list(BANK.daftar_bank())
    bank_id = kueri.get(pages.KUNCI_BANK, banks[0])
    hasil = kueri.get(pages.KUNCI_HASIL)
    if bank_id not in banks or (hasil is not None and hasil not in pages.KODE_HASIL):
        raise _TidakAda()
    teks = video_cari.rapikan(kueri.get(pages.KUNCI_CARI, ""))
    semua = pages.semua_jenis()
    isi = pages.halaman_daftar(bank_id, semua, _peta(), hasil, kueri=teks, temuan=video_cari.cari(teks, semua))
    _kirim(penangan, principal, isi)


def _get_form(penangan, principal, template_id: str) -> None:
    _query(penangan, ())
    semua = pages.semua_jenis()
    jenis = _jenis_dari(semua, template_id)
    isi = pages.halaman_form(jenis, semua, _peta(), _tokens(penangan, principal, template_id))
    _kirim(penangan, principal, isi, pemutar=True)


def tangani_get(penangan, jalur) -> bool:
    """GET daftar dan form. False untuk jalur di luar rute ini; selain pengelola = 404 identik."""
    pecah = _pecah(jalur)
    if pecah is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        if pecah[0] is None:
            _get_daftar(penangan, principal)
        else:
            _get_form(penangan, principal, pecah[0])
    except _TidakAda:
        h._tidak_ada(penangan)
    except _GALAT_TULIS as galat:
        _log.warning("video cara mengerjakan tidak terbaca di admin: %s", type(galat).__name__)
        _kirim(penangan, principal, halaman.galat_layanan(), 503)
    return True


# --- POST --------------------------------------------------------------------------------------

def _pilihan_pakai(data: Mapping, jenis: pages.Jenis, semua) -> frozenset:
    """Id kerabat yang dicentang; yang bukan kerabat jenis ini (bank lain, serumpun) = isian tidak sah."""
    dipilih = frozenset(data.get(pages.KUNCI_PAKAI, ()))
    if not dipilih <= pages.kandidat_pakai(jenis, semua):
        raise _IsianTolak(COPY_PAKAI_ASING)
    return dipilih


def _id_dari_link(data: Mapping) -> str:
    try:
        return lomba_video.urai_id(data.get(pages.KUNCI_LINK, ""))
    except lomba_video.LinkTidakSah as galat:
        raise _IsianTolak(str(galat)) from None


def _tulis(isian: Mapping[str, str], oleh: str) -> None:
    with database.buka() as kon:
        lomba_video.simpan(kon, isian, oleh, _kini())


def _kirim_ulang(penangan, principal, jenis, semua, data: Mapping, *, kode: int, pesan: str = "",
                 contoh_id: str = "") -> None:
    """Form dikirim ulang dengan isian utuh (link dan centang tetap), token baru."""
    sesi = h._wajib_cookie(penangan, principal)
    tokens = {aksi: _token(principal, sesi, aksi, jenis.template_id) for aksi in (pages.AKSI_SIMPAN, pages.AKSI_HAPUS)}
    terpilih = frozenset(data.get(pages.KUNCI_PAKAI, ())) & pages.kandidat_pakai(jenis, semua)
    isi = pages.halaman_form(jenis, semua, _peta(), tokens, link=data.get(pages.KUNCI_LINK, ""), terpilih=terpilih,
                             pesan=pesan, contoh_id=contoh_id)
    _kirim(penangan, principal, isi, kode, pemutar=True)


def _post_simpan_atau_coba(penangan, principal, jenis, semua, data: Mapping, aksi: str) -> None:
    try:
        video_id = _id_dari_link(data)
        pilihan = _pilihan_pakai(data, jenis, semua)
    except _IsianTolak as galat:
        _kirim_ulang(penangan, principal, jenis, semua, data, kode=400, pesan=galat.pesan)
        return
    if aksi == pages.AKSI_COBA:
        _kirim_ulang(penangan, principal, jenis, semua, data, kode=200, contoh_id=video_id)
        return
    _tulis({template: video_id for template in (jenis.template_id, *sorted(pilihan))}, principal.pengguna)
    h._redirect(penangan, "%s?%s=%s&%s=%s" % (pages.RUTE, pages.KUNCI_BANK, jenis.bank_id, pages.KUNCI_HASIL,
                                              pages.HASIL_TERSIMPAN))


def _post_hapus(penangan, principal, jenis, semua) -> None:
    pemakai = pages.pemakai_sama(jenis, semua, _peta())
    _tulis({template: "" for template in (jenis.template_id, *(j.template_id for j in pemakai))}, principal.pengguna)
    h._redirect(penangan, "%s?%s=%s&%s=%s" % (pages.RUTE, pages.KUNCI_BANK, jenis.bank_id, pages.KUNCI_HASIL,
                                              pages.HASIL_DIHAPUS))


def _post(penangan, principal, template_id: Optional[str]) -> None:
    if template_id is None:
        raise _TidakAda()
    semua = pages.semua_jenis()
    jenis = _jenis_dari(semua, template_id)
    sesi = h._wajib_cookie(penangan, principal)
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD, berulang=(pages.KUNCI_PAKAI,))
    aksi = data.get(pages.KUNCI_AKSI)
    if aksi not in AKSI_SAH:
        raise ValueError("aksi tidak dikenal")
    aksi_token = pages.AKSI_HAPUS if aksi == pages.AKSI_HAPUS else pages.AKSI_SIMPAN
    if not form_token.token_sah(principal, sesi, data.get(pages.KUNCI_TOKEN), domain=DOMAIN_TOKEN,
                                aksi=_aksi_token(aksi_token, template_id)):
        raise PermissionError("token video lomba tidak sah")
    if aksi == pages.AKSI_HAPUS:
        _post_hapus(penangan, principal, jenis, semua)
    else:
        _post_simpan_atau_coba(penangan, principal, jenis, semua, data, aksi)


def tangani_post(penangan, jalur) -> bool:
    """POST simpan, coba, dan hapus per jenis soal. False untuk jalur di luar rute ini."""
    pecah = _pecah(jalur)
    if pecah is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        _post(penangan, principal, pecah[0])
    except _TidakAda:
        h._tidak_ada(penangan)
    except PermissionError:
        h._galat(penangan, 403, COPY_TOKEN)
    except ValueError:
        h._galat(penangan, 400, COPY_ISIAN)
    except _GALAT_TULIS as galat:
        _log.warning("video cara mengerjakan gagal ditulis: %s", type(galat).__name__)
        h._galat(penangan, 503, halaman.COPY_LAYANAN)
    return True

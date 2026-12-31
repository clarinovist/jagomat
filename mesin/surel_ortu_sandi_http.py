"""Rute lupa sandi akun orang tua: `POST /surel/lupa-sandi` dan `/surel/sandi/<token>`.

Publik tanpa login, dipanggil `surel_ortu_http` (POST tanpa cek asal, seperti tautan email lain).

- Permintaan dijawab sama untuk nomor dikenal, tidak dikenal, tanpa email, atau kena batas per akun.
- GET tidak mengubah apa pun. Token salah, kedaluwarsa, dan bekas dijawab sama; tebakan dibatasi per IP.
- Sukses tidak memasukkan pengguna. Token, nomor, dan sandi tidak pernah dicatat atau dipantulkan.
"""
from __future__ import annotations

import logging
import re
import sqlite3
import time

import akun_ortu_http as akun
import kontak_akun
import laju_masuk
import surel_ortu_kirim as kirim
import surel_ortu_pages as halaman
import surel_ortu_sandi as sandi
from ip_klien import ip_klien
from surel_ortu_dasar import GalatSurelOrtu

_log = logging.getLogger(__name__)

RUTE_MINTA = "/surel/lupa-sandi"
RUANG_LAJU_MINTA = "sandi:minta"  # setiap permintaan dihitung
RUANG_LAJU_TAUTAN = "sandi:tautan"  # hanya tautan yang tidak berlaku
BATAS_TUBUH_SANDI = 32768  # dua sandi 4096 karakter yang di-percent-encode
_KOLOM_SANDI = frozenset({"sandi_baru", "sandi_ulang"})
_POLA_SANDI = re.compile(r"/surel/sandi/([^/]*)")
_GALAT_LAYANAN = (GalatSurelOrtu, sqlite3.Error, OSError, ValueError)


def _kini() -> float:
    return time.time()


def _ip(penangan) -> str:
    return ip_klien(penangan.headers, penangan.client_address)


def _coba_lagi(penangan, galat: Exception) -> None:
    _log.warning("lupa sandi tidak bisa diproses: %s", type(galat).__name__)
    penangan._kirim_tautan(halaman.halaman_coba_lagi(), 503)


def _tidak_berlaku(penangan) -> None:
    laju_masuk.catat_gagal(RUANG_LAJU_TAUTAN, _ip(penangan))
    penangan._kirim_tautan(halaman.halaman_sandi_tidak_berlaku(), 404)


def _post_minta(penangan) -> None:
    data = akun._baca_form(penangan)
    if data is None or set(data) != {"wa"}:
        return penangan._kirim_tautan(halaman.halaman_coba_lagi(), 400)
    ip = _ip(penangan)
    if laju_masuk.sedang_diblokir(RUANG_LAJU_MINTA, ip):
        return penangan._kirim_tautan(halaman.halaman_terlalu_sering(), 429)
    laju_masuk.catat_gagal(RUANG_LAJU_MINTA, ip)
    if not kirim.kunci_terpasang():
        return penangan._kirim_tautan(halaman.halaman_sandi_mati(), 503)
    if kontak_akun.normalisasi_wa(data["wa"]) is None:
        return penangan._kirim_tautan(halaman.halaman_nomor_tidak_sah(), 400)
    try:
        sandi.minta(data["wa"], _kini())
    except _GALAT_LAYANAN as galat:
        return _coba_lagi(penangan, galat)
    kirim.jalankan_latar()  # dipanggil juga saat tidak ada yang antre, supaya perilakunya tidak membedakan
    penangan._kirim_tautan(halaman.halaman_minta_terkirim())


def _boleh_dipakai(penangan, token: str) -> bool:
    """False bila respons galat sudah dikirim: kena batas, DB galat, atau tautan tidak berlaku."""
    if laju_masuk.sedang_diblokir(RUANG_LAJU_TAUTAN, _ip(penangan)):
        penangan._kirim_tautan(halaman.halaman_terlalu_sering(), 429)
        return False
    try:
        berlaku = sandi.periksa(token, _kini())
    except _GALAT_LAYANAN as galat:
        _coba_lagi(penangan, galat)
        return False
    if not berlaku:
        _tidak_berlaku(penangan)
    return berlaku


def _simpan(penangan, token: str, sandi_baru: str) -> None:
    try:
        berhasil = sandi.ganti(token, sandi_baru, _kini())
    except _GALAT_LAYANAN as galat:
        return _coba_lagi(penangan, galat)
    if not berhasil:
        return _tidak_berlaku(penangan)
    penangan._kirim_tautan(halaman.halaman_sandi_selesai())


def _post_sandi(penangan, token: str, jalur: str) -> None:
    import akun_ortu_kelola_http as kelola  # modul akun orang tua; impor di sini menghindari lingkaran

    data = akun._baca_form(penangan, BATAS_TUBUH_SANDI)
    if data is None or set(data) != _KOLOM_SANDI:
        return penangan._kirim_tautan(halaman.halaman_coba_lagi(), 400)
    if not _boleh_dipakai(penangan, token):
        return
    galat = kelola.galat_sandi_baru(data["sandi_baru"], data["sandi_ulang"])
    if galat:
        return penangan._kirim_tautan(halaman.halaman_sandi_baru(jalur, galat), 400)
    _simpan(penangan, token, data["sandi_baru"])


def tangani_get(penangan, jalur: str) -> bool:
    cocok = _POLA_SANDI.fullmatch(jalur)
    if cocok is None:
        return False
    if _boleh_dipakai(penangan, cocok.group(1)):
        penangan._kirim_tautan(halaman.halaman_sandi_baru(jalur))
    return True


def tangani_post(penangan, jalur: str) -> bool:
    if jalur == RUTE_MINTA:
        _post_minta(penangan)
        return True
    cocok = _POLA_SANDI.fullmatch(jalur)
    if cocok is None:
        return False
    _post_sandi(penangan, cocok.group(1), jalur)
    return True

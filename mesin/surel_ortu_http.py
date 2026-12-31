"""Rute email orang tua: `/orang-tua/email` dan tautan publik `/surel/{konfirmasi,berhenti}/<token>`.

Lupa sandi (`/surel/lupa-sandi`, `/surel/sandi/<token>`) ada di `surel_ortu_sandi_http`; dispatcher di sini
memanggilnya.

- `/orang-tua/email` mengikuti aturan rute akun orang tua (`akun_ortu_http`): peran `orang_tua` lewat kuki, akun dari
  sesi (tidak pernah dari isian).
- Mengisi atau mengganti alamat wajib sandi akun, sekeranjang tebakan dengan ganti PIN: sejak sandi bisa diganti
  lewat email, sesi yang tertinggal terbuka tidak boleh bisa dinaikkan jadi penguasaan akun.
- Tautan publik selalu dilayani tanpa login. GET tidak membuka DB dan tidak mengubah apa pun; POST yang menjalankan.
  Token salah, kedaluwarsa, dan bekas dijawab sama; tebakan dibatasi per IP.
- Alamat dan token tidak pernah dipantulkan atau dicatat.

Dispatcher memanggil kedua fungsi sebelum palang login. POST `/orang-tua/email` wajib sesudah cek asal-sama; POST
`/surel/...` publik tanpa cek asal (seperti `/mulai/`): token 256-bit di path adalah wewenangnya, dan peramban lama
mengirim `Origin: null` tanpa Fetch Metadata.
"""
from __future__ import annotations

import logging
import re
import time

import akun_ortu_http as akun
import laju_masuk
import surel_ortu_alamat as alamat
import surel_ortu_pages as halaman
import surel_ortu_sandi_http as sandi_http
from ip_klien import ip_klien
from surel_ortu_dasar import STATUS_MENUNGGU, GalatSurelOrtu

_log = logging.getLogger(__name__)

RUANG_LAJU = "surel:tautan"
_POLA_TAUTAN = re.compile(r"/surel/(konfirmasi|berhenti)/([^/]*)")
PESAN_SANDI_SALAH = "Sandi akun belum cocok. Email belum diubah."
BATAS_TUBUH_EMAIL = 16384  # sandi boleh sampai 4096 karakter


def _kini() -> float:
    return time.time()


def _catat_galat(galat: Exception) -> None:
    _log.warning("email orang tua tidak tersimpan atau terbaca: %s", type(galat).__name__)


# ── /orang-tua/email ────────────────────────────────────────────────────


def _halaman_akun(id_akun: str, **opsi) -> bytes:
    baris = alamat.ambil(id_akun)
    if baris is None:
        return halaman.halaman_email(None, **opsi)
    konfirmasi = baris.status != STATUS_MENUNGGU or alamat.ada_konfirmasi(id_akun, _kini())
    return halaman.halaman_email(baris.status, alamat.samar(baris.alamat), ada_konfirmasi=konfirmasi, **opsi)


def _kirim_akun(penangan, id_akun: str, kode: int = 200, **opsi) -> None:
    try:
        isi = _halaman_akun(id_akun, **opsi)
    except GalatSurelOrtu as galat:
        _catat_galat(galat)
        return akun._kirim(penangan, halaman.halaman_gagal_simpan(), 503)
    akun._kirim(penangan, isi, kode)


def _get_email(penangan, principal) -> None:
    if not akun._ortu(principal):
        return akun._bukan_ortu_get(penangan, principal)
    _kirim_akun(penangan, principal.id_akun)


def _isian_sah(data) -> bool:
    """Persis `email` + `sandi`, atau `aksi` = ulang/berhenti."""
    if data is None:
        return False
    if set(data) == {"email", "sandi"}:
        return True
    return set(data) == {"aksi"} and data["aksi"] in (halaman.AKSI_ULANG, halaman.AKSI_BERHENTI)


def _tolak_sandi(penangan, principal, sandi: str):
    """(pesan, status) bila sandi akun ditolak; pemeriksaan dan keranjang laju milik kelola akun."""
    import akun_ortu_kelola_http as kelola  # impor di sini menghindari lingkaran

    if not sandi:
        return kelola.PESAN_PERLU_SANDI, 200
    return kelola._tolak_sandi(penangan, principal, sandi, PESAN_SANDI_SALAH)


def _ubah(principal, data: dict):
    """`HasilSimpan` bila ada yang disimpan, None untuk berhenti atau kirim ulang tanpa alamat."""
    id_akun = principal.id_akun
    if "email" in data:
        return alamat.simpan(id_akun, data["email"], _kini(), revisi=principal.revisi_auth)
    if data["aksi"] == halaman.AKSI_ULANG:
        return alamat.ulang(id_akun, _kini())
    alamat.berhenti_akun(id_akun, _kini())
    return None


def _post_email(penangan, principal) -> None:
    if not akun._ortu(principal):
        return akun.tidak_ada_post(penangan)
    data = akun._baca_form(penangan, BATAS_TUBUH_EMAIL)
    if not _isian_sah(data):
        return akun._tolak_isian(penangan)
    try:
        ditolak = _tolak_sandi(penangan, principal, data["sandi"]) if "email" in data else None
        if ditolak:
            pesan, kode = ditolak
            return _kirim_akun(penangan, principal.id_akun, kode, galat=pesan)
        hasil = _ubah(principal, data)
    except alamat.AlamatTidakSah:
        return _kirim_akun(penangan, principal.id_akun, 400, galat=halaman.PESAN_TIDAK_SAH)
    except alamat.SandiBerganti:  # sesinya sudah mati bersama sandi lama
        return akun._alihkan(penangan, "/masuk")
    except GalatSurelOrtu as galat:
        _catat_galat(galat)
        return akun._kirim(penangan, halaman.halaman_gagal_simpan(), 503)
    if hasil is not None and hasil.dibatasi:
        return _kirim_akun(penangan, principal.id_akun, 429, dibatasi=True)
    akun._alihkan(penangan, halaman.RUTE_EMAIL)


# ── Tautan publik ───────────────────────────────────────────────────────


def _get_tautan(penangan, aksi: str, token: str, jalur: str) -> None:
    if not alamat.token_sah(token):
        return penangan._kirim_tautan(halaman.halaman_tidak_berlaku(), 404)
    penangan._kirim_tautan(halaman.halaman_tautan(aksi, jalur))


def _jalankan_tautan(aksi: str, token: str) -> bool:
    if aksi == halaman.TAUTAN_KONFIRMASI:
        return alamat.konfirmasi(token, _kini())
    return alamat.berhenti(token, _kini())


def _post_tautan(penangan, aksi: str, token: str) -> None:
    if penangan._baca_tubuh(akun.BATAS_TUBUH) is None:  # tubuh tidak dipakai, tetapi batasnya tetap ditegakkan
        return penangan._kirim_tautan(halaman.halaman_coba_lagi(), 400)
    ip = ip_klien(penangan.headers, penangan.client_address)
    if laju_masuk.sedang_diblokir(RUANG_LAJU, ip):
        return penangan._kirim_tautan(halaman.halaman_terlalu_sering(), 429)
    try:
        berhasil = _jalankan_tautan(aksi, token)
    except GalatSurelOrtu as galat:
        _catat_galat(galat)
        return penangan._kirim_tautan(halaman.halaman_coba_lagi(), 503)
    if not berhasil:
        laju_masuk.catat_gagal(RUANG_LAJU, ip)
        return penangan._kirim_tautan(halaman.halaman_tidak_berlaku(), 404)
    penangan._kirim_tautan(halaman.halaman_selesai(aksi))


# ── Dispatcher ──────────────────────────────────────────────────────────


def tangani_get(penangan, jalur: str) -> bool:
    """False hanya untuk jalur yang bukan milik modul ini."""
    if jalur == halaman.RUTE_EMAIL:
        return akun._jalankan(penangan, _get_email)
    cocok = _POLA_TAUTAN.fullmatch(jalur)
    if cocok is None:
        return sandi_http.tangani_get(penangan, jalur)
    _get_tautan(penangan, cocok.group(1), cocok.group(2), jalur)
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """Untuk `/orang-tua/email` dipanggil sesudah cek asal-sama dispatcher; `/surel/...` tidak memakainya."""
    if jalur == halaman.RUTE_EMAIL:
        return akun._jalankan(penangan, _post_email)
    cocok = _POLA_TAUTAN.fullmatch(jalur)
    if cocok is None:
        return sandi_http.tangani_post(penangan, jalur)
    _post_tautan(penangan, cocok.group(1), cocok.group(2))
    return True

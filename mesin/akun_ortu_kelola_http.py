"""Rute kelola akun orang tua: tambah anak, login anak sendiri, dan ganti sandi akun.

Dipanggil dispatcher `akun_ortu_http`; peran, pengalihan, pembacaan form, dan keranjang laju memakai pembantu modul itu.
Aturan datanya milik `akun_ortu_layanan`. Yang ditegakkan di lapisan rute:

- Validasi bentuk sebelum menulis apa pun; field asing 400.
- Anak yang bukan milik akun dijawab 404 yang sama dengan rute tak dikenal, sebelum sandi diperiksa.
- Login anak dan ganti sandi wajib sandi akun; tebakan salahnya sekeranjang dengan ganti PIN.
- Sandi tidak pernah dipantulkan atau dicatat; isian berbentuk nomor HP juga tidak dipantulkan.
"""
from __future__ import annotations

import functools
import logging
import re
import sqlite3
from dataclasses import dataclass, field
from typing import Callable, Optional

import admin_accounts
import admin_http
import admin_registration
import admin_store
import akun_ortu_http as dasar
import akun_ortu_kelola_pages as halaman
import akun_ortu_layanan as layanan
import akun_ortu_pages as beranda
import auth
import daftar_anak_gate
import database
import kontak_akun
import laju_masuk
import learning_profile_ui
import lembaga_store
import nama_akun
import registration_anak_http as daftar_anak
import registration_ortu_http as daftar_ortu
import sessions
from admin_contracts import KontrakTidakSah

_log = logging.getLogger(__name__)

BATAS_TUBUH = 16384  # sandi boleh sampai 4096 karakter; tambah anak membawa token form
KOLOM_TAMBAH = frozenset({"nama_lengkap", "kelas_sekolah", "setuju", "token_form"})
KOLOM_LOGIN = frozenset({"nama_login", "sandi_anak", "sandi"})
KOLOM_SANDI = frozenset({"sandi_lama", "sandi_baru", "sandi_ulang"})

PESAN_TUTUP = "Menambah anak belum dibuka saat ini. Hubungi tim Jagomat."
PESAN_PENUH = "Akun ini sudah memuat %d anak. Hubungi tim Jagomat untuk menambah lagi." % layanan.BATAS_ANAK
PESAN_TIM = "Ini belum bisa diatur dari sini. Hubungi tim Jagomat."
PESAN_BELUM_TERSIMPAN = "Belum tersimpan. Coba kirim lagi."
PESAN_ANAK_TERTUNDA = "Anak belum tersimpan. Coba kirim lagi dengan isian yang sama."
PESAN_FORM_LAIN = "Formulir ini belum bisa dipakai. Cek beranda dulu, lalu kirim lagi bila anaknya belum ada."
PESAN_NOMOR = "Nama login tidak boleh berupa nomor HP."
PESAN_NAMA_SISTEM = "Nama login itu tidak bisa dipakai. Pakai nama lain, ya."
PESAN_SANDI_ANAK_PANJANG = "Sandi anak maksimal %d karakter." % daftar_ortu.SANDI_MAKS
PESAN_PERLU_SANDI = "Isi sandi akun Ayah/Bunda."
PESAN_SANDI_ORTU_SALAH = "Sandi akun Ayah/Bunda belum cocok. Login anak belum diubah."
PESAN_SANDI_LAMA = "Isi sandi lama."
PESAN_SANDI_LAMA_SALAH = "Sandi lama belum cocok. Sandi belum diganti."
PESAN_SANDI_BARU_PENDEK = "Sandi baru minimal %d karakter." % daftar_ortu.SANDI_MIN
PESAN_SANDI_BARU_PANJANG = "Sandi baru maksimal %d karakter." % daftar_ortu.SANDI_MAKS
PESAN_ULANGAN = "Ulangan sandi baru belum sama."

# Nama yang dibuat sistem: akun murid internal dan akun orang tua.
_POLA_NAMA_SISTEM = re.compile(nama_akun.POLA_MURID_INTERNAL + r"|ortu_[0-9a-f]+")
_POLA_LOGIN = re.compile(r"/orang-tua/anak/([^/]+)/login")
_GAGAL_SIMPAN = (admin_registration.RegistrasiBelumSelesai, admin_store.StoreBelumSiap, auth.AkunTakTerbaca,
                 sqlite3.Error, OSError)


def _catat_gagal_simpan(aksi: str, galat: Exception) -> None:
    """Hanya jenis galat: pesannya bisa memuat isian."""
    _log.warning("%s gagal: %s", aksi, type(galat).__name__)


def _kirim_bantuan(penangan, judul: str, teks: str, kode: int = 200) -> None:
    dasar._kirim(penangan, halaman.halaman_bantuan(judul, teks, dasar._url_dukungan()), kode)


# ── Tambah anak ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class _IsianAnak:
    nama: str = field(default="", repr=False)
    kelas: Optional[int] = None
    setuju: bool = False


def _baca_kelas(mentah: str) -> Optional[int]:
    try:
        return learning_profile_ui.baca_kelas_form(mentah)
    except ValueError:  # di luar pilihan form: diperlakukan belum dipilih
        return None


def _lembaga_buka() -> Optional[int]:
    """Id lembaga antrean bila pendaftaran anak siap dan dibuka, selain itu None."""
    keadaan = daftar_anak_gate.keadaan()
    if keadaan.mode != daftar_anak_gate.ANAK:
        return None
    try:
        dibuka = admin_registration.status(admin_store.BAWAAN).dibuka
    except admin_store.StoreBelumSiap as galat:
        _catat_gagal_simpan("status pendaftaran", galat)
        return None
    return keadaan.lembaga_id if dibuka else None


def _kirim_tutup(penangan, kode: int = 200) -> None:
    _kirim_bantuan(penangan, halaman.JUDUL_TAMBAH, PESAN_TUTUP, kode)


def _kirim_form_tambah(penangan, isian: _IsianAnak, galat: str = "", kode: int = 200,
                       token: Optional[str] = None) -> None:
    try:
        token = token or admin_http.buat_token_pendaftaran()
    except admin_store.StoreBelumSiap as gagal:
        _catat_gagal_simpan("token form anak", gagal)
        return _kirim_tutup(penangan, 503)
    dasar._kirim(penangan, halaman.halaman_tambah_anak(
        token, nama=isian.nama, kelas=isian.kelas, setuju=isian.setuju, galat=galat), kode)


def _get_tambah(penangan, principal) -> None:
    if not dasar._ortu(principal):
        return dasar._bukan_ortu_get(penangan, principal)
    if _lembaga_buka() is None:
        return _kirim_tutup(penangan)
    with database.buka() as kon:
        penuh = layanan.anak_penuh(kon, principal.id_akun)
    if penuh:
        return _kirim_bantuan(penangan, halaman.JUDUL_TAMBAH, PESAN_PENUH)
    _kirim_form_tambah(penangan, _IsianAnak())


def _galat_anak(isian: _IsianAnak, lembaga_id: int) -> str:
    """Urutan = urutan tampil di form."""
    mode = admin_registration.ModeAnak(lembaga_id=lembaga_id, setuju=True)
    try:
        admin_registration._nama_anak_sah(isian.nama, mode)
    except ValueError as galat:
        return str(galat)
    if isian.kelas is None:
        return daftar_anak.PESAN_KELAS
    return "" if isian.setuju else daftar_anak.PESAN_SETUJU


def _simpan_anak(penangan, principal, isian: _IsianAnak, token: str, lembaga_id: int) -> None:
    try:
        tinjauan = admin_http.periksa_token_pendaftaran(token)
        layanan.tambah_anak(principal.id_akun, layanan.PermintaanAnak(
            operasi_id=tinjauan["op"], token_domain=admin_http.token_domain(token), nama_anak=isian.nama,
            kelas_sekolah=isian.kelas, lembaga_id=lembaga_id), dasar._kini())
    except layanan.AnakPenuh:
        return _kirim_bantuan(penangan, halaman.JUDUL_TAMBAH, PESAN_PENUH, 409)
    except layanan.PerluBantuanTim:
        return _kirim_bantuan(penangan, halaman.JUDUL_TAMBAH, PESAN_TIM, 409)
    except admin_registration.AntreanBelumSiap:
        return _kirim_tutup(penangan, 503)
    except PermissionError:  # subclass OSError: harus lebih dulu dari _GAGAL_SIMPAN
        return _kirim_form_tambah(penangan, isian, daftar_anak.PESAN_FORM_KEDALUWARSA, 403)
    except _GAGAL_SIMPAN as galat:
        _catat_gagal_simpan("tambah anak", galat)
        return _kirim_form_tambah(penangan, isian, PESAN_ANAK_TERTUNDA, 503, token)
    except (ValueError, KontrakTidakSah, admin_accounts.DomainAkunTidakSah) as galat:
        _catat_gagal_simpan("tambah anak", galat)
        kembar = isinstance(galat, lembaga_store.PenolakanNamaAnak)
        pesan = daftar_anak.PESAN_NAMA_KEMBAR_HABIS if kembar else PESAN_FORM_LAIN
        return _kirim_form_tambah(penangan, isian, pesan, 400)
    dasar._alihkan(penangan, beranda.RUTE_BERANDA)


def _post_tambah(penangan, principal) -> None:
    if not dasar._ortu(principal):
        return dasar.tidak_ada_post(penangan)
    data = dasar._baca_form(penangan, BATAS_TUBUH)
    if data is None or "token_form" not in data or set(data) - KOLOM_TAMBAH:
        return dasar._tolak_isian(penangan)
    lembaga_id = _lembaga_buka()
    if lembaga_id is None:
        return _kirim_tutup(penangan, 403)
    isian = _IsianAnak(data.get("nama_lengkap", "").strip(),
                       _baca_kelas(data.get("kelas_sekolah", "")), data.get("setuju") == "1")
    galat = _galat_anak(isian, lembaga_id)
    if galat:
        return _kirim_form_tambah(penangan, isian, galat, 400)
    _simpan_anak(penangan, principal, isian, data["token_form"], lembaga_id)


# ── Sandi akun ───────────────────────────────────────────────────────────


def _tolak_sandi(penangan, principal, sandi: str, pesan_salah: str) -> Optional[tuple]:
    """(pesan, status) bila sandi akun ditolak; tebakan salah dihitung sekeranjang dengan ganti PIN."""
    kunci = dasar._kunci_laju(penangan, principal)
    if laju_masuk.sedang_diblokir(*kunci):
        return dasar.PESAN_LAJU, 429
    if not layanan.sandi_cocok(principal, sandi):
        laju_masuk.catat_gagal(*kunci)
        return pesan_salah, 200
    laju_masuk.catat_berhasil(*kunci)
    return None


# ── Login anak ───────────────────────────────────────────────────────────


def _anak_rute(principal, id_teks: str) -> Optional[layanan.Anak]:
    if dasar._POLA_ID.fullmatch(id_teks) is None:
        return None
    with database.buka() as kon:
        return layanan.anak_milik(kon, principal.id_akun, int(id_teks))


def _kirim_login(penangan, anak: layanan.Anak, isian_nama: Optional[str] = None, galat: str = "",
                 kode: int = 200) -> None:
    pengguna = anak.akun.pengguna
    dasar._kirim(penangan, halaman.halaman_login_anak(
        anak.siswa_id, anak.nama, None if dasar.akun_internal(pengguna) else pengguna,
        isian_nama=isian_nama, galat=galat), kode)


def _get_login(penangan, principal, id_teks: str) -> None:
    if not dasar._ortu(principal):
        return dasar._bukan_ortu_get(penangan, principal)
    anak = _anak_rute(principal, id_teks)
    if anak is None:
        return dasar._tidak_ada_get(penangan)
    if not layanan.login_bisa_diatur(anak):
        return _kirim_bantuan(penangan, halaman.JUDUL_LOGIN, PESAN_TIM)
    _kirim_login(penangan, anak)


def _galat_login(nama: str, data: dict) -> str:
    if not nama:
        return daftar_anak.PESAN_NAMA_LOGIN
    if kontak_akun.normalisasi_wa(nama) is not None:  # akan bertabrakan dengan masuk memakai nomor
        return PESAN_NOMOR
    if _POLA_NAMA_SISTEM.fullmatch(nama.casefold()):
        return PESAN_NAMA_SISTEM
    try:
        admin_accounts.validasi_alias(nama)
    except KontrakTidakSah:
        return daftar_anak.PESAN_NAMA_LOGIN_TIDAK_SAH
    if len(data["sandi_anak"]) < daftar_ortu.SANDI_MIN:
        return daftar_anak.PESAN_SANDI
    if len(data["sandi_anak"]) > daftar_ortu.SANDI_MAKS:
        return PESAN_SANDI_ANAK_PANJANG
    return "" if data["sandi"] else PESAN_PERLU_SANDI


def _simpan_login(penangan, principal, anak: layanan.Anak, nama: str, sandi_anak: str) -> None:
    try:
        tersimpan = layanan.atur_login_anak(principal.id_akun, anak.siswa_id, nama, sandi_anak)
    except layanan.NamaTerpakai:
        return _kirim_login(penangan, anak, nama, daftar_anak.PESAN_NAMA_TERPAKAI)
    except layanan.PerluBantuanTim:
        return _kirim_bantuan(penangan, halaman.JUDUL_LOGIN, PESAN_TIM, 409)
    except _GAGAL_SIMPAN + (ValueError,) as galat:
        _catat_gagal_simpan("login anak", galat)
        return _kirim_login(penangan, anak, nama, PESAN_BELUM_TERSIMPAN, 503)
    if not tersimpan:
        return dasar.tidak_ada_post(penangan)
    dasar._kirim(penangan, halaman.halaman_login_tersimpan(anak.nama, nama))


def _post_login(penangan, principal, id_teks: str) -> None:
    if not dasar._ortu(principal):
        return dasar.tidak_ada_post(penangan)
    data = dasar._baca_form(penangan, BATAS_TUBUH)
    if data is None or set(data) != KOLOM_LOGIN:
        return dasar._tolak_isian(penangan)
    anak = _anak_rute(principal, id_teks)
    if anak is None:
        return dasar.tidak_ada_post(penangan)
    if not layanan.login_bisa_diatur(anak):
        return _kirim_bantuan(penangan, halaman.JUDUL_LOGIN, PESAN_TIM, 409)
    nama = data["nama_login"].strip()
    galat = _galat_login(nama, data)
    if galat:
        echo = "" if kontak_akun.normalisasi_wa(nama) is not None else nama
        return _kirim_login(penangan, anak, echo, galat, 400)
    ditolak = _tolak_sandi(penangan, principal, data["sandi"], PESAN_SANDI_ORTU_SALAH)
    if ditolak:
        return _kirim_login(penangan, anak, nama, *ditolak)
    _simpan_login(penangan, principal, anak, nama, data["sandi_anak"])


# ── Ganti sandi ──────────────────────────────────────────────────────────


def _get_sandi(penangan, principal) -> None:
    if not dasar._ortu(principal):
        return dasar._bukan_ortu_get(penangan, principal)
    dasar._kirim(penangan, halaman.halaman_ganti_sandi())


def galat_sandi_baru(baru: str, ulang: str) -> str:
    """Aturan sandi baru, dipakai ganti sandi dan lupa sandi lewat email."""
    if len(baru) < daftar_ortu.SANDI_MIN:
        return PESAN_SANDI_BARU_PENDEK
    if len(baru) > daftar_ortu.SANDI_MAKS:
        return PESAN_SANDI_BARU_PANJANG
    return "" if baru == ulang else PESAN_ULANGAN


def _galat_sandi(data: dict) -> str:
    if not data["sandi_lama"]:
        return PESAN_SANDI_LAMA
    return galat_sandi_baru(data["sandi_baru"], data["sandi_ulang"])


def _simpan_sandi(penangan, principal, sandi_baru: str) -> None:
    """Sesi lama mati karena revisi naik; perangkat ini langsung mendapat sesi baru."""
    try:
        baru = layanan.ganti_sandi(principal, sandi_baru)
        token = None if baru is None else sessions.buat_dari_principal(baru)
    except (OSError, ValueError) as galat:
        _catat_gagal_simpan("ganti sandi", galat)
        return dasar._kirim(penangan, halaman.halaman_ganti_sandi(PESAN_BELUM_TERSIMPAN), 503)
    dasar._alihkan(penangan, "/masuk" if token is None else beranda.RUTE_BERANDA, token)


def _post_sandi(penangan, principal) -> None:
    if not dasar._ortu(principal):
        return dasar.tidak_ada_post(penangan)
    data = dasar._baca_form(penangan, BATAS_TUBUH)
    if data is None or set(data) != KOLOM_SANDI:
        return dasar._tolak_isian(penangan)
    galat = _galat_sandi(data)
    if galat:
        return dasar._kirim(penangan, halaman.halaman_ganti_sandi(galat), 400)
    ditolak = _tolak_sandi(penangan, principal, data["sandi_lama"], PESAN_SANDI_LAMA_SALAH)
    if ditolak:
        pesan, kode = ditolak
        return dasar._kirim(penangan, halaman.halaman_ganti_sandi(pesan), kode)
    _simpan_sandi(penangan, principal, data["sandi_baru"])


# ── Rute ─────────────────────────────────────────────────────────────────


_RUTE_GET = {beranda.RUTE_TAMBAH: _get_tambah, beranda.RUTE_SANDI: _get_sandi}
_RUTE_POST = {beranda.RUTE_TAMBAH: _post_tambah, beranda.RUTE_SANDI: _post_sandi}


def _cari(tabel: dict, proses_login: Callable, jalur: str) -> Optional[Callable]:
    cocok = _POLA_LOGIN.fullmatch(jalur)
    if cocok is None:
        return tabel.get(jalur)
    return functools.partial(proses_login, id_teks=cocok.group(1))


def rute_get(jalur: str) -> Optional[Callable]:
    """Penanganan `(penangan, principal)` untuk jalur ini, atau None."""
    return _cari(_RUTE_GET, _get_login, jalur)


def rute_post(jalur: str) -> Optional[Callable]:
    return _cari(_RUTE_POST, _post_login, jalur)

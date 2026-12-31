"""Rute HTTP pendaftaran akun orang tua: `/daftar` membuat akun orang tua + anak pertamanya.

Dipanggil `registration_http` hanya bila `akun_ortu_gate.pendaftaran_aktif(keadaan)`. Validasi bentuk memakai fungsi
yang sama dengan pendaftaran akun anak (`registration_anak_http`); penulisan sepenuhnya lewat
`akun_ortu_layanan.daftar`, lalu sesi orang tua dan alihan ke pembuatan PIN.

Tujuan dan sumber tautan (`pantauan_asal`) dicatat sesudah pendaftaran sukses, di luar saga; gagal mencatat tidak
mengubah hasil pendaftaran.

Validasi server otoritatif dan sebelum menulis apa pun. Sandi tidak pernah dikembalikan ke halaman; nomor WhatsApp
hanya di-echo ke atribut value (di-escape) dan tidak masuk kunci laju, log, atau URL.

Email orang tua disimpan sesudah pendaftaran sukses, di luar saga, hanya bila akun itu belum punya alamat; gagal
menyimpan tidak mengubah hasil pendaftaran. Alamat hanya di-echo ke atribut value dan tidak pernah dicatat.
Konfirmasinya sekaligus email "akun sudah jadi"; keluarga TKA (dari tryout atau anak kelas 6) mendapat tautan bahan.
"""
from __future__ import annotations

import logging
import sqlite3
import time
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Optional

import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import ip_klien
import laju_masuk
import meta_pixel
import pantauan_asal
import pantauan_kunjungan
import registration_anak_http as daftar_anak
import sessions
import surel_ortu_alamat
import tka_asal
import tka_soal
from akun_ortu_pages import RUTE_SELESAI_DAFTAR
from cek_gratis_skor import FORMAT_WAKTU
from surel_ortu_dasar import WAJIB_SAAT_DAFTAR, GalatSurelOrtu
from surel_ortu_pages import PESAN_TIDAK_SAH as PESAN_EMAIL

_log = logging.getLogger(__name__)

TUJUAN_SETELAH_DAFTAR = "/orang-tua/pin"
KUNCI_FORM = frozenset(
    {"wa", "email", "sandi", "nama_lengkap", "kelas_sekolah", "setuju", "token_form", "jalur", "tujuan", "dari",
     tka_asal.PARAMETER})
# Kunci laju tetap per IP untuk percobaan "nomor sudah terdaftar"; nomornya sendiri tidak pernah jadi kunci.
KUNCI_LAJU_NOMOR = "daftar:ortu"  # titik dua tidak sah di nama login, jadi tidak bisa bertabrakan
RUANG_LAJU_SUREL = "surel:daftar"  # konfirmasi email yang diantrekan dari form daftar, per IP
SANDI_MIN = 8
SANDI_MAKS = 4096
PESAN_SANDI_PENDEK = "Sandi minimal 8 karakter."
PESAN_SANDI_PANJANG = "Sandi maksimal 4096 karakter."
PESAN_AKUN_BERUBAH = "Akun berubah saat pendaftaran. Silakan masuk lagi."
EMAIL_ECHO_MAKS = 254


@dataclass(frozen=True)
class _Isian:
    """Isian form; `wa` None = bukan nomor yang sah, `kelas` terisi setelah lolos pemeriksaan."""

    wa_echo: str = field(repr=False)
    wa: Optional[str] = field(repr=False)
    email: str = field(repr=False)
    sandi: str = field(repr=False)
    nama_lengkap: str = field(repr=False)
    kelas_mentah: str
    setuju: bool
    jalur_cek: bool
    kelas: Optional[int] = None


def _baca_isian(data) -> _Isian:
    """Whitelist field; yang tak dikenal ditolak tanpa menulis apa pun."""
    import registration_contact
    if set(data) - KUNCI_FORM or not {"wa", "sandi"} <= set(data):
        raise ValueError(daftar_anak.PESAN_FORM_TIDAK_SAH)
    if "jalur" in data and data["jalur"] != registration_contact.JALUR_FUNNEL:
        raise ValueError(daftar_anak.PESAN_FORM_TIDAK_SAH)
    if not tka_asal.isian_sah(data):
        raise ValueError(daftar_anak.PESAN_FORM_TIDAK_SAH)
    if "tujuan" in data and pantauan_asal.tujuan_sah(data["tujuan"]) is None:
        raise ValueError(daftar_anak.PESAN_FORM_TIDAK_SAH)
    return _Isian(
        wa_echo=registration_contact.echo_wa(data), wa=registration_contact.normalisasi_dari_form(data),
        email=data.get("email", ""), sandi=data["sandi"], nama_lengkap=data.get("nama_lengkap", "").strip(),
        kelas_mentah=data.get("kelas_sekolah", ""), setuju=data.get("setuju") == "1",
        jalur_cek="jalur" in data)


def _email_sah(teks: str) -> bool:
    if not teks.strip():
        return not WAJIB_SAAT_DAFTAR
    return surel_ortu_alamat.normalisasi(teks) is not None


def _periksa_isian(isian: _Isian, mode) -> tuple:
    """(pesan galat pertama atau "", isian yang sudah dibersihkan). Urutan = urutan tampil di form."""
    import admin_registration
    import learning_profile_ui
    import registration_contact
    if isian.wa is None:
        return registration_contact.PESAN_WA_WAJIB, isian
    if not _email_sah(isian.email):
        return PESAN_EMAIL, isian
    if len(isian.sandi) < SANDI_MIN:
        return PESAN_SANDI_PENDEK, isian
    if len(isian.sandi) > SANDI_MAKS:
        return PESAN_SANDI_PANJANG, isian
    try:
        nama = admin_registration._nama_anak_sah(isian.nama_lengkap, mode)
    except ValueError as galat:
        return str(galat), isian
    bersih = replace(isian, nama_lengkap=nama, kelas=learning_profile_ui.baca_kelas_form(isian.kelas_mentah))
    if bersih.kelas is None:
        return daftar_anak.PESAN_KELAS, bersih
    if not isian.setuju:
        return daftar_anak.PESAN_SETUJU, bersih
    return "", bersih


def _kirim_form(penangan, data, isian, pesan, token_form, status=200, **kunci):
    """Render ulang form. Tujuan, sumber, dan penanda TKA dibaca dari `data` mentah supaya bertahan walau ditolak."""
    import landing
    asal = pantauan_asal.dari_form(data)
    kelas = None
    if isian is not None and isian.kelas_mentah in ("1", "2", "3", "4", "5", "6"):
        kelas = int(isian.kelas_mentah)
    penangan._kirim(landing.halaman_daftar(
        pesan, galat=True, mode_ortu=True, token_form=token_form,
        nama_lengkap=isian.nama_lengkap if isian else "", kelas_sekolah=kelas,
        wa=isian.wa_echo if isian else "", email=isian.email[:EMAIL_ECHO_MAKS] if isian else "",
        jalur_cek=bool(isian and isian.jalur_cek),
        tujuan=asal.tujuan, sumber=asal.sumber, untuk_tka=tka_asal.dari_form(data), **kunci), status)


def tangani_get(penangan, keadaan) -> None:
    """Form akun orang tua, atau halaman ditutup / belum tersedia."""
    import admin_http
    import admin_registration
    import admin_store
    import landing
    import registration_contact
    try:
        status = admin_registration.status(admin_store.BAWAAN)
        token_form = admin_http.buat_token_pendaftaran() if status.dibuka else ""
    except admin_store.StoreBelumSiap:
        penangan._kirim(landing.halaman_daftar(
            "Pendaftaran sementara belum tersedia. Akun yang sudah ada tetap bisa masuk.",
            galat=True, pendaftaran_dibuka=False, belum_tersedia=True), 503)
        return
    penangan._kirim(landing.halaman_daftar(
        pendaftaran_dibuka=status.dibuka, token_form=token_form, mode_ortu=True,
        jalur_cek=registration_contact.jalur_funnel_di_query(penangan.path),
        sumber=pantauan_asal.sumber_dari_jalur(penangan.path),
        untuk_tka=tka_asal.dari_jalur(penangan.path)))
    if status.dibuka:
        pantauan_kunjungan.catat(penangan, pantauan_kunjungan.HALAMAN_DAFTAR)


def _permintaan(isian: _Isian, token_mentah: str, keadaan) -> layanan.PermintaanDaftar:
    """Token form yang sah -> permintaan layanan; token yang sama selalu operasi yang sama."""
    import admin_http
    tinjauan = admin_http.periksa_token_pendaftaran(token_mentah)
    return layanan.PermintaanDaftar(
        operasi_id=tinjauan["op"], token_domain=admin_http.token_domain(token_mentah), wa=isian.wa,
        sandi=isian.sandi, nama_anak=isian.nama_lengkap, kelas_sekolah=isian.kelas, lembaga_id=keadaan.lembaga_id)


def _pesan_dari_galat(galat) -> tuple:
    """(pesan ramah, status HTTP) dari ValueError; pesan internal mentah tidak ditampilkan."""
    import lembaga_store
    if isinstance(galat, lembaga_store.PenolakanNamaAnak):
        return daftar_anak.PESAN_NAMA_KEMBAR_HABIS, 200
    teks = str(galat)
    if teks in daftar_anak._PESAN_SAGA_RAMAH:
        return teks, 200
    return daftar_anak.PESAN_TIDAK_DAPAT_DIGUNAKAN, 400


def _catat_asal(data, id_akun: str) -> pantauan_asal.Asal:
    asal = pantauan_asal.dari_form(data)
    waktu = datetime.now(timezone.utc).strftime(FORMAT_WAKTU)
    pantauan_asal.simpan(id_akun, asal.tujuan, asal.sumber, waktu)
    return asal


def _sambutan(data, kelas: Optional[int]) -> dict:
    """Penanda email "akun sudah jadi". Fail-open: galat menghitung TKA tidak menggagalkan daftar atau emailnya."""
    try:
        tka = (tka_asal.dari_form(data) or kelas == tka_soal.KELAS_TKA) and tka_soal.terbuka()
    except Exception as galat:  # noqa: BLE001 - tautan TKA hanya pelengkap
        _log.warning("penanda TKA email sambutan gagal: %s", type(galat).__name__)
        tka = False
    return {"baru": 1, "tka": 1} if tka else {"baru": 1}


def _catat_surel(principal, email: str, kunci_ip: str, sambutan: dict) -> None:
    """Di luar saga. `hanya_baru`: kirim ulang token form tidak menggandakan konfirmasi atau menimpa alamat.

    IP yang sudah mencapai batas laju tetap disimpan alamatnya, tetapi konfirmasi tidak diantrekan.
    """
    if not email.strip():
        return
    boleh = not laju_masuk.sedang_diblokir(RUANG_LAJU_SUREL, kunci_ip)
    try:
        hasil = surel_ortu_alamat.simpan(principal.id_akun, email, time.time(), hanya_baru=True,
                                         kirim_konfirmasi=boleh, sambutan=sambutan, revisi=principal.revisi_auth)
    except (GalatSurelOrtu, surel_ortu_alamat.SandiBerganti, ValueError) as galat:
        _log.warning("email orang tua saat daftar tidak tersimpan: %s", type(galat).__name__)
        return
    if hasil is not None and hasil.diantrekan:
        laju_masuk.catat_gagal(RUANG_LAJU_SUREL, kunci_ip)  # hitungan konfirmasi per IP, bukan kegagalan


def _tujuan_setelah_daftar(sumber: str, untuk_tka: bool) -> str:
    """Dari iklan dan Pixel hidup: halaman antara yang memberi tahu Meta; selain itu langsung ke PIN."""
    tujuan = RUTE_SELESAI_DAFTAR if meta_pixel.aktif_untuk(sumber) else TUJUAN_SETELAH_DAFTAR
    return tka_asal.tandai(tujuan) if untuk_tka else tujuan


def _selesai(penangan, hasil, data, isian) -> None:
    """Catat asal dan email, terbitkan sesi, lalu 303 ke PIN atau halaman antara; sesi gagal = 409 tanpa kuki.

    Datang dari tryout TKA: kuki pengingat dikirim sebelum kuki sesi.
    """
    import admin_http
    asal = _catat_asal(data, hasil.principal.id_akun)
    _catat_surel(hasil.principal, isian.email,
                 ip_klien.ip_klien(penangan.headers, penangan.client_address), _sambutan(data, isian.kelas))
    token = sessions.buat_dari_principal(hasil.principal)
    if token is None:
        _kirim_form(penangan, data, isian, PESAN_AKUN_BERUBAH, admin_http.buat_token_pendaftaran(), 409)
        return
    untuk_tka = tka_asal.dari_form(data)
    penangan.send_response(303)
    penangan.send_header("Location", _tujuan_setelah_daftar(asal.sumber, untuk_tka))
    if untuk_tka:
        penangan.send_header("Set-Cookie", tka_asal.header_kuki(penangan._di_https()))
    penangan.send_header("Set-Cookie", penangan._set_cookie(token))
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def tangani_post(penangan, keadaan) -> None:
    """Daftarkan orang tua + anak secara idempoten (token form = operasi), lalu sesi orang tua."""
    import admin_http
    import admin_registration
    import admin_security
    import admin_store
    from admin_accounts import DomainAkunTidakSah
    from admin_contracts import KontrakTidakSah
    kunci_ip = ip_klien.ip_klien(penangan.headers, penangan.client_address)
    isian = None
    data = {}
    try:
        data = admin_security.baca_form(penangan)
        isian = _baca_isian(data)
        token_baru = admin_http.buat_token_pendaftaran()
        if not admin_registration.status(admin_store.BAWAAN).dibuka:
            raise PermissionError("Pendaftaran ditutup.")
        mode = admin_registration.ModeAnak(lembaga_id=keadaan.lembaga_id, setuju=True)
        pesan, isian = _periksa_isian(isian, mode)
        if pesan:
            _kirim_form(penangan, data, isian, pesan, token_baru)
            return
        if laju_masuk.sedang_diblokir(KUNCI_LAJU_NOMOR, kunci_ip):
            _kirim_form(penangan, data, isian, daftar_anak.PESAN_LAJU, data.get("token_form", token_baru), 429)
            return
        permintaan = _permintaan(isian, data.get("token_form", ""), keadaan)
        hasil = layanan.daftar(permintaan, int(time.time()))
    except admin_registration.AntreanBelumSiap:
        daftar_anak._halaman_belum_siap(penangan)
    # NomorSudahTerdaftar subclass ValueError: harus lebih dulu dari klausa ValueError.
    except ortu.NomorSudahTerdaftar:
        laju_masuk.catat_gagal(KUNCI_LAJU_NOMOR, kunci_ip)
        _kirim_form(penangan, data, isian, "", data["token_form"], nomor_terdaftar=True)
    # PermissionError subclass OSError: harus lebih dulu dari klausa OSError.
    except PermissionError as galat:
        ditutup = "ditutup" in str(galat)
        _kirim_form(penangan, data, isian,
                    daftar_anak.PESAN_DITUTUP if ditutup else daftar_anak.PESAN_FORM_KEDALUWARSA,
                    "" if ditutup else admin_http.buat_token_pendaftaran(), 403,
                    **({"pendaftaran_dibuka": False} if ditutup else {}))
    except (admin_registration.RegistrasiBelumSelesai, admin_store.StoreBelumSiap, OSError,
            auth.AkunTakTerbaca, sqlite3.Error):
        _kirim_form(penangan, data, isian, daftar_anak.PESAN_BELUM_SELESAI, data.get("token_form", ""), 503)
    except (ValueError, KontrakTidakSah, DomainAkunTidakSah) as galat:
        pesan, status = _pesan_dari_galat(galat) if isian else (daftar_anak.PESAN_FORM_TIDAK_SAH, 400)
        _kirim_form(penangan, data, isian, pesan, data.get("token_form") or admin_http.buat_token_pendaftaran(), status)
    else:
        _selesai(penangan, hasil, data, isian)

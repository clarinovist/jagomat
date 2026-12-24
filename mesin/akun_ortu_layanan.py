"""Layanan akun orang tua: pendaftaran, pencarian akun dari nomor, mode anak, PIN keluar, dan kelola akun.

Rute dan halaman hanya memanggil modul ini; aturan aksesnya tidak disalin ke tempat lain. Yang ditegakkan:

- Anak hanya dilayani lewat sambungan aktif di `wali_anak` (`anak_milik`). Selain itu None, dan rute menjawab 404.
- Mulai mode anak menutup sesi orang tua. Kembali hanya dari sesi murid yang bertanda `mode_anak_oleh`, dengan PIN atau
  sandi orang tua yang tertulis di sana dan masih tersambung ke anak itu.
- Hitungan PIN salah di-commit sebelum hasilnya dikembalikan, jadi pemanggil tidak bisa menggulungnya.
- Nomor WhatsApp, sandi, dan PIN tidak masuk galat, log, sesi, atau kunci laju dalam bentuk aslinya.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import sqlite3
import threading
from dataclasses import dataclass, field
from typing import Optional

import admin_registration
import admin_store
import akun_ortu_store as ortu
import auth
import database
import kontak_akun
import laju_masuk
import sessions
import students
import tirai_orang_tua

_log = logging.getLogger(__name__)
_KUNCI_DAFTAR = threading.Lock()  # satu proses melayani semua permintaan

BERHASIL = "berhasil"
PIN_SALAH = ortu.PIN_SALAH
PIN_TERKUNCI = ortu.PIN_TERKUNCI
BATAS_ANAK = 8  # anak tersambung per akun; selebihnya lewat tim
SANDI_SALAH = "sandi_salah"
LAJU_PENUH = "laju_penuh"
TIDAK_BERLAKU = "tidak_berlaku"  # bukan mode anak, sambungan dicabut, atau akun orang tua tidak aktif


class PinBelumAda(ValueError):
    """Mode anak belum boleh dimulai: orang tua belum membuat PIN."""


class SandiPerlu(ValueError):
    """PIN sudah ada; menggantinya wajib dengan sandi akun yang benar."""


class PerluBantuanTim(ValueError):
    """Tidak bisa dilayani sendiri oleh orang tua."""


class AnakPenuh(PerluBantuanTim):
    """Akun sudah memuat `BATAS_ANAK` anak."""


class NamaTerpakai(ValueError):
    """Nama login sudah dipakai atau dicadangkan."""


@dataclass(frozen=True)
class PermintaanDaftar:
    """Isian yang sudah divalidasi bentuknya oleh rute. `token_domain` = `admin_http.token_domain(token form)`."""

    operasi_id: str
    token_domain: str = field(repr=False)
    wa: str = field(repr=False)
    sandi: str = field(repr=False)
    nama_anak: str = field(repr=False)
    kelas_sekolah: int
    lembaga_id: int


@dataclass(frozen=True)
class PermintaanAnak:
    """Anak tambahan untuk akun yang sudah ada; nomor login dan sandinya tidak ditanyakan lagi."""

    operasi_id: str
    token_domain: str = field(repr=False)
    nama_anak: str = field(repr=False)
    kelas_sekolah: int
    lembaga_id: int


@dataclass(frozen=True)
class HasilDaftar:
    principal: auth.PrincipalAkun
    siswa_id: int


@dataclass(frozen=True)
class Anak:
    """Anak tersambung beserta akun murid di belakangnya."""

    siswa_id: int
    nama: str
    kelas_sekolah: Optional[int]
    akun: auth.PrincipalAkun


@dataclass(frozen=True)
class KonteksKunci:
    """Mode anak yang sah: siapa yang boleh kembali, dan dari anak yang mana."""

    id_ortu: str
    siswa_id: int
    pin_berlaku: bool  # False bila sandi akun orang tua diganti sesudah mode anak dibuka


@dataclass(frozen=True)
class HasilKembali:
    status: str
    token: Optional[str] = field(default=None, repr=False)


# ── Pendaftaran ─────────────────────────────────────────────────────────


def _turunan(rahasia: str, label: str) -> str:
    return hmac.new(rahasia.encode("utf-8"), label.encode("utf-8"), hashlib.sha256).hexdigest()


def _login_yatim(kon, wa: str, akun: list) -> Optional[str]:
    """Id pemegang nomor yang akunnya tidak pernah terbit dan tanpa anak (daftar terputus), atau None."""
    pemegang = ortu.id_akun_dari_wa(kon, wa)
    if pemegang is None or any(a.get("id_akun") == pemegang for a in akun) or ortu.anak_dari(kon, pemegang):
        return None
    return pemegang


def _siapkan_akun(id_ortu: str, minta: PermintaanDaftar, kini: int) -> tuple:
    """(principal, baru): catat nomor login lalu terbitkan akunnya. Aman diulang dengan token dan sandi yang sama."""
    akun = auth.muat_akun_ketat()  # tak terbaca = berhenti; jangan sampai semua nomor terlihat yatim
    with database.buka() as kon:
        yatim = _login_yatim(kon, minta.wa, akun)
        if yatim is not None and yatim != id_ortu:
            ortu.hapus_login(kon, yatim)
        baru = ortu.nomor_dari(kon, id_ortu) is None
        ortu.daftarkan_login(kon, id_ortu, minta.wa, kini)
    return auth.terbitkan_akun_orang_tua(id_ortu, minta.sandi), baru


def _batalkan_akun(id_ortu: str) -> None:
    """Lepas akun yang baru dibuat bila anaknya gagal didaftarkan; akun yang sudah punya anak dibiarkan."""
    try:
        with database.buka() as kon:
            ortu.hapus_login(kon, id_ortu)
        auth.hapus_akun_orang_tua(id_ortu)
    except ortu.AkunMasihTersambung:
        return
    except (sqlite3.Error, OSError, ValueError) as galat:
        _log.warning("pembatalan akun orang tua gagal: %s", type(galat).__name__)


def _daftarkan_anak(id_ortu: str, minta: PermintaanDaftar, kini: int) -> int:
    """Anak + akun murid internal (nama acak, sandi turunan yang tidak ditampilkan) langsung tersambung ke akun ini."""
    return admin_registration.daftar_dengan_profil(
        admin_store.BAWAAN, auth.BERKAS_SANDI, database.BAWAAN,
        operasi_id=minta.operasi_id, alias="anak_" + _turunan(minta.token_domain, "nama-anak")[:24],
        sandi=_turunan(minta.sandi, "sandi-anak:" + minta.token_domain),
        nama_anak=minta.nama_anak, kelas_sekolah=minta.kelas_sekolah, profil_parameter=None,
        token_form=minta.token_domain, sekarang=kini, wa=minta.wa,
        mode_anak=admin_registration.ModeAnak(lembaga_id=minta.lembaga_id, setuju=True, wali=id_ortu),
    ).siswa_id


def daftar(minta: PermintaanDaftar, kini: int) -> HasilDaftar:
    """Daftarkan orang tua dan anak pertamanya. Token form yang sama = operasi yang sama.

    `ortu.NomorSudahTerdaftar` bila nomor dipegang akun lain; tidak ada yang ditulis atau disambungkan. Galat lain dari
    pendaftaran anak diteruskan apa adanya setelah akun yang baru dibuat dibatalkan.
    """
    id_ortu = "akun_" + _turunan(minta.token_domain, "akun-orang-tua")[:32]
    with _KUNCI_DAFTAR:
        principal, baru = _siapkan_akun(id_ortu, minta, kini)
        try:
            siswa_id = _daftarkan_anak(id_ortu, minta, kini)
        except Exception:
            if baru:
                _batalkan_akun(id_ortu)
            raise
    return HasilDaftar(principal, siswa_id)


# ── Masuk ───────────────────────────────────────────────────────────────


def identitas_masuk(isian: str) -> tuple:
    """(nama akun untuk `auth.autentikasi`, kunci laju). Isian yang bukan nomor dikembalikan apa adanya.

    Nomor tak dikenal tetap diteruskan sebagai nama supaya `autentikasi` menghitung hash umpan: waktu dan pesannya sama
    dengan sandi salah. Kunci laju memakai sidik nomor baku, jadi 08…, 62…, dan +62… berbagi satu hitungan.
    """
    wa = kontak_akun.normalisasi_wa(isian)
    if wa is None:
        return isian, isian
    kunci = "wa:" + hashlib.sha256(wa.encode("ascii")).hexdigest()
    try:
        with database.buka() as kon:
            id_akun = ortu.id_akun_dari_wa(kon, wa)
    except sqlite3.Error as galat:
        _log.warning("pencarian nomor login gagal: %s", type(galat).__name__)
        id_akun = None
    return (isian if id_akun is None else auth.nama_akun_orang_tua(id_akun)), kunci


# ── Anak dan mode anak ──────────────────────────────────────────────────


def _akun_ortu_aktif(id_ortu: str) -> Optional[dict]:
    akun = auth.cari_akun_id(id_ortu, auth.PERAN_ORANG_TUA)
    return None if akun is None or akun.get("dinonaktifkan") is True else akun


def anak_milik(kon, id_ortu: str, siswa_id: int) -> Optional[Anak]:
    """Anak ini bila tersambung aktif ke akun ini dan akun muridnya aktif; selain itu None (rute menjawab 404)."""
    if type(siswa_id) is not int or not ortu.tersambung(kon, id_ortu, siswa_id):
        return None
    pengguna = students.akun_murid_dari_siswa(kon, siswa_id)
    akun = None if pengguna is None else auth.cari_akun(pengguna)
    if (akun is None or akun.get("peran") != "murid" or akun.get("dinonaktifkan") is True
            or not auth.id_akun_sah(akun.get("id_akun")) or students.siswa_dari_akun(kon, pengguna) != siswa_id):
        return None
    nama = kon.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()[0]
    kelas = kon.execute("SELECT kelas_sekolah FROM profil_belajar WHERE siswa_id = ?", (siswa_id,)).fetchone()
    return Anak(siswa_id, nama, None if kelas is None else kelas[0],
                auth.PrincipalAkun(akun["pengguna"], "murid", akun["id_akun"], auth.revisi_auth(akun)))


def daftar_anak(kon, id_ortu: str) -> tuple:
    """Semua anak tersambung yang akunnya aktif, urut sambungan."""
    calon = (anak_milik(kon, id_ortu, siswa_id) for siswa_id in ortu.anak_dari(kon, id_ortu))
    return tuple(anak for anak in calon if anak is not None)


def sandi_cocok(principal, sandi: Optional[str]) -> bool:
    """Sandi akun orang tua milik sesi ini."""
    cocok = auth.autentikasi(principal.pengguna, sandi) if sandi else None
    return cocok is not None and cocok.id_akun == principal.id_akun


def atur_pin(kon, principal, pin: str, sandi: Optional[str], kini: int) -> None:
    """Buat PIN pertama tanpa sandi; mengganti PIN yang sudah ada wajib sandi (`SandiPerlu`)."""
    if ortu.ada_pin(kon, principal.id_akun):
        if not sandi_cocok(principal, sandi):
            raise SandiPerlu()
    ortu.pasang_pin(kon, principal.id_akun, pin, kini)


def mulai_mode_anak(kon, principal, token_ortu: str, siswa_id: int) -> Optional[str]:
    """Token sesi anak pengganti sesi orang tua; None bila anak bukan miliknya. Tanpa PIN = `PinBelumAda`.

    Sesi orang tua dihapus sebelum token dikembalikan, jadi menekan tombol kembali di peramban tidak membukanya lagi.
    """
    anak = anak_milik(kon, principal.id_akun, siswa_id)
    if anak is None:
        return None
    if not ortu.ada_pin(kon, principal.id_akun):
        raise PinBelumAda()
    token = sessions.buat_dari_principal(anak.akun, mode_anak_oleh=principal.id_akun,
                                         mode_anak_revisi=principal.revisi_auth)
    if token is not None:
        sessions.hapus(token_ortu)
    return token


def konteks_kunci(kon, token: Optional[str]) -> Optional[KonteksKunci]:
    """Konteks kembali ke orang tua, atau None bila sesi ini tidak boleh memakai PIN."""
    id_ortu = sessions.asal_mode_anak(token)
    principal = sessions.ambil_principal(token)
    if id_ortu is None or principal is None:
        return None
    siswa_id = students.siswa_dari_akun(kon, principal.pengguna)
    akun = _akun_ortu_aktif(id_ortu)
    if siswa_id is None or not ortu.tersambung(kon, id_ortu, siswa_id) or akun is None:
        return None
    return KonteksKunci(id_ortu, siswa_id, sessions.revisi_mode_anak(token) == auth.revisi_auth(akun))


def _tukar_ke_ortu(token_anak: str, principal) -> HasilKembali:
    token = sessions.buat_dari_principal(principal)
    if token is None:
        return HasilKembali(TIDAK_BERLAKU)
    sessions.hapus(token_anak)
    tirai_orang_tua.tutup_sesi(token_anak)
    return HasilKembali(BERHASIL, token)


def kembali_dengan_pin(token_anak: Optional[str], pin: str, kini: int) -> HasilKembali:
    """`BERHASIL` + token orang tua, `PIN_SALAH`, `PIN_TERKUNCI`, atau `TIDAK_BERLAKU`."""
    with database.buka() as kon:
        konteks = konteks_kunci(kon, token_anak)
        if konteks is None:
            return HasilKembali(TIDAK_BERLAKU)
        if not konteks.pin_berlaku:
            return HasilKembali(PIN_TERKUNCI)
        hasil = ortu.periksa_pin(kon, konteks.id_ortu, pin, kini)
    if hasil != ortu.PIN_COCOK:
        return HasilKembali(hasil)
    akun = _akun_ortu_aktif(konteks.id_ortu)
    if akun is None:
        return HasilKembali(TIDAK_BERLAKU)
    return _tukar_ke_ortu(token_anak, auth.PrincipalAkun(
        akun["pengguna"], akun["peran"], akun["id_akun"], auth.revisi_auth(akun)))


def kembali_dengan_sandi(token_anak: Optional[str], sandi: str, kunci_ip: str, kini: int) -> HasilKembali:
    """Kembali memakai sandi akun; sekaligus membuka PIN yang terkunci. `SANDI_SALAH`/`LAJU_PENUH` bila ditolak."""
    with database.buka() as kon:
        konteks = konteks_kunci(kon, token_anak)
    if konteks is None:
        return HasilKembali(TIDAK_BERLAKU)
    kunci = "kunci:" + konteks.id_ortu
    if laju_masuk.sedang_diblokir(kunci, kunci_ip):
        return HasilKembali(LAJU_PENUH)
    principal = auth.autentikasi(auth.nama_akun_orang_tua(konteks.id_ortu), sandi)
    if principal is None or principal.id_akun != konteks.id_ortu:
        laju_masuk.catat_gagal(kunci, kunci_ip)
        return HasilKembali(SANDI_SALAH)
    laju_masuk.catat_berhasil(kunci, kunci_ip)
    with database.buka() as kon:
        ortu.buka_kunci_pin(kon, konteks.id_ortu, kini)
    return _tukar_ke_ortu(token_anak, principal)


# ── Kelola akun: tambah anak, login anak, sandi ─────────────────────────


def anak_penuh(kon, id_ortu: str) -> bool:
    return len(ortu.anak_dari(kon, id_ortu)) >= BATAS_ANAK


def _nomor_untuk_anak_baru(id_ortu: str, operasi_id: str) -> str:
    """Nomor login akun ini. Operasi yang anaknya sudah tercatat (kirim ulang) tidak dihitung ke batas."""
    with database.buka() as kon:
        belum = kon.execute(
            "SELECT 1 FROM registrasi_profil_anak WHERE operasi_id = ?", (operasi_id,)).fetchone() is None
        if belum and anak_penuh(kon, id_ortu):
            raise AnakPenuh()
        wa = ortu.nomor_dari(kon, id_ortu)
    if wa is None:
        raise PerluBantuanTim()
    return wa


def tambah_anak(id_ortu: str, minta: PermintaanAnak, kini: int) -> int:
    """`siswa_id` anak baru; token form yang sama = operasi yang sama.

    Sandi internal akun murid diturunkan dari hash sandi akun orang tua (rahasia di server, tidak pernah dipakai
    masuk). `AnakPenuh` / `PerluBantuanTim` tanpa menulis apa pun.
    """
    with _KUNCI_DAFTAR:  # hitung batas dan daftar harus satu langkah
        akun = _akun_ortu_aktif(id_ortu)
        if akun is None:
            raise PerluBantuanTim()
        wa = _nomor_untuk_anak_baru(id_ortu, minta.operasi_id)
        return _daftarkan_anak(id_ortu, PermintaanDaftar(
            operasi_id=minta.operasi_id, token_domain=minta.token_domain, wa=wa, sandi=akun["kunci"],
            nama_anak=minta.nama_anak, kelas_sekolah=minta.kelas_sekolah, lembaga_id=minta.lembaga_id), kini)


def login_bisa_diatur(anak: Anak) -> bool:
    """Akun warisan tanpa `siswa_id` terhubung lewat namanya; mengganti nama memutusnya, jadi lewat tim."""
    akun = auth.cari_akun_id(anak.akun.id_akun, "murid")
    return akun is not None and akun.get("siswa_id") == anak.siswa_id


def _nama_terpakai(kon, akun: auth.PrincipalAkun, nama: str) -> bool:
    """Sama dengan syarat pendaftaran: akun lain, pemilik data anak, dan nama yang dicadangkan pendaftaran."""
    if nama.casefold() == akun.pengguna.strip().casefold():
        return False
    if auth.cari_akun(nama) is not None or admin_registration.alias_pemilik_ada(kon, nama):
        return True
    sidik = admin_registration._sidik_registrasi(nama.casefold())
    dicadangkan = (auth.muat_sandi() or {}).get("registrasi_profil", {})
    return any(r.get("alias_sidik") == sidik and r.get("akun_id") != akun.id_akun for r in dicadangkan.values())


def atur_login_anak(id_ortu: str, siswa_id: int, nama_login: str, sandi_anak: str) -> bool:
    """Ganti nama login dan sandi anak; semua sesi lama anak itu mati. False bila anak bukan milik akun ini.

    Bentuk nama divalidasi pemanggil. Kunci pendaftaran membuat cek nama dan penulisannya satu langkah.
    """
    with admin_registration.kunci_registrasi(admin_store.BAWAAN):
        with database.buka() as kon:
            anak = anak_milik(kon, id_ortu, siswa_id)
            if anak is None:
                return False
            if not login_bisa_diatur(anak):
                raise PerluBantuanTim()
            if _nama_terpakai(kon, anak.akun, nama_login):
                raise NamaTerpakai()
        return auth.setel_login_murid(anak.akun.id_akun, nama_login, sandi_anak) is not None


def ganti_sandi(principal, sandi_baru: str) -> Optional[auth.PrincipalAkun]:
    """Sandi akun orang tua baru; semua sesi lamanya mati. Sandi lama sudah diperiksa pemanggil."""
    return auth.setel_sandi_orang_tua(principal.id_akun, sandi_baru)

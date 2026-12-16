"""Rute admin Event Lomba `/admin/lomba` (7c): daftar, buat, ubah, dan ubah status `lomba_event`.

Hanya pengelola berkuki yang boleh menulis. Non-admin, anonim, dan rute tak dikenal = 404 identik (`h._tidak_ada`).
Urutan POST; tiap langkah yang gagal berhenti tanpa tulis:
1. pengelola (selain itu 404); jalur dan id sah (cacat = 404); event ada untuk ubah dan status (404);
2. sesi berkuki (Basic = 403); body form terbaca, asal sama (lintas situs = 403), bentuk sah (400); tujuan
   status di luar draf/aktif/arsip (400) dicek sebelum token, karena token terikat tujuan;
3. token sah untuk aksi yang terikat id event atau tujuan status (403);
4. isian sah (400, form dikirim ulang dengan pesan);
5. buat: id belum dipakai (409); tulis. Isian per event (jumlah isian Latihan dan Simulasi)
dari form, dalam rentang perakit; jumlah soal tetap.
Tujuan `aktif` (Simpan dan aktifkan) menulis status dalam INSERT/UPDATE yang sama dengan isian. Event arsip tidak
bisa diubah lewat form (409 tanpa tulis); mengaktifkannya lagi lewat kartu Status.
Sukses = PRG 303 ke halaman event dengan kode hasil.
"""
from __future__ import annotations

import datetime
import logging
import re
import sqlite3
import time
from typing import Mapping, Optional, Tuple

import admin_http as h
import admin_lomba_contoh_http as contoh
import admin_lomba_contoh_pages as contoh_pages
import admin_lomba_pages as halaman
import admin_lomba_store as store
import admin_security
import contest_bank as BANK
import contest_format as FMT
import database
import form_token
import lomba_paket_katalog

_log = logging.getLogger(__name__)

SEKSI = "lomba"  # butir "Lomba" di grup Konten (P9-0)
DOMAIN_TOKEN = b"admin-lomba-v1:"
AKSI_BARU = "baru"
KUNCI_TOKEN = "token"
KUNCI_TUJUAN = halaman.KUNCI_TUJUAN
KUNCI_HASIL = "hasil"
MAKS_FIELD = 16
JENIS_DAFTAR, JENIS_BARU, JENIS_UBAH = "daftar", "baru", "ubah"
JENIS_STATUS, JENIS_TAK_DIKENAL = "status", "tak_dikenal"
COPY_TOKEN = "Form kedaluwarsa atau tidak sah. Muat ulang halaman, lalu coba lagi."
COPY_ISIAN = "Isian tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang diubah."
COPY_STATUS_TIDAK_SAH = "Status tujuan tidak dikenal. Pilih Aktifkan, Jadikan draf, atau Arsipkan."
_GALAT_TULIS = (sqlite3.Error, OSError)


class _TidakAda(Exception):
    """Jalur, event, atau kueri tidak dikenal: 404 identik dengan rute tak dikenal."""


def _kini() -> int:
    return int(time.time())


def _hari_ini(sekarang: int) -> datetime.date:
    """Tanggal kalender WIB (UTC+7 tetap, seperti `contest_paket`) untuk hitung mundur ke tanggal lomba."""
    return datetime.datetime.fromtimestamp(sekarang + FMT.OFFSET_WIB_DETIK, datetime.timezone.utc).date()


def id_otomatis(nama: str) -> str:
    """Id slug dari nama event dengan akhiran terkecil yang tersedia. INSERT tetap memeriksa keunikan.

    Sengaja di modul HTTP, bukan `admin_lomba_store`: sidik kontrak rilis menghitung semua berkas
    `*store*.py`, jadi fungsi baca-saja ini di sana mengubah kontrak tanpa perubahan skema.
    """
    dasar = re.sub("[^a-z0-9]+", "_", store._teks(nama, "Nama event", store.NAMA_MAKS).lower()).strip("_")[:64]
    if len(dasar) < 3 or dasar in store.ID_CADANGAN:
        dasar = ("lomba_" + dasar).rstrip("_")
    terpakai = {baris["id"] for baris in store.daftar_event()}
    calon = dasar
    nomor = 1
    while calon in terpakai:
        nomor += 1
        akhir = "_" + str(nomor)
        calon = dasar[:64 - len(akhir)].rstrip("_") + akhir
    return calon


# --- jalur -------------------------------------------------------------------------------------

def _pecah(jalur: str) -> Optional[Tuple[str, Optional[str]]]:
    """(jenis, id_event) untuk jalur milik modul ini; None bila jalur bukan milik modul ini."""
    if jalur == halaman.RUTE:
        return JENIS_DAFTAR, None
    if not jalur.startswith(halaman.RUTE + "/"):
        return None
    sisa = jalur[len(halaman.RUTE) + 1:]
    if sisa == AKSI_BARU:
        return JENIS_BARU, None
    id_event, pemisah, akhiran = sisa.partition("/")
    if store.POLA_ID.fullmatch(id_event) is None:
        return JENIS_TAK_DIKENAL, None
    if not pemisah:
        return JENIS_UBAH, id_event
    if akhiran == JENIS_STATUS:
        return JENIS_STATUS, id_event
    return JENIS_TAK_DIKENAL, None


def _ambil(id_event: str) -> dict:
    baris = store.ambil_event(id_event)
    if baris is None:
        raise _TidakAda()
    return baris


def _kueri_kosong(penangan) -> None:
    try:
        h._query(penangan, diizinkan=frozenset())
    except ValueError:
        raise _TidakAda() from None


def _query_daftar(penangan) -> Tuple[str, Optional[str]]:
    """Tab daftar dan hasil unggah/hapus (hanya di tab Bank soal); kunci atau nilai lain = 404 identik."""
    try:
        kueri = h._query(penangan, diizinkan=frozenset({halaman.KUNCI_TAB, KUNCI_HASIL}))
    except ValueError:
        raise _TidakAda() from None
    tab = kueri.get(halaman.KUNCI_TAB, halaman.TAB_EVENT)
    hasil = kueri.get(KUNCI_HASIL)
    if tab not in halaman.TAB_SAH:
        raise _TidakAda()
    if hasil is not None and (tab != halaman.TAB_BANK or hasil not in contoh_pages.KODE_HASIL):
        raise _TidakAda()
    return tab, hasil


def _isi_bank(penangan, principal, hasil: Optional[str]) -> str:
    """Tab Bank soal: ringkasan katalog per bank, jumlah event pemakai (NULL = bank bawaan), lalu kartu unggah."""
    ringkasan = [BANK.ringkas(b) for b in BANK.daftar_bank()]
    pemakaian = BANK.pemakaian(b.get("bank_id") for b in store.daftar_event())
    return contoh.isi_tab_bank(penangan, principal, hasil, ringkasan, pemakaian)


def _hasil_query(penangan) -> Optional[str]:
    try:
        kueri = h._query(penangan, diizinkan=frozenset({KUNCI_HASIL}))
    except ValueError:
        raise _TidakAda() from None
    if KUNCI_HASIL not in kueri:
        return None
    import admin_lomba_paket_pages as paket_ui
    if kueri[KUNCI_HASIL] not in halaman.KODE_HASIL and kueri[KUNCI_HASIL] not in paket_ui.COPY_HASIL:
        raise _TidakAda()
    return kueri[KUNCI_HASIL]


# --- token -------------------------------------------------------------------------------------

def _aksi_ubah(id_event: str) -> str:
    return f"ubah:{id_event}"


def _aksi_status(id_event: str, tujuan: str) -> str:
    return f"status:{id_event}:{tujuan}"


def _token(principal, sesi: str, aksi: str) -> str:
    return form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=aksi)


def _pastikan_token(principal, sesi: str, data: Mapping, aksi: str) -> None:
    if not form_token.token_sah(principal, sesi, data.get(KUNCI_TOKEN), domain=DOMAIN_TOKEN, aksi=aksi):
        raise PermissionError("token event lomba tidak sah")


def _sesi_cookie(penangan, principal) -> Optional[str]:
    """Sesi berkuki untuk membuat token; None untuk Basic (tampilan baca-saja)."""
    if principal.metode != "cookie":
        return None
    return h._wajib_cookie(penangan, principal)


def _tokens_ubah(penangan, principal, baris: Mapping) -> Optional[dict]:
    sesi = _sesi_cookie(penangan, principal)
    if sesi is None:
        return None
    id_event = baris["id"]
    return {
        "ubah": _token(principal, sesi, _aksi_ubah(id_event)),
        "status": {tujuan: _token(principal, sesi, _aksi_status(id_event, tujuan))
                   for tujuan in store.STATUS_SAH if tujuan != baris["status"]},
    }


# --- isian -------------------------------------------------------------------------------------

def _isian_form(data: Mapping) -> dict:
    """Isian form tanpa token dan tujuan simpan (dibuat baru, tidak mengubah `data`)."""
    return {kunci: nilai for kunci, nilai in data.items() if kunci not in (KUNCI_TOKEN, KUNCI_TUJUAN)}


def _status_simpan(data: Mapping) -> Optional[str]:
    """Tujuan "Simpan dan aktifkan" (aktif) atau tanpa tujuan (None). Tujuan lain = ValueError (400) sebelum tulis."""
    tujuan = data.get(KUNCI_TUJUAN)
    if tujuan is None:
        return None
    if tujuan != store.STATUS_AKTIF:
        raise ValueError("tujuan simpan tidak sah")
    return store.STATUS_AKTIF


def _nilai_ulang(bawaan: Mapping, isian: Mapping) -> dict:
    """Nilai untuk dikirim ulang ke form setelah isian salah: field yang hilang diisi `bawaan`, centang sesuai isian."""
    return {**bawaan, **{k: v for k, v in isian.items() if k != store.KUNCI_CENTANG},
            store.KUNCI_CENTANG: store.KUNCI_CENTANG in isian}


# --- GET ---------------------------------------------------------------------------------------

def _kirim(penangan, principal, isi: str, kode: int = 200, aksi_header: str = "") -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SEKSI, isi, penangan=penangan, skrip=True, judul=halaman.JUDUL, subjudul=halaman.SUBJUDUL,
        skrip_tambahan=contoh.SKRIP_UNGGAH, aksi_header=aksi_header),
        kode, skrip=True, skrip_tambahan=contoh.SKRIP_UNGGAH)


def _isi_ubah(penangan, principal, baris: Mapping, nilai: Mapping, *, hasil: Optional[str] = None,
              pesan: str = "") -> str:
    import admin_lomba_paket_pages as paket_ui
    tokens = _tokens_ubah(penangan, principal, baris)
    with database.buka() as kon:
        paket = lomba_paket_katalog.daftar(kon, baris["id"])
    kartu = paket_ui.kartu(baris["id"], paket,
                           boleh_ubah=tokens is not None and baris["status"] != store.STATUS_ARSIP)
    return paket_ui.umpan_balik(hasil) + halaman.halaman_ubah(baris, nilai, tokens, hasil, pesan, kartu)


def _get(penangan, principal, jenis: str, id_event: Optional[str]) -> None:
    if jenis == JENIS_DAFTAR:
        tab, hasil = _query_daftar(penangan)
        if tab == halaman.TAB_BANK:
            _kirim(penangan, principal, _isi_bank(penangan, principal, hasil))
        else:
            daftar = halaman.halaman_daftar(store.daftar_event(), store.jumlah_penugasan_aktif(),
                                            _hari_ini(_kini()), ringkasan_bank=BANK.ringkas(BANK.BANK_BAWAAN))
            _kirim(penangan, principal, daftar, aksi_header=halaman.aksi_kepala_daftar())
    elif jenis == JENIS_BARU:
        _kueri_kosong(penangan)
        sesi = _sesi_cookie(penangan, principal)
        token = None if sesi is None else _token(principal, sesi, AKSI_BARU)
        _kirim(penangan, principal, halaman.halaman_baru(halaman.nilai_baru_kosong(), token))
    elif jenis == JENIS_UBAH:
        baris = _ambil(id_event)
        hasil = _hasil_query(penangan)
        _kirim(penangan, principal, _isi_ubah(penangan, principal, baris, halaman.nilai_dari_baris(baris),
                                              hasil=hasil))
    else:
        raise _TidakAda()


def tangani_get(penangan, jalur) -> bool:
    """GET daftar, buat, dan ubah. False untuk jalur di luar `/admin/lomba`; selain pengelola = 404 identik."""
    pecah = _pecah(jalur)
    if pecah is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        _get(penangan, principal, *pecah)
    except _TidakAda:
        h._tidak_ada(penangan)
    except _GALAT_TULIS as galat:
        _log.warning("event lomba tidak terbaca: %s", type(galat).__name__)
        _kirim(penangan, principal, halaman.galat_layanan(), 503)
    return True


# --- POST --------------------------------------------------------------------------------------

def _post_baru(penangan, principal, sesi: str, data: Mapping) -> None:
    _pastikan_token(principal, sesi, data, AKSI_BARU)
    isian = _isian_form(data)
    status = _status_simpan(data)
    try:
        if isian.get("id") == "":
            isian["id"] = id_otomatis(isian.get("nama", ""))
        nilai = store.periksa_isian(isian, dengan_id=True)
        store.buat_event(nilai, principal.pengguna, _kini(), status or store.STATUS_DRAF)
    except store.IsianTolak as galat:
        nilai_ulang = _nilai_ulang(halaman.nilai_baru_kosong(), isian)
        _kirim(penangan, principal, halaman.halaman_baru(nilai_ulang, _token(principal, sesi, AKSI_BARU),
                                                         pesan=str(galat)), 400)
        return
    except store.IdSudahAda:
        nilai_ulang = _nilai_ulang(halaman.nilai_baru_kosong(), isian)
        _kirim(penangan, principal, halaman.halaman_baru(nilai_ulang, _token(principal, sesi, AKSI_BARU),
                                                         pesan=halaman.COPY_ID_DIPAKAI), 409)
        return
    hasil = halaman.HASIL_DIBUAT_AKTIF if status else halaman.HASIL_DIBUAT
    h._redirect(penangan, f"{halaman.RUTE}/{nilai['id']}?hasil={hasil}")


def _post_ubah(penangan, principal, sesi: str, baris: Mapping, data: Mapping) -> None:
    id_event = baris["id"]
    _pastikan_token(principal, sesi, data, _aksi_ubah(id_event))
    if baris["status"] == store.STATUS_ARSIP:
        _kirim(penangan, principal, _isi_ubah(penangan, principal, baris, halaman.nilai_dari_baris(baris),
                                              pesan=halaman.COPY_ARSIP_TERKUNCI), 409)
        return
    isian = _isian_form(data)
    status = _status_simpan(data)
    try:
        nilai = store.periksa_isian(isian, dengan_id=False)
    except store.IsianTolak as galat:
        nilai_ulang = _nilai_ulang(halaman.nilai_dari_baris(baris), isian)
        _kirim(penangan, principal, _isi_ubah(penangan, principal, baris, nilai_ulang, pesan=str(galat)), 400)
        return
    if not store.ubah_event(id_event, nilai, principal.pengguna, _kini(), status):
        raise _TidakAda()
    hasil = halaman.HASIL_TERSIMPAN_AKTIF if status else halaman.HASIL_TERSIMPAN
    h._redirect(penangan, f"{halaman.RUTE}/{id_event}?hasil={hasil}")


def _post_status(penangan, principal, sesi: str, baris: Mapping, data: Mapping) -> None:
    id_event = baris["id"]
    tujuan = data.get(KUNCI_TUJUAN)
    if tujuan not in store.STATUS_SAH or set(data) - {KUNCI_TOKEN, KUNCI_TUJUAN}:
        _kirim(penangan, principal, _isi_ubah(penangan, principal, baris, halaman.nilai_dari_baris(baris),
                                              pesan=COPY_STATUS_TIDAK_SAH), 400)
        return
    _pastikan_token(principal, sesi, data, _aksi_status(id_event, tujuan))
    if not store.ubah_status(id_event, tujuan, principal.pengguna, _kini()):
        raise _TidakAda()
    h._redirect(penangan, f"{halaman.RUTE}/{id_event}?hasil={halaman.HASIL_STATUS}")


def _post(penangan, principal, jenis: str, id_event: Optional[str]) -> None:
    if jenis not in (JENIS_BARU, JENIS_UBAH, JENIS_STATUS):
        raise _TidakAda()
    baris = None if jenis == JENIS_BARU else _ambil(id_event)
    sesi = h._wajib_cookie(penangan, principal)
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD)
    if jenis == JENIS_BARU:
        _post_baru(penangan, principal, sesi, data)
    elif jenis == JENIS_UBAH:
        _post_ubah(penangan, principal, sesi, baris, data)
    else:
        _post_status(penangan, principal, sesi, baris, data)


def tangani_post(penangan, jalur) -> bool:
    """POST buat (`/baru`), ubah (`/<id>`), dan ubah status (`/<id>/status`). False untuk jalur di luar modul ini."""
    pecah = _pecah(jalur)
    if pecah is None:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        _post(penangan, principal, *pecah)
    except _TidakAda:
        h._tidak_ada(penangan)
    except PermissionError:
        h._galat(penangan, 403, COPY_TOKEN)
    except ValueError:
        h._galat(penangan, 400, COPY_ISIAN)
    except _GALAT_TULIS as galat:
        _log.warning("event lomba gagal ditulis: %s", type(galat).__name__)
        h._galat(penangan, 503, halaman.COPY_LAYANAN)
    return True

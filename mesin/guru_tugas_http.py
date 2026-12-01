"""Rute guru tugas untuk anak tertaut: `GET /guru/tugas`, `GET` dan `POST /guru/tugas/<order_id>` (Fase 3c, WP3).

Identitas HANYA dari sesi: `guru_akun` = `id_akun` principal peran guru. `order_id` dari path dicocokkan dengan tautan
di SQL (`guru_tugas_baca.anak_tertaut`); `siswa_id` hanya hasil fungsi itu, tidak pernah dari form atau URL, dan field
`siswa_id` di form diabaikan. Selain guru tertaut, jawaban 404 identik dengan rute tak dikenal (`lembaga_http._tidak_ada`).

Gerbang `guru_tugas_aturan.guru_tugas_aktif()` mati = semua rute tugas 404 identik, tanpa efek samping.

Urutan POST: laju, baca form, tertaut (404 identik), token (403), isian (400), batas dan duplikat (409), lalu buat.
Tertaut diperiksa SEBELUM token supaya guru yang bukan pemilik selalu mendapat 404 identik, bukan 403.

Pembuatan sesi dan tugas (urutan tulis dan kompensasi) ada di `guru_tugas_buat`, dipakai juga oleh form Setelah sesi.
Rute ini hanya memetakan kode galat ke respons HTTP. Antrean periksa (D2a) dipasang sebagai hook di awal dispatcher ini.
"""
from __future__ import annotations

import html
import logging
import re
from datetime import date, datetime, timedelta
from typing import List, Optional

import form_token
import guru_jadwal_baca as baca
import guru_jadwal_http as jadwal_http
import guru_pertemuan_aturan as pertemuan
import guru_tautan_anak as tautan_anak
import guru_tugas_aturan as aturan
import guru_tugas_baca as tb
import guru_tugas_buat as gtb
import guru_tugas_dasar as dasar
import guru_tugas_pages as halaman
import kontak_http
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju
from pesanan_transfer_pages import WIB_JAM
from support_pages import halaman_pesan

_log = logging.getLogger(__name__)
RUTE_TUGAS = "/guru/tugas"
PREFIX_ANAK = RUTE_TUGAS + "/"
DOMAIN_TOKEN_TUGAS = b"guru-tugas-form-v1:"
POLA_ORDER = re.compile(r"kor_[0-9a-f]{32}")
KUNCI_TOKEN = "token"
KUNCI_TOPIK = "topik"
KUNCI_TENGGAT = "tenggat"
MAKS_TUGAS_TAMPIL = 20
JUDUL_TOLAK = "Tugas belum bisa dibuat"
TEKS_TOPIK_TIDAK_SAH = "Pilih topik dari daftar yang tersedia."
TEKS_DUPLIKAT = "Tugas yang sama baru saja dibuat. Tunggu sebentar sebelum mengirim lagi."
TEKS_BATAS = (f"Anak ini sudah punya {aturan.BATAS_TUGAS_AKTIF} tugas yang belum dikerjakan. "
              "Tunggu sampai salah satunya selesai.")
TEKS_GALAT_SIMPAN = "Tugas belum bisa dibuat sekarang. Coba lagi sebentar."
TEKS_TENGGAT_LEWAT = "Tenggat otomatis sudah lewat. Tugas tidak bisa dibuat untuk pertemuan ini."
TEKS_GALAT_BACA = "Tugas belum bisa dibaca sekarang. Coba lagi sebentar."
GALAT_BACA_TUGAS = gtb.GALAT_BACA_TUGAS
# Kode galat pembuatan -> (status HTTP, teks). Kode lain tidak mungkin dari rute ini.
STATUS_GALAT_BUAT = {
    gtb.KODE_BATAS: (409, TEKS_BATAS),
    gtb.KODE_DUPLIKAT: (409, TEKS_DUPLIKAT),
    gtb.KODE_BACA: (503, TEKS_GALAT_BACA),
    gtb.KODE_SIMPAN: (500, TEKS_GALAT_SIMPAN),
    gtb.KODE_TENGGAT: (409, TEKS_TENGGAT_LEWAT),
}


# --- gerbang, jalur, dan jam -------------------------------------------------------------------

def hari_ini_wib(kini: str) -> date:
    """Tanggal WIB dari waktu baku UTC naif (`_kini()`). Tanpa jam sistem di dalam logika ini."""
    waktu_utc = datetime.strptime(kini, pertemuan.FORMAT_WAKTU)
    return (waktu_utc + timedelta(hours=WIB_JAM)).date()


def _rute_tugas(jalur: str) -> bool:
    return jalur == RUTE_TUGAS or jalur.startswith(PREFIX_ANAK)


def _order_dari_jalur(jalur: str) -> Optional[str]:
    """`kor_<32 hex>` dari `/guru/tugas/<order_id>`; None untuk jalur tanpa id yang sah."""
    sisa = jalur[len(PREFIX_ANAK):] if jalur.startswith(PREFIX_ANAK) else ""
    return sisa if POLA_ORDER.fullmatch(sisa) else None


def _kirim_tolak(penangan, kode: int, judul: str, teks: str) -> None:
    isi = halaman_pesan(judul, f"<h1>{html.escape(judul)}</h1><p>{html.escape(teks)}</p>")
    penangan._kirim_privat(isi, kode)


def _kirim_galat_laju(penangan, galat: GalatForm) -> None:
    if galat.status == 429:
        _kirim_tolak(penangan, 429, "Terlalu banyak permintaan", "Coba lagi sebentar.")
    else:
        penangan._tolak_isian(galat.status)


def _kirim_galat_buat(penangan, kode: str) -> None:
    status, teks = STATUS_GALAT_BUAT[kode]
    _kirim_tolak(penangan, status, JUDUL_TOLAK, teks)


# --- token ---------------------------------------------------------------------------------------

def _aksi_token(order_id: str) -> str:
    return f"tugas:{order_id}"


def _buat_token(principal, penangan, order_id: str) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN_TUGAS,
                                 aksi=_aksi_token(order_id))


def _token_sah(principal, penangan, order_id: str, token) -> bool:
    return form_token.token_sah(principal, penangan._ambil_token(), token, domain=DOMAIN_TOKEN_TUGAS,
                                aksi=_aksi_token(order_id))


# --- muat dari DB admin (ro) dan latihan.db (ro) --------------------------------------------------

def _nama_anak(akun_id: Optional[str]) -> str:
    """Nama login anak (K6: boleh tampil ke guru); tanpa akun yang terbaca memakai placeholder."""
    nama = tautan_anak.nama_login(akun_id) if akun_id else None
    return nama or baca.PLACEHOLDER_NAMA


def _tertaut(principal, order_id: str, kini: str) -> Optional[dict]:
    """Galat baca DB admin dianggap tidak tertaut (fail-closed)."""
    return gtb.tertaut(principal.id_akun, order_id, kini)


def _muat_daftar(kon, guru_akun: str, kini: str) -> List[dict]:
    """Anak tertaut yang masih ada (invarian F); anak yang keluarganya sudah dihapus tidak dimuat."""
    daftar = []
    for tertaut_baris in tb.daftar_tertaut(kon, guru_akun, kini):
        akun_id = gtb.akun_order(kon, tertaut_baris["order_id"])
        if gtb.anak_aktif(akun_id, tertaut_baris["siswa_id"]):
            daftar.append({"order_id": tertaut_baris["order_id"], "akun_id": akun_id})
    return daftar


def _daftar_anak(principal, kini: str) -> List[dict]:
    baris = jadwal_http._baca_admin(lambda kon: _muat_daftar(kon, principal.id_akun, kini), [])
    daftar = [{"nama": _nama_anak(b["akun_id"]), "order_id": b["order_id"]} for b in baris]
    return sorted(daftar, key=lambda anak_: anak_["nama"].casefold())


def _tugas_guru_untuk_anak(principal, siswa_id: int) -> List[dict]:
    """Tugas guru ini untuk anak itu, terbaru dulu, hanya yang sesinya ditemukan. Melempar bila sumber tak terbaca."""
    milik = [t for t in dasar.daftar_siswa(siswa_id) if t["guru_akun"] == principal.id_akun]
    skor = gtb.skor_sesi(milik)
    return [{**t, **skor[t["sesi_id"]]} for t in milik if t["sesi_id"] in skor]


# --- tampilan --------------------------------------------------------------------------------------

def _baris_tampilan(tugas: dict, hari_ini: date) -> dict:
    return {"topik": pertemuan.label_topik(tugas["topik"]), "tenggat": tugas["tenggat"],
            "status_tenggat": aturan.status_tenggat(tugas["tenggat"], hari_ini),
            "selesai": bool(tugas["selesai"]), "benar": tugas["benar"], "total": tugas["total"]}


def _tugas_tampilan(principal, siswa_id: int, hari_ini: date) -> Optional[List[dict]]:
    """None bila daftar tak terbaca; galat baca dicatat tanpa id."""
    try:
        tugas = _tugas_guru_untuk_anak(principal, siswa_id)
    except GALAT_BACA_TUGAS as galat:
        _log.warning("tugas guru tidak terbaca: %s", type(galat).__name__)
        return None
    return [_baris_tampilan(t, hari_ini) for t in tugas][:MAKS_TUGAS_TAMPIL]


def _tingkat_aman(siswa_id: int) -> Optional[str]:
    try:
        return gtb.tingkat_anak(siswa_id)
    except GALAT_BACA_TUGAS as galat:
        _log.warning("tingkat anak tidak terbaca: %s", type(galat).__name__)
        return None


def _tampilan_anak(principal, penangan, order_id: str, tertaut: dict, kini: str) -> dict:
    hari_ini = hari_ini_wib(kini)
    opsi = gtb.opsi_topik(_tingkat_aman(tertaut["siswa_id"]))
    bisa_isi = bool(opsi)
    return {
        "nama": _nama_anak(tertaut["akun_id"]),
        "order_id": order_id,
        "opsi_topik": opsi,
        "hari_ini": hari_ini.isoformat(),
        "tenggat_maks": (hari_ini + timedelta(days=aturan.TENGGAT_MAKS_HARI)).isoformat(),
        "token": _buat_token(principal, penangan, order_id) if bisa_isi else None,
        "tugas": _tugas_tampilan(principal, tertaut["siswa_id"], hari_ini),
    }


def _kirim_daftar(penangan, principal, kini: str) -> None:
    penangan._kirim_privat(halaman.halaman_daftar(jadwal_http._ident(principal), _daftar_anak(principal, kini)))


def _kirim_anak(penangan, principal, order_id: str, tertaut: dict, kini: str) -> None:
    tampilan = _tampilan_anak(principal, penangan, order_id, tertaut, kini)
    penangan._kirim_privat(halaman.halaman_anak(jadwal_http._ident(principal), tampilan))


# --- POST: urutan tiap langkah gagal = berhenti tanpa tulis --------------------------------------

def _isian_sah(penangan, data: dict, tingkat: Optional[str], kini: str) -> Optional[tuple]:
    """(topik, tenggat) bila isian sah; None bila sudah dibalas 400 atau 503."""
    topik = data.get(KUNCI_TOPIK)
    try:
        sah = aturan.topik_tugas_sah(topik) and gtb.topik_untuk_tingkat(topik, tingkat)
    except ValueError:
        _log.warning("daftar topik tugas tidak terbaca saat kirim")
        _kirim_tolak(penangan, 503, JUDUL_TOLAK, TEKS_GALAT_SIMPAN)
        return None
    if not sah:
        _kirim_tolak(penangan, 400, JUDUL_TOLAK, TEKS_TOPIK_TIDAK_SAH)
        return None
    try:
        tenggat = aturan.baca_tenggat(data.get(KUNCI_TENGGAT), hari_ini_wib(kini))
    except ValueError as galat:
        _kirim_tolak(penangan, 400, JUDUL_TOLAK, str(galat))
        return None
    return topik, tenggat


def _cek_batas_dan_duplikat(penangan, principal, siswa_id: int, topik: str, tenggat, kini: str) -> bool:
    """True bila boleh dibuat. Batas dan duplikat dihitung dari tugas guru ini untuk anak ini saja."""
    try:
        gtb.cek_batas(principal.id_akun, siswa_id, topik, tenggat, kini, cek_duplikat=True)
    except gtb.GalatBuat as galat:
        _kirim_galat_buat(penangan, galat.kode)
        return False
    return True


def _buat_sesi_dan_catat(siswa_id: int, guru_akun: str, topik: str, tenggat, kini: str) -> bool:
    """Sesi latihan dan baris tugas lewat `guru_tugas_buat`. False bila gagal; sesinya sudah dibatalkan di sana."""
    try:
        gtb.buat_sesi_dan_catat(guru_akun, siswa_id, topik, tenggat, kini)
    except gtb.GalatBuat:
        return False
    return True


def _catat_isian(penangan, principal, order_id: str, siswa_id: int, tingkat: Optional[str],
                 data: dict, kini: str) -> None:
    isian = _isian_sah(penangan, data, tingkat, kini)
    if isian is None:
        return
    topik, tenggat = isian
    if not _cek_batas_dan_duplikat(penangan, principal, siswa_id, topik, tenggat, kini):
        return
    if not _buat_sesi_dan_catat(siswa_id, principal.id_akun, topik, tenggat, kini):
        _kirim_tolak(penangan, 500, JUDUL_TOLAK, TEKS_GALAT_SIMPAN)
        return
    lembaga_http._alihkan(penangan, f"{RUTE_TUGAS}/{order_id}")


def _proses_post(penangan, principal, order_id: str, kini: str) -> None:
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        _kirim_galat_laju(penangan, galat)
        return
    data = kontak_http._baca_form(penangan)
    if data is None:
        penangan._tolak_isian()
        return
    tertaut = _tertaut(principal, order_id, kini)
    if tertaut is None:
        lembaga_http._tidak_ada(penangan)
        return
    if not _token_sah(principal, penangan, order_id, data.get(KUNCI_TOKEN)):
        penangan._tolak_isian(403)
        return
    try:
        tingkat = gtb.tingkat_anak(tertaut["siswa_id"])
    except GALAT_BACA_TUGAS as galat:
        _log.warning("tingkat anak tidak terbaca saat kirim: %s", type(galat).__name__)
        _kirim_tolak(penangan, 503, JUDUL_TOLAK, TEKS_GALAT_BACA)
        return
    _catat_isian(penangan, principal, order_id, tertaut["siswa_id"], tingkat, data, kini)


# --- dispatcher ----------------------------------------------------------------------------------

def _tangani_periksa_get(penangan, jalur: str) -> bool:
    """Antrean periksa (D2a) memakai dispatcher ini agar `web.py` tidak berubah. Impor lokal: hindari siklus."""
    import guru_periksa_http
    if guru_periksa_http.tangani_get(penangan, jalur):
        return True
    import guru_tugas_penilaian_http
    return guru_tugas_penilaian_http.tangani_get(penangan, jalur)


def _tangani_periksa_post(penangan, jalur: str) -> bool:
    import guru_periksa_http
    if guru_periksa_http.tangani_post(penangan, jalur):
        return True
    import guru_tugas_penilaian_http
    return guru_tugas_penilaian_http.tangani_post(penangan, jalur)


def tangani_get(penangan, jalur: str) -> bool:
    """GET `/guru/tugas`, `/guru/tugas/<order_id>`, dan rute periksa. False untuk jalur di luar rute ini."""
    if _tangani_periksa_get(penangan, jalur):
        return True
    if not _rute_tugas(jalur):
        return False
    principal = jadwal_http._principal_guru(penangan)
    if not aturan.guru_tugas_aktif() or principal is None:
        lembaga_http._tidak_ada(penangan)
        return True
    kini = jadwal_http._kini()
    if jalur == RUTE_TUGAS:
        _kirim_daftar(penangan, principal, kini)
        return True
    order_id = _order_dari_jalur(jalur)
    tertaut = _tertaut(principal, order_id, kini) if order_id else None
    if tertaut is None:
        lembaga_http._tidak_ada(penangan)
        return True
    _kirim_anak(penangan, principal, order_id, tertaut, kini)
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/guru/tugas/<order_id>` dan rute periksa. Dipanggil setelah palang sandi dan guard asal dispatcher."""
    if _tangani_periksa_post(penangan, jalur):
        return True
    if not _rute_tugas(jalur):
        return False
    principal = jadwal_http._principal_guru(penangan)
    order_id = _order_dari_jalur(jalur)
    if not aturan.guru_tugas_aktif() or principal is None or order_id is None:
        lembaga_http._tidak_ada(penangan)
        return True
    _proses_post(penangan, principal, order_id, jadwal_http._kini())
    return True

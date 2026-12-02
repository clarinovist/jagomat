"""Rute guru antrean periksa (D2a): `GET /guru/periksa`, `GET` dan `POST /guru/periksa/<sesi>`.

Identitas HANYA dari sesi: principal peran guru. `<sesi>` dari path wajib bilangan bulat, lalu dicocokkan dengan
tugas milik guru dan anak yang masih tertaut (`guru_periksa_baca.detail`). Selain itu jawaban 404 identik dengan
rute tak dikenal (`lembaga_http._tidak_ada`), tanpa efek samping.

Gerbang `GURU_TUGAS_AKTIF` mati = semua rute periksa 404 identik. Urutan POST: laju, baca form, milik (404 identik),
anak sudah selesai mengerjakan (409), token (403), isian sesuai soal (400), lalu tulis. Hanya guru pemilik yang bisa
menulis tinjauan; komentar di-escape saat tampil dan dibatasi panjangnya saat masuk.

Dipasang lewat dispatcher `guru_tugas_http` (hook satu baris); rute terdaftar di `web.AKSES_RUTE_GET/POST`.
"""
from __future__ import annotations

import html
import logging
import re
import sqlite3
import urllib.parse
from typing import List, Optional

import form_token
import guru_catatan_dasar as catatan
import guru_catatan_form as formulir
import guru_jadwal_http as jadwal_http
import guru_periksa_aturan as aturan
import guru_periksa_baca as baca
import guru_periksa_dasar as dasar
import guru_periksa_pages as halaman
import guru_tugas_aturan as gta
import guru_tugas_dasar as tugas_dasar
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju
from support_pages import halaman_pesan

_log = logging.getLogger(__name__)
RUTE = "/guru/periksa"
RUTE_TUGAS_PENILAIAN = "/guru/tugas-penilaian"
PREFIX = RUTE + "/"
DOMAIN_TOKEN_PERIKSA = b"guru-periksa-form-v1:"
POLA_SESI = re.compile(r"[1-9][0-9]{0,17}")  # 1 sampai 18 digit tanpa nol di depan
KUNCI_TOKEN = "token"
KUNCI_AKSI = "aksi"
AWALAN_BAHAS = "bahas_"
AWALAN_KOMENTAR = "komentar_"
NILAI_BAHAS = "1"
PESAN_TERSIMPAN = "tersimpan"
PESAN_SELESAI = "selesai"
TEKS_PESAN = {PESAN_TERSIMPAN: "Tanda tersimpan.", PESAN_SELESAI: "Soal ditandai selesai diperiksa."}
JUDUL_TOLAK = "Tinjauan belum bisa disimpan"
TEKS_BELUM_SELESAI = "Tugas ini belum selesai dikerjakan anak. Tandai setelah anak mengirim jawabannya."
TEKS_GALAT_SIMPAN = "Tinjauan belum bisa disimpan sekarang. Coba lagi sebentar."
TEKS_GALAT_BACA = "Antrean belum bisa dibaca sekarang. Muat ulang halaman nanti."
GALAT_DATA = (tugas_dasar.GalatTugas, catatan.GalatCatatanSesi, sqlite3.Error, OSError, ValueError)


# --- jalur, token, dan kirim ---------------------------------------------------------------------

def _jalur_periksa(jalur: str) -> bool:
    return jalur == RUTE or jalur.startswith(PREFIX)


def _sesi_dari_jalur(jalur: str) -> Optional[int]:
    """`<sesi>` dari `/guru/periksa/<sesi>`; None untuk jalur tanpa bilangan yang sah."""
    sisa = jalur[len(PREFIX):] if jalur.startswith(PREFIX) else ""
    return int(sisa) if POLA_SESI.fullmatch(sisa) else None


def _pesan_get(jalur_penuh: str) -> Optional[str]:
    """Banner hanya dari kode tetap; nilai `pesan` lain diabaikan."""
    kueri = urllib.parse.parse_qs(urllib.parse.urlparse(jalur_penuh).query)
    return TEKS_PESAN.get((kueri.get("pesan") or [""])[0])


def _aksi_token(sesi_id: int) -> str:
    return f"periksa:{sesi_id}"


def _buat_token(principal, penangan, sesi_id: int) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN_PERIKSA,
                                 aksi=_aksi_token(sesi_id))


def _token_sah(principal, penangan, sesi_id: int, token) -> bool:
    return form_token.token_sah(principal, penangan._ambil_token(), token, domain=DOMAIN_TOKEN_PERIKSA,
                                aksi=_aksi_token(sesi_id))


def _kirim_tolak(penangan, kode: int, judul: str, teks: str) -> None:
    isi = halaman_pesan(judul, f"<h1>{html.escape(judul)}</h1><p>{html.escape(teks)}</p>")
    penangan._kirim_privat(isi, kode)


def _kirim_galat_laju(penangan, galat: GalatForm) -> None:
    if galat.status == 429:
        _kirim_tolak(penangan, 429, "Terlalu banyak permintaan", "Coba lagi sebentar.")
    else:
        penangan._tolak_isian(galat.status)


def _detail_milik(principal, sesi_id: int, kini: str) -> Optional[dict]:
    """Detail tugas bila milik guru dan anaknya tertaut. Galat baca dianggap tidak milik (tertutup)."""
    try:
        return baca.detail(principal.id_akun, sesi_id, kini)
    except GALAT_DATA as galat:
        _log.warning("antrean periksa tidak terbaca: %s", type(galat).__name__)
        return None


# --- GET -------------------------------------------------------------------------------------------

def _menu(principal) -> str:
    """Menu samping Panel Guru ('' bila sakelar mati: halaman lama byte-sama)."""
    import guru_panel_http
    return guru_panel_http.menu_halaman("/guru/periksa", principal)


def _kirim_antrean(penangan, principal, kini: str) -> None:
    try:
        daftar = baca.antrean(principal.id_akun, kini)
    except GALAT_DATA:
        _log.warning("antrean periksa tidak terbaca")
        _kirim_tolak(penangan, 503, "Antrean periksa", TEKS_GALAT_BACA)
        return
    penangan._kirim_privat(halaman.halaman_antrean(jadwal_http._ident(principal), daftar,
                                                   menu_html=_menu(principal)))


_POLA_LAMPIRAN = re.compile(r"/guru/periksa/([1-9][0-9]{0,17})/lampiran/([1-9][0-9]{0,17})")


def _lampiran_tugas(sesi_id: int) -> dict:
    """Coretan + foto tugas (tanpa AI) untuk satu sesi; galat baca = kosong (halaman tetap tampil)."""
    import tugas_lampiran
    try:
        with jadwal_http._buka_belajar_baca() as kon:
            return tugas_lampiran.daftar(kon, sesi_id)
    except (sqlite3.Error, OSError, ValueError):
        _log.warning("lampiran tugas tidak terbaca")
        return {"foto": [], "coretan": {}}


def _kirim_lampiran(penangan, principal, sesi_id: int, lampiran_id: int, kini: str) -> None:
    """Berkas lampiran tugas hanya untuk guru yang tugasnya tertaut; selain itu 404 identik. Content-Type tetap."""
    import tugas_lampiran
    if _detail_milik(principal, sesi_id, kini) is None:
        lembaga_http._tidak_ada(penangan)
        return
    try:
        with jadwal_http._buka_belajar_baca() as kon:
            hasil = tugas_lampiran.ambil(kon, sesi_id, lampiran_id)
    except (sqlite3.Error, OSError, ValueError):
        hasil = None
    if hasil is None:
        lembaga_http._tidak_ada(penangan)
        return
    isi, mime = hasil
    penangan.send_response(200)
    penangan.send_header("Content-Type", mime)
    penangan.send_header("Content-Length", str(len(isi)))
    penangan.send_header("Cache-Control", "private, no-store")
    penangan.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
    penangan.end_headers()
    penangan.wfile.write(isi)


def _antrean_samping(principal) -> list:
    """Antrean untuk kartu samping Panel Guru (kosong bila antrean tak terbaca); dipanggil hanya saat panel hidup."""
    try:
        return baca.antrean(principal.id_akun, jadwal_http._kini())
    except GALAT_DATA:
        return []


def _kirim_detail(penangan, principal, sesi_id: int, detail: dict) -> None:
    menu = _menu(principal)
    tampilan = {
        **detail,
        "lampiran": _lampiran_tugas(sesi_id),
        "aksi_form": f"{PREFIX}{sesi_id}",
        "token": _buat_token(principal, penangan, sesi_id) if detail["selesai"] else None,
        "antrean": _antrean_samping(principal) if menu else [],
    }
    import guru_panel_http
    if guru_panel_http.aktif():
        import guru_v2_periksa
        tampilan["soal_lengkap"] = baca.soal_tinjauan(sesi_id)
        gerbang = guru_panel_http._gerbang(principal)
        gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
        cat, periksa = guru_panel_http._lencana(principal, gerbang)
        penangan._kirim_privat(guru_v2_periksa.periksa(
            tampilan,
            menu=guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
            nama_guru=guru_panel_http._nama_guru(principal), wa=guru_panel_http._wa_guru(principal) or ""))
        return
    penangan._kirim_privat(halaman.halaman_detail(jadwal_http._ident(principal), tampilan,
                                                  TEKS_PESAN.get(_pesan_get(penangan.path) or ""), menu))


# --- POST: urutan tiap langkah gagal = berhenti tanpa tulis --------------------------------------

def _soal_dari_form(data: dict, soal: List[dict]) -> List[dict]:
    """Tanda bahas dan komentar per soal dari form. Kunci harus persis sesuai soal latihan; selain itu ValueError."""
    nomor = [s["nomor"] for s in soal]
    wajib = {KUNCI_TOKEN, KUNCI_AKSI} | {f"{AWALAN_KOMENTAR}{n}" for n in nomor}
    izin = wajib | {f"{AWALAN_BAHAS}{n}" for n in nomor}
    if not wajib <= set(data) or not set(data) <= izin:
        raise ValueError("Isian tidak sesuai soal latihan.")
    if data[KUNCI_AKSI] not in aturan.AKSI_SAH:
        raise ValueError("Aksi tidak dikenal.")
    hasil = []
    for n in nomor:
        bahas = data.get(f"{AWALAN_BAHAS}{n}")
        if bahas not in (None, NILAI_BAHAS):
            raise ValueError("Tanda bahas tidak sah.")
        hasil.append({"nomor": n, "bahas": bahas == NILAI_BAHAS,
                      "komentar": aturan.normalisasi_komentar(data[f"{AWALAN_KOMENTAR}{n}"])})
    return hasil


def _jalur_tersimpan(sesi_id: int, pesan: str) -> str:
    return f"{PREFIX}{sesi_id}?pesan={pesan}"


def _catat_isian(penangan, principal, sesi_id: int, detail: dict, data: dict, kini: str) -> None:
    try:
        soal = _soal_dari_form(data, detail["soal"])
    except ValueError as galat:
        _kirim_tolak(penangan, 400, JUDUL_TOLAK, str(galat))
        return
    selesai = data[KUNCI_AKSI] == aturan.AKSI_SELESAI
    try:
        dasar.simpan(sesi_id=sesi_id, siswa_id=detail["siswa_id"], guru_akun=principal.id_akun, soal=soal,
                     selesai=selesai, dibuat=kini)
    except GALAT_DATA:
        _log.warning("tinjauan tugas gagal ditulis")
        _kirim_tolak(penangan, 503, JUDUL_TOLAK, TEKS_GALAT_SIMPAN)
        return
    lembaga_http._alihkan(penangan, _jalur_tersimpan(sesi_id, PESAN_SELESAI if selesai else PESAN_TERSIMPAN))


def _proses_post(penangan, principal, sesi_id: int, kini: str) -> None:
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        _kirim_galat_laju(penangan, galat)
        return
    data = formulir.baca_isian(penangan)
    if data is None:
        penangan._tolak_isian()
        return
    detail = _detail_milik(principal, sesi_id, kini)
    if detail is None:
        lembaga_http._tidak_ada(penangan)
        return
    if not detail["selesai"]:
        _kirim_tolak(penangan, 409, JUDUL_TOLAK, TEKS_BELUM_SELESAI)
        return
    if not _token_sah(principal, penangan, sesi_id, data.get(KUNCI_TOKEN)):
        penangan._tolak_isian(403)
        return
    _catat_isian(penangan, principal, sesi_id, detail, data, kini)


# --- dispatcher ----------------------------------------------------------------------------------

def _antrean_atau_alih(penangan, principal, kini: str) -> None:
    """Panel Guru hidup: daftar periksa pindah ke Tugas & Penilaian; sakelar mati = daftar lama."""
    import guru_panel_http
    if guru_panel_http.aktif():
        lembaga_http._alihkan(penangan, RUTE_TUGAS_PENILAIAN)
        return
    _kirim_antrean(penangan, principal, kini)


def tangani_get(penangan, jalur: str) -> bool:
    """GET `/guru/periksa` dan `/guru/periksa/<sesi>`. False untuk jalur di luar awalan."""
    if not _jalur_periksa(jalur):
        return False
    principal = jadwal_http._principal_guru(penangan)
    if not gta.guru_tugas_aktif() or principal is None:
        lembaga_http._tidak_ada(penangan)
        return True
    kini = jadwal_http._kini()
    if jalur == RUTE:
        _antrean_atau_alih(penangan, principal, kini)
        return True
    cocok = _POLA_LAMPIRAN.fullmatch(jalur)
    if cocok:
        _kirim_lampiran(penangan, principal, int(cocok.group(1)), int(cocok.group(2)), kini)
        return True
    sesi_id = _sesi_dari_jalur(jalur)
    detail = _detail_milik(principal, sesi_id, kini) if sesi_id is not None else None
    if detail is None:
        lembaga_http._tidak_ada(penangan)
        return True
    _kirim_detail(penangan, principal, sesi_id, detail)
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/guru/periksa/<sesi>`. Dipanggil setelah palang sandi dan guard asal dispatcher."""
    if not _jalur_periksa(jalur):
        return False
    principal = jadwal_http._principal_guru(penangan)
    sesi_id = _sesi_dari_jalur(jalur)
    if not gta.guru_tugas_aktif() or principal is None or sesi_id is None:
        lembaga_http._tidak_ada(penangan)
        return True
    _proses_post(penangan, principal, sesi_id, jadwal_http._kini())
    return True

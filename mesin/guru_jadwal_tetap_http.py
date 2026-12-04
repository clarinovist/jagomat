"""Rute guru usulan jadwal tetap: `GET` dan `POST /guru/jadwal-tetap` (Fase 3d, WP2).

Identitas HANYA dari sesi: `guru_akun` = `id_akun` principal peran guru. Tidak ada id dari URL atau form.

Gerbang `guru_jadwal_tetap_aturan.guru_jadwal_tetap_aktif()` mati, atau principal bukan guru (admin, murid, mode lokal),
menjawab 404 identik rute tak dikenal (`lembaga_http._tidak_ada`) tanpa membaca atau membuat DB. Anonim sudah
dijawab palang sandi sebelum dispatcher ini.

Urutan POST, berhenti tanpa tulis pada langkah pertama yang gagal: gerbang dan principal (404), laju (kunci pengguna,
hanya setelah principal diketahui), baca form (400), token (403), `mulai` = Senin H+7 dari `aturan.senin_berlaku` menurut
tanggal WIB server (400), buang `token`+`mulai` lalu `blok_dari_form` (400 generik), `dasar.usul` (batas harian 409,
galat lain 503). Sukses dan no-op sama-sama PRG 303 ke `?pesan=tersimpan`.

GET menerima `?minggu=YYYY-MM-DD` (Senin, minggu ini sampai MINGGU_MAJU ke depan; nilai lain = 404 identik) dan
`?pesan=tersimpan` (nilai lain diabaikan tanpa gema).
"""
from __future__ import annotations

import html
import logging
import re
import urllib.parse
from datetime import date, timedelta
from typing import List, Optional

import form_token
import guru_jadwal_http as jadwal_http
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as dasar
import guru_jadwal_tetap_pages as halaman
import guru_jadwal_tetap_selisih as selisih
import guru_izin_http
import guru_ketersediaan_pages as ketersediaan
import jadwal_dasar as jd
import kapasitas
import kapasitas_baca as kb
import lembaga_http
from learning_cycle_http import GalatForm, _batasi_laju
from support_pages import halaman_pesan

_log = logging.getLogger(__name__)

RUTE = "/guru/jadwal-tetap"
DOMAIN_TOKEN_JADWAL_TETAP = b"guru-jadwal-tetap-form-v1:"
AKSI_USUL = "usul"
KUNCI_TOKEN = "token"
KUNCI_MULAI = halaman.KUNCI_MULAI
PESAN_TERSIMPAN = "tersimpan"
BATAS_FORM = 2048
BATAS_KOLOM = len(aturan.KUNCI_FORM) + 2  # 28 field jadwal ditambah token dan mulai
MINGGU_MAJU = 4
BATAS_RIWAYAT_TAMPIL = 5
_POLA_TANGGAL = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
JUDUL_TOLAK = "Jadwal belum bisa disimpan"
TEKS_FORM_TIDAK_SAH = ("Isian jadwal tidak sah. Periksa tiap blok: jam dalam kelipatan 30 menit, minimal 60 menit, "
                       "mulai dan selesai diisi bersama, dan blok dalam satu hari tidak boleh tumpang tindih.")
TEKS_BATAS = (f"Anda sudah mengirim {aturan.BATAS_USULAN_PER_HARI} usulan dalam 24 jam terakhir. "
              "Coba lagi nanti.")
TEKS_GALAT_SIMPAN = "Jadwal belum bisa disimpan sekarang. Coba lagi sebentar."
TEKS_MULAI = "Pilih tanggal mulai berlaku: hari Senin, paling cepat 7 hari lagi."
TEKS_LAJU = "Coba lagi sebentar."


# --- token ------------------------------------------------------------------------------------

def _buat_token(principal, penangan) -> str:
    return form_token.buat_token(principal, penangan._ambil_token(), domain=DOMAIN_TOKEN_JADWAL_TETAP,
                                 aksi=AKSI_USUL)


def _token_sah(principal, penangan, token) -> bool:
    return form_token.token_sah(principal, penangan._ambil_token(), token, domain=DOMAIN_TOKEN_JADWAL_TETAP,
                                aksi=AKSI_USUL)


# --- baca keadaan (GET) -----------------------------------------------------------------------

def _blok_dari_baris(baris: Optional[dict]) -> Optional[tuple]:
    """Blok terurut dari teks tersimpan. None bila tak ada baris; teks tak sah melempar ValueError."""
    return None if baris is None else aturan.urai_blok(baris["blok"])


_KOSONG = {"tidak_terbaca": True, "aktif": None, "terjadwal": None, "menunggu": None, "menunggu_mulai": None,
           "ditolak": False, "pilihan": (), "usulan": []}


def _status_usulan(baris: dict, id_menunggu: Optional[int]) -> tuple:
    if baris["putusan"] == dasar.PUTUSAN_SETUJU:
        return "Disetujui", "kt-c-hijau"
    if baris["putusan"] == dasar.PUTUSAN_TOLAK:
        return "Ditolak", "kt-c-koral"
    if baris["usulan_id"] == id_menunggu:
        return "Menunggu admin", "kt-c-amber"
    return "Diganti usulan baru", ""


def _usulan_tampil(riwayat: List[dict], id_menunggu: Optional[int]) -> List[dict]:
    """Usulan guru terbaru sebagai item "Pengajuan saya": selisih terhadap jadwal disetujui sebelumnya."""
    hasil = []
    for baris in riwayat:
        if baris["asal"] != dasar.ASAL_GURU or len(hasil) >= BATAS_RIWAYAT_TAMPIL:
            continue
        acuan = next((b for b in riwayat if b["usulan_id"] < baris["usulan_id"]
                      and b["putusan"] == dasar.PUTUSAN_SETUJU), None)
        lama = None if acuan is None else aturan.urai_blok(acuan["blok"])
        baru = aturan.urai_blok(baris["blok"])
        judul = "; ".join(selisih.ringkas_selisih(lama, baru)) or "Jadwal tetap tanpa perubahan"
        status, kelas = _status_usulan(baris, id_menunggu)
        sub = []
        if baris.get("mulai"):
            sub.append("Mulai " + selisih.tanggal_pendek(date.fromisoformat(baris["mulai"])))
        sub.append("Diajukan " + selisih.tanggal_pendek(jd.tanggal_wib(baris["dibuat"])))
        hasil.append({"judul": judul, "status": status, "kelas": kelas, "sub": [" · ".join(sub)], "aksi": "",
                      "waktu": baris["dibuat"]})
    return hasil


def _keadaan(guru_akun: str, hari_ini: date) -> dict:
    """Keadaan untuk halaman. Galat baca atau teks tersimpan tak sah = `tidak_terbaca`, tanpa data sama sekali."""
    try:
        versi = dasar.versi(guru_akun)
        menunggu_baris = dasar.menunggu(guru_akun)
        menunggu = _blok_dari_baris(menunggu_baris)
        ditolak = dasar.ditolak_terakhir(guru_akun) is not None
        lini = aturan.linimasa(versi) if versi else ()
        id_menunggu = None if menunggu_baris is None else menunggu_baris["usulan_id"]
        usulan = _usulan_tampil(dasar.riwayat(guru_akun), id_menunggu)
    except (dasar.GalatTetap, ValueError) as galat:
        _log.warning("jadwal tetap guru tidak terbaca: %s", type(galat).__name__)
        return dict(_KOSONG)
    aktif = aturan.berlaku_pada(lini, hari_ini) if lini else None
    terjadwal = aturan.blok_terjadwal(lini, hari_ini)
    pilihan = menunggu if menunggu is not None else ((terjadwal[1] if terjadwal else aktif) or ())
    mulai = None if menunggu_baris is None else aturan.tanggal_mulai(menunggu_baris.get("mulai"))
    return {"tidak_terbaca": False, "aktif": aktif, "terjadwal": terjadwal, "menunggu": menunggu,
            "menunggu_mulai": mulai, "ditolak": ditolak, "pilihan": pilihan, "usulan": usulan}


def _kueri(penangan, hari_ini: date) -> Optional[tuple]:
    """(tersimpan, senin minggu tampil) atau None bila `minggu` tidak sah (404)."""
    kueri = urllib.parse.parse_qs(urllib.parse.urlsplit(penangan.path).query, keep_blank_values=True)
    tersimpan = kueri.get("pesan", []) == [PESAN_TERSIMPAN]
    senin_ini = kapasitas.senin_dari(hari_ini)
    senin = senin_ini
    if "minggu" in kueri:
        teks = kueri["minggu"][0] if len(kueri["minggu"]) == 1 else ""
        if _POLA_TANGGAL.fullmatch(teks) is None:
            return None
        try:
            senin = date.fromisoformat(teks)
        except ValueError:
            return None
        if senin.weekday() != 0 or not senin_ini <= senin <= senin_ini + timedelta(weeks=MINGGU_MAJU):
            return None
    return tersimpan, senin


def _nav(senin: date, senin_ini: date) -> dict:
    tautan = lambda t: f"{RUTE}?minggu={t.isoformat()}"
    return {"sebelum": tautan(senin - timedelta(weeks=1)) if senin > senin_ini else None,
            "sesudah": tautan(senin + timedelta(weeks=1)) if senin < senin_ini + timedelta(weeks=MINGGU_MAJU) else None,
            "ini": RUTE if senin != senin_ini else None}


def _kirim_halaman(penangan, principal, tersimpan: bool, senin: date, hari_ini: date) -> None:
    keadaan = _keadaan(principal.id_akun, hari_ini)
    token = None if keadaan["tidak_terbaca"] else _buat_token(principal, penangan)
    tampilan = {**keadaan, "token": token, "tersimpan": tersimpan, "opsi_mulai": aturan.senin_berlaku(hari_ini),
                "mulai_terpilih": keadaan["menunggu_mulai"]}
    izin, izin_galat = guru_izin_http.izin_aman(penangan, principal)
    pekan = guru_izin_http.pekan_aman(principal.id_akun, senin)
    nav = _nav(senin, kapasitas.senin_dari(hari_ini))
    import guru_panel_http
    if guru_panel_http.aktif():
        import guru_ketersediaan_v2 as kv2
        import guru_v2_pages
        bagian = {"pekan": kv2.bagian_pekan(pekan, senin, nav), "izin": kv2.bagian_izin(izin),
                  "pengajuan": kv2.bagian_pengajuan(izin, keadaan["usulan"], izin_galat)}
        gerbang = guru_panel_http._gerbang(principal)
        gerbang["lembaga"] = guru_panel_http._pemilik_lembaga(principal)
        cat, periksa = guru_panel_http._lencana(principal, gerbang)
        penangan._kirim_privat(guru_v2_pages.ketersediaan(
            tampilan, bagian, menu=guru_panel_http.item_menu(gerbang, catatan=cat, periksa=periksa),
            nama_guru=guru_panel_http._nama_guru(principal), wa=guru_panel_http._wa_guru(principal) or ""))
        return
    bagian = {
        "gaya": ketersediaan.GAYA,
        "pekan": ketersediaan.bagian_pekan(pekan, senin, nav),
        "izin": ketersediaan.bagian_izin(izin),
        "pengajuan": ketersediaan.bagian_pengajuan(izin, keadaan["usulan"], izin_galat),
    }
    penangan._kirim_privat(halaman.halaman_tetap(jadwal_http._ident(principal), tampilan, bagian,
                                                 guru_panel_http.menu_halaman(halaman.RUTE, principal)))


# --- baca form (POST) -------------------------------------------------------------------------

def _baca_formulir(penangan) -> Optional[dict]:
    """Form urlencoded dengan kunci tunggal; field kosong dipertahankan. None bila tidak sah."""
    tubuh = penangan._baca_tubuh(BATAS_FORM)
    if tubuh is None or penangan.headers.get_content_type() != "application/x-www-form-urlencoded":
        return None
    try:
        pasangan = urllib.parse.parse_qs(
            tubuh.decode("utf-8", "strict"), keep_blank_values=True,
            strict_parsing=bool(tubuh), max_num_fields=BATAS_KOLOM,
        )
    except (UnicodeDecodeError, ValueError):
        return None
    if any(len(nilai) != 1 for nilai in pasangan.values()):
        return None
    return {kunci: nilai[0] for kunci, nilai in pasangan.items()}


def _tanpa_token(formulir: dict) -> dict:
    return {nama: nilai for nama, nilai in formulir.items() if nama not in (KUNCI_TOKEN, KUNCI_MULAI)}


def _mulai(penangan, formulir: dict) -> Optional[str]:
    """Tanggal mulai sah (Senin pilihan `senin_berlaku` hari ini WIB) sebagai teks; selain itu 400 dan None."""
    try:
        return aturan.periksa_mulai(formulir.get(KUNCI_MULAI), kb.hari_ini()).isoformat()
    except ValueError:
        _kirim_tolak(penangan, 400, JUDUL_TOLAK, TEKS_MULAI)
        return None


def _teks_blok(penangan, formulir: dict) -> Optional[str]:
    """Teks kanonik dari 28 field formulir. Isian tak sah dibalas 400 generik tanpa gema; None setelah dibalas."""
    try:
        return aturan.kanonik(aturan.blok_dari_form(formulir))
    except ValueError:
        _kirim_tolak(penangan, 400, JUDUL_TOLAK, TEKS_FORM_TIDAK_SAH)
        return None


# --- balasan ----------------------------------------------------------------------------------

def _kirim_tolak(penangan, kode: int, judul: str, teks: str) -> None:
    isi = halaman_pesan(judul, f"<h1>{html.escape(judul)}</h1><p>{html.escape(teks)}</p>")
    penangan._kirim_privat(isi, kode)


def _kirim_galat_laju(penangan, galat: GalatForm) -> None:
    if galat.status == 429:
        _kirim_tolak(penangan, 429, JUDUL_TOLAK, TEKS_LAJU)
    else:
        penangan._tolak_isian(galat.status)


def _kirim_galat_simpan(penangan, galat: dasar.GalatTetap) -> None:
    if galat.kind == dasar.KIND_BATAS:
        _kirim_tolak(penangan, 409, JUDUL_TOLAK, TEKS_BATAS)
        return
    _log.warning("usulan jadwal tetap gagal disimpan: %s", galat.kind)
    _kirim_tolak(penangan, 503, JUDUL_TOLAK, TEKS_GALAT_SIMPAN)


# --- POST -------------------------------------------------------------------------------------

def _simpan(penangan, principal, teks_blok: str, mulai: str, kini: str) -> None:
    try:
        dasar.usul(guru_akun=principal.id_akun, blok=teks_blok, dibuat=kini, mulai=mulai)
    except dasar.GalatTetap as galat:
        _kirim_galat_simpan(penangan, galat)
        return
    lembaga_http._alihkan(penangan, f"{RUTE}?pesan={PESAN_TERSIMPAN}")


def _proses_post(penangan, principal, kini: str) -> None:
    try:
        _batasi_laju(penangan, principal.pengguna)
    except GalatForm as galat:
        _kirim_galat_laju(penangan, galat)
        return
    formulir = _baca_formulir(penangan)
    if formulir is None:
        penangan._tolak_isian()
        return
    if not _token_sah(principal, penangan, formulir.get(KUNCI_TOKEN)):
        penangan._tolak_isian(403)
        return
    mulai = _mulai(penangan, formulir)
    if mulai is None:
        return
    teks_blok = _teks_blok(penangan, _tanpa_token(formulir))
    if teks_blok is None:
        return
    _simpan(penangan, principal, teks_blok, mulai, kini)


# --- dispatcher -------------------------------------------------------------------------------

def tangani_get(penangan, jalur: str) -> bool:
    """GET `/guru/jadwal-tetap`. False untuk jalur lain."""
    if jalur != RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not aturan.guru_jadwal_tetap_aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    hari_ini = kb.hari_ini()
    kueri = _kueri(penangan, hari_ini)
    if kueri is None:
        lembaga_http._tidak_ada(penangan)
        return True
    _kirim_halaman(penangan, principal, kueri[0], kueri[1], hari_ini)
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/guru/jadwal-tetap`. Dipanggil setelah palang sandi dan guard asal dispatcher."""
    if jalur != RUTE:
        return False
    principal = jadwal_http._principal_guru(penangan)
    if principal is None or not aturan.guru_jadwal_tetap_aktif():
        lembaga_http._tidak_ada(penangan)
        return True
    _proses_post(penangan, principal, jadwal_http._kini())
    return True

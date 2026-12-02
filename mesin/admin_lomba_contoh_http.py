"""Rute admin Unggah contoh soal Lomba (P7g-2): unggah, hapus, dan unduh berkas privat.

Gerbang tiap rute: sakelar `lomba_unggah_aktif` hidup DAN pengelola. Selain itu 404 identik (`h._tidak_ada`) tanpa
membaca body, tanpa menyentuh folder, dan tanpa membuat DB. Basic boleh unduh (baca), tidak boleh tulis (403).
Urutan POST unggah; tiap langkah yang gagal berhenti tanpa tulis, dan satu finally membersihkan semua sementara:
1 gerbang; 2 sesi berkuki dan asal sama (403); 3 Content-Type multipart dengan boundary (400);
4 Transfer-Encoding (400), Content-Length tunggal 1..batas (413), keduanya tanpa membaca body;
5 semafor tidak-blok (503); 6 folder dan sapu sementara; 7 body ke sementara (terpotong 400);
8 urai, token (403), isian (400); 9 salin dan validasi tiap berkas (400); 10 sidik ganda (409);
11 resmikan semua dan simpan satu transaksi (galat DB 503, berkas akhir dihapus); 12 PRG 303.
"""
from __future__ import annotations

import logging
import os
import re
import sqlite3
from pathlib import Path
from typing import Callable, List, Optional, Tuple

import admin_http as h
import admin_lomba_contoh_pages as pages
import admin_security
import contest_bank as BANK
import form_token
import lomba_contoh_bentuk as B
import lomba_contoh_berkas as berkas
import lomba_contoh_dasar as dasar
import lomba_contoh_unggah as unggah
import pengaturan_les
import time

_log = logging.getLogger(__name__)

KUNCI_SAKELAR = "lomba_unggah_aktif"
DOMAIN_TOKEN = b"admin-lomba-contoh-v1:"
AKSI_UNGGAH = "unggah"
KELAS_SAH = frozenset(pages.KELAS)
MAKS_SUMBER = 80
MAKS_FIELD_HAPUS = 4
MAKS_PANJANG_CL = 12
UMUR_SAPU_DETIK = 24 * 60 * 60
RUTE_TAB = "/admin/lomba?tab=bank"
POLA_JALUR_BERKAS = re.compile(r"/admin/lomba/contoh/([0-9a-f]{32})/(unduh|hapus)")
COPY_TOKEN = "Form kedaluwarsa atau tidak sah. Muat ulang halaman, lalu coba lagi."
COPY_SESI = "Masuk melalui formulir untuk tindakan ini."
COPY_LINTAS = "Permintaan lintas situs ditolak."
COPY_FORMAT = "Format unggahan tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang tersimpan."
COPY_UKURAN = "Ukuran unggahan melewati batas. Tidak ada yang tersimpan."
COPY_TERPUTUS = "Unggahan terputus atau terlalu lama. Coba lagi dengan berkas yang sama."
COPY_BERKAS = "Berkas harus PDF, JPG, atau PNG, paling besar 20 MB."
COPY_ISIAN = "Isian unggahan tidak sah. Muat ulang halaman, lalu coba lagi. Tidak ada yang tersimpan."
COPY_SHA = "Berkas ini sudah pernah diunggah."
COPY_SIBUK = "Unggahan lain sedang diproses. Coba lagi sebentar."
COPY_LAYANAN = "Unggahan belum bisa diproses sekarang. Coba lagi sebentar. Tidak ada yang diubah."


class _Tolak(Exception):
    """Galat yang sudah punya kode dan pesan ramah untuk klien."""

    def __init__(self, kode: int, pesan: str):
        super().__init__(pesan)
        self.kode = kode
        self.pesan = pesan


class _TidakAda(Exception):
    """Gerbang, id, atau berkas tidak dikenal: 404 identik."""


def _sakelar_hidup() -> bool:
    try:
        return pengaturan_les.nilai(KUNCI_SAKELAR) is True
    except (sqlite3.Error, OSError, ValueError, KeyError):
        _log.warning("sakelar unggah contoh lomba tidak terbaca; dianggap mati")
        return False


def _gerbang(penangan):
    """Principal pengelola bila sakelar hidup; None = 404 identik. Tidak pernah membaca body."""
    if not _sakelar_hidup():
        return None
    return h._principal_admin(penangan)


def _aksi_hapus(berkas_id: str) -> str:
    return "hapus:" + berkas_id


def _token(principal, sesi: str, aksi: str) -> str:
    return form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=aksi)


def _pastikan_token(principal, sesi: str, token, aksi: str) -> None:
    if not form_token.token_sah(principal, sesi, token, domain=DOMAIN_TOKEN, aksi=aksi):
        raise _Tolak(403, COPY_TOKEN)


def _sesi(penangan, principal) -> str:
    """Sesi berkuki untuk tulis; Basic = 403 tanpa efek."""
    try:
        return h._wajib_cookie(penangan, principal)
    except PermissionError:
        raise _Tolak(403, COPY_SESI) from None


def _pastikan_asal(penangan) -> None:
    try:
        admin_security._asal_sama(penangan.headers)
    except PermissionError:
        raise _Tolak(403, COPY_LINTAS) from None


def _boundary(penangan) -> str:
    headers = penangan.headers
    if len(headers.get_all("Content-Type", [])) != 1:
        raise _Tolak(400, COPY_FORMAT)
    boundary = unggah.boundary_dari(headers.get("Content-Type"))
    if boundary is None:
        raise _Tolak(400, COPY_FORMAT)
    return boundary


def _panjang_tubuh(penangan) -> int:
    """Content-Length tepat satu dan 1..batas; Transfer-Encoding ditolak. Tanpa membaca body."""
    headers = penangan.headers
    if headers.get("Transfer-Encoding"):
        raise _Tolak(400, COPY_FORMAT)
    nilai = headers.get_all("Content-Length", [])
    if len(nilai) != 1:
        raise _Tolak(413, COPY_UKURAN)
    teks = nilai[0].strip()
    if not teks.isascii() or not teks.isdigit() or len(teks) > MAKS_PANJANG_CL:
        raise _Tolak(413, COPY_UKURAN)
    panjang = int(teks)
    if not 1 <= panjang <= unggah.batas_tubuh():
        raise _Tolak(413, COPY_UKURAN)
    return panjang


def _tulis_tubuh(penangan, panjang: int, folder: Path, sementara: List[Path]) -> Path:
    fd, tubuh = berkas.buat_sementara(folder)
    sementara.append(tubuh)
    try:
        unggah.tulis_tubuh(penangan.rfile, panjang, fd, soket=penangan.connection)
    finally:
        os.close(fd)
    return tubuh


def _periksa_isian(form: unggah.UnggahForm) -> dict:
    sumber = form.sumber.strip()
    if form.kelas not in KELAS_SAH or not BANK.bank_sah(form.bank):
        raise _Tolak(400, COPY_ISIAN)
    if not sumber or len(sumber) > MAKS_SUMBER or not sumber.isprintable():
        raise _Tolak(400, COPY_ISIAN)
    return {"sumber": sumber, "kelas": form.kelas, "bank": form.bank, "format_beda": int(form.format_beda)}


def _salin_semua(mm, form: unggah.UnggahForm, folder: Path, sementara: List[Path]) -> list:
    salinan = []
    for bagian in form.berkas:
        try:
            hasil = unggah.salin_berkas(mm, bagian.awal, bagian.akhir, folder)
        except berkas.BerkasTidakSah:
            raise _Tolak(400, COPY_BERKAS) from None
        sementara.append(hasil.sementara)
        salinan.append((bagian.nama_tampil, hasil))
    return salinan


def _pastikan_sha_unik(salinan: list) -> None:
    sidik = [hasil.sha256 for _nama, hasil in salinan]
    if len(set(sidik)) != len(sidik) or dasar.sha_ada(sidik):
        raise _Tolak(409, COPY_SHA)


def _baris_db(nama: str, nama_tampil: bytes, hasil, isian: dict, oleh: str, kini: int) -> dict:
    return {
        "id": nama, "nama_tampil": unggah.bersihkan_nama_tampil(nama_tampil), "mime": hasil.mime,
        "ukuran": hasil.ukuran, "sha256": hasil.sha256, "sumber": isian["sumber"],
        "kelas_sasaran": isian["kelas"], "bank_tujuan": isian["bank"], "format_beda": isian["format_beda"],
        "diunggah": dasar.iso_dari_detik(kini), "oleh": oleh,
    }


def _simpan(salinan: list, folder: Path, isian: dict, oleh: str, kini: int) -> None:
    """Resmikan semua berkas lalu tulis satu transaksi; galat di tengah menghapus berkas akhir yang sudah jadi."""
    akhir: List[str] = []
    try:
        baris = []
        for nama_tampil, hasil in salinan:
            nama = berkas.resmikan(hasil.sementara, folder)
            akhir.append(nama)
            baris.append(_baris_db(nama, nama_tampil, hasil, isian, oleh, kini))
        dasar.simpan_banyak(baris)
    except BaseException:
        for nama in akhir:
            berkas.hapus(nama, folder)
        raise


def _proses_unggah(penangan, principal, sesi: str, folder: Path, boundary: str, panjang: int,
                   sementara: List[Path]) -> None:
    try:
        tubuh = _tulis_tubuh(penangan, panjang, folder, sementara)
    except unggah.TubuhTerpotong:
        raise _Tolak(400, COPY_TERPUTUS) from None
    with unggah.mmap_baca(tubuh) as mm:
        form = _urai(mm, boundary)
        _pastikan_token(principal, sesi, form.token, AKSI_UNGGAH)
        isian = _periksa_isian(form)
        salinan = _salin_semua(mm, form, folder, sementara)
    _pastikan_sha_unik(salinan)
    try:
        _simpan(salinan, folder, isian, principal.pengguna, int(time.time()))
    except dasar.SudahAda:
        raise _Tolak(409, COPY_SHA) from None


def _urai(mm, boundary: str) -> unggah.UnggahForm:
    try:
        return unggah.urai(mm, boundary)
    except unggah.UnggahTidakSah:
        raise _Tolak(400, COPY_FORMAT) from None


def _unggah(penangan, principal) -> None:
    sesi = _sesi(penangan, principal)
    _pastikan_asal(penangan)
    boundary = _boundary(penangan)
    panjang = _panjang_tubuh(penangan)
    if not unggah.kunci_tidak_blok():
        raise _Tolak(503, COPY_SIBUK)
    sementara: List[Path] = []
    try:
        folder = berkas.pastikan_folder()
        berkas.sapu_sementara(folder, UMUR_SAPU_DETIK)
        _proses_unggah(penangan, principal, sesi, folder, boundary, panjang, sementara)
    finally:
        for jalur in sementara:
            jalur.unlink(missing_ok=True)
        unggah.lepas_kunci()
    h._redirect(penangan, RUTE_TAB + "&hasil=unggah")


def _hapus(penangan, principal, berkas_id: str) -> None:
    sesi = _sesi(penangan, principal)
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD_HAPUS)
    _pastikan_token(principal, sesi, data.get("token"), _aksi_hapus(berkas_id))
    if dasar.ambil(berkas_id) is None:
        raise _TidakAda()
    folder = berkas.pastikan_folder()
    berkas.hapus(berkas_id, folder)
    dasar.tandai_hapus(berkas_id, principal.pengguna, "admin", int(time.time()))
    h._redirect(penangan, RUTE_TAB + "&hasil=hapus")


def _kirim_berkas(penangan, baris: dict, arsip) -> None:
    penangan.send_response(200)
    penangan.send_header("Content-Type", baris["mime"])
    penangan.send_header("Content-Length", str(baris["ukuran"]))
    penangan.send_header("Content-Disposition", 'attachment; filename="contoh-%s.%s"' % (
        baris["id"][:8], berkas.EKSTENSI[baris["mime"]]))
    penangan.send_header("X-Content-Type-Options", "nosniff")
    penangan.send_header("Cache-Control", "no-store, private")
    penangan.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
    penangan.send_header("Cross-Origin-Resource-Policy", "same-origin")
    penangan.send_header("Referrer-Policy", "no-referrer")
    penangan.end_headers()
    try:
        while True:
            potongan = arsip.read(B.POTONGAN_BACA)
            if not potongan:
                break
            penangan.wfile.write(potongan)
    except OSError:
        # Header sudah terkirim: jangan tulis halaman galat ke aliran yang sama. Klien putus/baca gagal = log saja.
        _log.warning("unduh contoh lomba terhenti setelah header terkirim")


def _unduh(penangan, berkas_id: str) -> None:
    baris = dasar.ambil(berkas_id)
    if baris is None:
        raise _TidakAda()
    try:
        arsip = berkas.buka_baca(berkas_id)
    except FileNotFoundError:
        raise _TidakAda() from None
    with arsip:
        _kirim_berkas(penangan, baris, arsip)


def _pecah(jalur: str, akhiran: str) -> Optional[str]:
    cocok = POLA_JALUR_BERKAS.fullmatch(jalur)
    if cocok is None or cocok.group(2) != akhiran:
        return None
    return cocok.group(1)


def _jalankan(penangan, principal, aksi: Callable[[], None]) -> None:
    try:
        aksi()
    except _Tolak as galat:
        h._galat(penangan, galat.kode, galat.pesan)
    except _TidakAda:
        h._tidak_ada(penangan)
    except PermissionError:
        h._galat(penangan, 403, COPY_TOKEN)
    except ValueError:
        h._galat(penangan, 400, COPY_ISIAN)
    except (sqlite3.Error, OSError, berkas.BerkasContohError):
        _log.warning("unggah contoh lomba gagal diproses")
        h._galat(penangan, 503, COPY_LAYANAN)


def tangani_get(penangan, jalur: str) -> bool:
    """GET unduh berkas. False untuk jalur di luar rute ini; gerbang tertutup = 404 identik."""
    berkas_id = _pecah(jalur, "unduh")
    if berkas_id is None:
        return False
    principal = _gerbang(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _jalankan(penangan, principal, lambda: _unduh(penangan, berkas_id))
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """POST unggah (`/unggah`) dan hapus (`/<id>/hapus`). False untuk jalur di luar rute ini."""
    if jalur == pages.RUTE_UNGGAH:
        aksi = _unggah
    else:
        berkas_id = _pecah(jalur, "hapus")
        if berkas_id is None:
            return False

        def aksi(penangan, principal):
            return _hapus(penangan, principal, berkas_id)
    principal = _gerbang(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _jalankan(penangan, principal, lambda: aksi(penangan, principal))
    return True


def tambahan_bank(penangan, principal, hasil: Optional[str]) -> str:
    """Kartu unggah dan tabel berkas untuk tab Bank soal; kosong bila sakelar mati (tanpa menyentuh folder/DB)."""
    if not _sakelar_hidup():
        return ""
    token_unggah, token_hapus = _tokens(penangan, principal)
    try:
        daftar = dasar.daftar()
    except (sqlite3.Error, OSError):
        _log.warning("daftar contoh lomba tidak terbaca; tab Bank soal tanpa tabel berkas")
        daftar = None
    return pages.bagian_unggah(daftar, token_unggah, token_hapus, hasil)


def _tokens(penangan, principal) -> Tuple[Optional[str], Optional[Callable[[str], str]]]:
    if principal.metode != "cookie":
        return None, None
    sesi = h._wajib_cookie(penangan, principal)
    return _token(principal, sesi, AKSI_UNGGAH), (lambda berkas_id: _token(principal, sesi, _aksi_hapus(berkas_id)))

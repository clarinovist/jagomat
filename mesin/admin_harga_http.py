"""Rute admin Harga & rekening (/admin/harga): GET tampilan dan POST ubah harga Private serta Mini Class.

Non-admin = 404 identik rute tak dikenal sebelum DB dibaca. POST memakai pola uang admin
(`aksi.terima_form` -> `h._token_final`: CSRF, tinjauan terikat aksi dan sesi, sandi ulang). Produk hanya dari
tinjauan (field `kode` di form harus sama). Nilai harga di-parse ketat, divalidasi di handler (termasuk penjaga
selisih besar yang butuh centang `yakin=1`), lalu `harga.ubah_harga` memvalidasi ulang di dalam transaksi (harga lama
berbeda = 409). Sukses = PRG ke `/admin/harga?hasil=tersimpan`. Harga Latihan Harian diedit di halaman ini tetapi
POST-nya ke handler Pengaturan les yang lama (`/admin/kelas/pengaturan-les`), jadi GET ikut membentuk tokennya; sukses tetap kembali ke halaman ini (tinjauan `halaman`=harga).
Skema belum dipasang = 409, rusak = 503, tanpa path atau detail internal.
"""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from typing import Mapping, Optional, Tuple

import admin_harga_baca as baca
import admin_harga_pages as ui
import admin_http as h
import admin_pesanan_aksi as aksi
import admin_rekening_http as rekening_http
import admin_security
import admin_store
import harga
import harga_aturan as a
import harga_validasi as hv
import nama_akun
import pengaturan_les_admin_http as pengaturan
import schema_harga

SECTION = "harga"  # butir "Harga & rekening" di grup Pembayaran
FORM_HARGA = frozenset({ui.FIELD_KODE, ui.FIELD_HARGA})
BATAS_RASIO = 2  # harga baru di luar [lama / 2, lama * 2] butuh konfirmasi eksplisit (jaga salah ketik)
POLA_HARGA = re.compile(ui.pola_isian_harga())
KUNCI_QUERY = frozenset({"hasil"})
Token = Tuple[str, str]


class _PesanTolak(ValueError):
    """Isian atau perintah ditolak; pesannya berbahasa Indonesia dan di-escape saat ditampilkan."""


class _SelisihBesar(_PesanTolak):
    """Harga baru melewati BATAS_RASIO tanpa centang `yakin`; halaman dibuka lagi dengan form produk `kode`."""

    def __init__(self, kode: str) -> None:
        super().__init__(ui.COPY_SELISIH_BESAR)
        self.kode = kode


class _BelumDipasang(Exception):
    """Skema harga_* belum dipasang: 409, tidak ada yang ditulis."""


class _SkemaRusak(Exception):
    """Skema harga_* ada tetapi rusak: 503 tanpa detail."""


def _sekarang() -> str:
    return datetime.now(timezone.utc).strftime(harga.FORMAT_WAKTU)


def _principal_pengelola(penangan):
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
    return principal


def _kirim_halaman(penangan, principal, isi: str, kode: int = 200) -> None:
    h._kirim_privat(
        penangan,
        h._halaman_admin(principal, SECTION, isi, penangan=penangan, skrip=True,
                         judul=ui.JUDUL, subjudul=ui.SUBJUDUL),
        kode, skrip=True)


def _hasil_query(penangan) -> Optional[str]:
    query = h._query(penangan, diizinkan=KUNCI_QUERY)
    if "hasil" not in query:
        return None
    if query["hasil"] not in ui.KODE_HASIL:
        raise ValueError("hasil tidak sah")
    return query["hasil"]


def _tinjauan(akun, sesi, baris: baca.BarisProduk) -> str:
    # target_revisi membawa harga lama yang ditampilkan (optimistic concurrency), bukan revisi baris.
    return admin_security.buat_tinjauan(
        akun, sesi, ui.AKSI_UBAH, {"target_id": baris.kode, "target_revisi": baris.rupiah})


def _tokens(penangan, principal, tampilan: baca.Tampilan) -> Optional[Mapping[str, Token]]:
    if not tampilan.terpasang or principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    csrf = h._csrf(akun, sesi)
    return {b.kode: (csrf, _tinjauan(akun, sesi, b)) for b in tampilan.produk if b.bisa_diubah}


def _token_harian(penangan, principal, tampilan: baca.Tampilan) -> Optional[Token]:
    """Token form harga Latihan Harian: aksi dan revisi milik handler Pengaturan les (POST-nya ke sana)."""
    isian = tampilan.isian_harian
    if not tampilan.terpasang or isian is None or principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    return (h._csrf(akun, sesi),
            admin_security.buat_tinjauan(akun, sesi, pengaturan.AKSI_SIMPAN,
                                         {"target_id": "pengaturan", "target_revisi": isian.revisi,
                                          "halaman": pengaturan.HALAMAN_HARGA}))


def _isi_halaman(penangan, principal, tampilan: baca.Tampilan, tokens, harian: Optional[Token],
                hasil: Optional[str], *, galat: Optional[str] = None,
                terbuka_untuk: Optional[str] = None) -> str:
    """Isi halaman Harga; kartu rekening memakai form hanya bila sesi cookie dan skema harga terpasang."""
    # Rekening hanya memakai form bila halaman ini memang menampilkan form (skema harga terpasang, sesi cookie).
    peta = nama_akun.peta()
    kartu_rekening = (rekening_http.kartu_harga(penangan, principal, peta_nama=peta) if tokens is not None
                      else rekening_http.bagian_harga_baca(peta_nama=peta))
    return ui.halaman(tampilan, tokens, hasil, harian=harian, rekening=kartu_rekening,
                      galat=galat, terbuka_untuk=terbuka_untuk, peta_nama=peta)


def _get(penangan, principal) -> None:
    try:
        hasil = _hasil_query(penangan)
    except ValueError:
        h._tidak_ada(penangan)
        return
    try:
        tampilan = baca.muat(h._path_admin())
        tokens = _tokens(penangan, principal, tampilan)
        harian = _token_harian(penangan, principal, tampilan)
    except PermissionError:
        h._galat(penangan, 403, ui.COPY_TANPA_SESI)
        return
    except ValueError:
        _kirim_halaman(penangan, principal, ui.galat_skema_rusak(), 503)
        return
    except (admin_store.StoreBelumSiap, sqlite3.Error, OSError):
        _kirim_halaman(penangan, principal, ui.galat_layanan(), 503)
        return
    _kirim_halaman(penangan, principal,
                   _isi_halaman(penangan, principal, tampilan, tokens, harian, hasil))


def _kirim_selisih(penangan, principal, galat: _SelisihBesar) -> None:
    """Galat selisih besar produk: form produk itu dibuka lagi dengan centang `yakin`; harga baru tidak dipantulkan."""
    _kirim_galat_selisih(penangan, principal, str(galat), galat.kode)


def kirim_selisih_harian(penangan, principal, galat: str, medan: str) -> None:
    """Galat selisih besar Latihan Harian (dari handler Pengaturan les): form harian itu dibuka dengan centang, 400."""
    _kirim_galat_selisih(penangan, principal, galat, medan)


def _kirim_galat_selisih(penangan, principal, teks: str, kunci: str) -> None:
    """Halaman Harga dibuka lagi dengan galat `teks` dan form `kunci` terbuka; tidak ada yang ditulis."""
    try:
        tampilan = baca.muat(h._path_admin())
        tokens = _tokens(penangan, principal, tampilan)
        harian = _token_harian(penangan, principal, tampilan)
    except (PermissionError, ValueError, admin_store.StoreBelumSiap, sqlite3.Error, OSError):
        _kirim_halaman(penangan, principal, ui.galat_isian(teks), 400)
        return
    isi = _isi_halaman(penangan, principal, tampilan, tokens, harian, None,
                       galat=teks, terbuka_untuk=kunci)
    _kirim_halaman(penangan, principal, isi, 400)


def tangani_get(penangan, jalur) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = _principal_pengelola(penangan)
    if principal is not None:
        _get(penangan, principal)
    return True


def parse_rupiah(teks) -> int:
    """Digit ASCII saja, tanpa spasi, tanda, desimal, pemisah, atau notasi; batas panjang dari harga_aturan."""
    if type(teks) is not str or POLA_HARGA.fullmatch(teks) is None:
        raise _PesanTolak(ui.COPY_FORMAT)
    return int(teks)


def _perintah(tinjauan, data) -> Tuple[str, int]:
    """(kode, harga lama) dari tinjauan bertanda tangan; field kode di form hanya boleh menyamai tinjauan."""
    meta = tinjauan["data"]
    kode, lama = meta.get("target_id"), meta.get("target_revisi")
    if kode not in a.ALLOW_UBAH or type(lama) is not int:
        raise _PesanTolak("Perintah ubah harga tidak sah. Tidak ada yang diubah.")
    if data.get(ui.FIELD_KODE) != kode:
        raise _PesanTolak("Produk tidak cocok dengan tinjauan. Tidak ada yang diubah.")
    return kode, lama


def _harga_untuk_ubah(path) -> Mapping[str, int]:
    """Harga aktif semua produk; skema belum dipasang = _BelumDipasang, rusak = _SkemaRusak (tanpa detail)."""
    try:
        with admin_store.buka_baca(path) as kon:
            if not schema_harga.validasi(kon):
                raise _BelumDipasang()
            return harga.harga_semua(kon)
    except ValueError:
        raise _SkemaRusak() from None


def _periksa_selisih(kode: str, data, rupiah: int, lama: int) -> None:
    """Selisih besar (lebih dari BATAS_RASIO kali atau kurang dari 1/BATAS_RASIO) butuh konfirmasi admin."""
    konfirmasi = _konfirmasi(data)
    if konfirmasi is not None and konfirmasi != ui.NILAI_KONFIRMASI:
        raise _PesanTolak(ui.COPY_ISIAN)
    besar = a.selisih_besar(lama, rupiah, BATAS_RASIO)
    if besar and konfirmasi is None:
        raise _SelisihBesar(kode)


def _konfirmasi(data) -> Optional[str]:
    """Nilai konfirmasi selisih besar: centang `yakin=1` (form sekarang) atau `konfirmasi_selisih=ya` (form lama)."""
    yakin = data.get(ui.FIELD_YAKIN)
    if yakin is not None and ui.FIELD_KONFIRMASI in data:
        raise _PesanTolak(ui.COPY_ISIAN)
    if yakin is not None:
        if yakin != ui.NILAI_YAKIN:
            raise _PesanTolak(ui.COPY_ISIAN)
        return ui.NILAI_KONFIRMASI
    return data.get(ui.FIELD_KONFIRMASI)


def _validasi_pra(kode: str, rupiah: int, lama: int, aktif: Mapping[str, int]) -> None:
    # Harga sama dengan yang aktif ditolak hanya bila halaman tidak basi; yang basi lewat ke cek konflik (409).
    if rupiah == lama == aktif[kode]:
        raise _PesanTolak(ui.COPY_HARGA_SAMA)
    lain = {p: v for p, v in aktif.items() if p != kode}
    try:
        hv.validasi_harga(kode, rupiah, lain)
    except ValueError as galat:
        raise _PesanTolak(str(galat)) from None


def _ubah(principal, kode: str, rupiah: int, lama: int) -> None:
    try:
        harga.ubah_harga(h._path_admin(), kode, rupiah, lama, principal.id_akun, _sekarang())
    except harga.KonflikHarga:
        raise admin_store.KonflikOperasi("harga aktif berubah") from None
    except harga.HargaBelumTerpasang:
        raise _BelumDipasang() from None
    except ValueError as galat:
        raise _PesanTolak(str(galat)) from None


def _wajib_isian(data) -> None:
    """Isian harus tepat field form harga, ditambah centang konfirmasi bila dikirim (bentuk baru atau lama)."""
    harap = FORM_HARGA
    for nama in (ui.FIELD_YAKIN, ui.FIELD_KONFIRMASI):
        if nama in data:
            harap = harap | {nama}
    aksi.wajib_field(data, harap)


def _simpan(penangan, principal) -> None:
    tinjauan, data = aksi.terima_form(penangan, principal, ui.AKSI_UBAH)
    _wajib_isian(data)
    kode, lama = _perintah(tinjauan, data)
    rupiah = parse_rupiah(data[ui.FIELD_HARGA])
    aktif = _harga_untuk_ubah(h._path_admin())
    _periksa_selisih(kode, data, rupiah, lama)
    _validasi_pra(kode, rupiah, lama, aktif)
    _ubah(principal, kode, rupiah, lama)
    h._redirect(penangan, "%s?hasil=%s" % (ui.RUTE, ui.HASIL_TERSIMPAN))


def _jalankan(penangan, principal) -> None:
    try:
        _simpan(penangan, principal)
    except _SelisihBesar as galat:
        _kirim_selisih(penangan, principal, galat)
    except _PesanTolak as galat:
        _kirim_halaman(penangan, principal, ui.galat_isian(str(galat)), 400)
    except _BelumDipasang:
        _kirim_halaman(penangan, principal, ui.galat_belum_dipasang(), 409)
    except _SkemaRusak:
        _kirim_halaman(penangan, principal, ui.galat_skema_rusak(), 503)


def tangani_post(penangan, jalur) -> bool:
    if jalur != ui.RUTE:
        return False
    principal = _principal_pengelola(penangan)
    if principal is not None:
        aksi.jalankan_aman(penangan, lambda: _jalankan(penangan, principal),
                           copy_konflik=ui.COPY_KONFLIK, copy_isian=ui.COPY_ISIAN, copy_layanan=ui.COPY_LAYANAN)
    return True

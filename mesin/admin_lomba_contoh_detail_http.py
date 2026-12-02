"""Rute detail pemetaan contoh soal Lomba (P7g-3b): GET detail, POST pemetaan, kirim, dan putusan.

Gerbang, sesi, asal, token, dan `_jalankan` dipakai bersama dari `admin_lomba_contoh_http` (tidak diduplikasi).
Urutan POST: gerbang (404 identik), sesi berkuki (Basic = 403 tanpa membaca body), baca form dengan asal sama
(lintas situs = 403, bentuk salah = 400), token (403), berkas aktif (404), lalu transaksi di `lomba_contoh_peta`.
Tidak ada tulis sebelum semua langkah lolos. Sukses = PRG 303 ke detail dengan kode hasil.
"""
from __future__ import annotations

import re
import time
from typing import Mapping, Optional, Tuple

import admin_http as h
import admin_lomba_contoh_detail_pages as dpages
import admin_lomba_contoh_http as contoh
import admin_lomba_contoh_pages as pages
import admin_lomba_pages as halaman
import admin_security
import contest_bank as BANK
import lomba_contoh_bentuk as B
import lomba_contoh_dasar as dasar
import lomba_contoh_peta as peta

SEKSI = "lomba"
KUNCI_TOKEN = "token"
KUNCI_HASIL = "hasil"
AKSI_PEMETAAN, AKSI_KIRIM, AKSI_PUTUSAN = "pemetaan", "kirim", "putusan"
AKSI_SAH = (AKSI_PEMETAAN, AKSI_KIRIM, AKSI_PUTUSAN)
POLA_RUTE = re.compile(r"/admin/lomba/contoh/([0-9a-f]{32})(?:/(pemetaan|kirim|putusan))?")
POLA_FORM_PUTUSAN = re.compile(r"putusan_([1-9][0-9]{0,2})")
KOLOM_FORM = ("nomor", "ringkas", "topik", "status", "jenis")
BATAS_PEMETAAN = 64 * 1024
MAKS_FIELD_PEMETAAN = 1 + len(KOLOM_FORM) * B.MAKS_BARIS_FORM
BATAS_PUTUSAN = 16 * 1024
MAKS_FIELD_PUTUSAN = B.MAKS_NOMOR_PETA + 4
BATAS_KIRIM = 1024
MAKS_FIELD_KIRIM = 4
COPY_BARIS_SEBAGIAN = "Baris yang diisi wajib punya nomor, ringkasan, dan status. Tidak ada yang tersimpan."
COPY_ISIAN = contoh.COPY_ISIAN


def _pecah(jalur: str) -> Optional[Tuple[str, Optional[str]]]:
    cocok = POLA_RUTE.fullmatch(jalur)
    return None if cocok is None else (cocok.group(1), cocok.group(2))


def _rute(berkas_id: str) -> str:
    return pages.RUTE + "/" + berkas_id


def _aksi(nama: str, berkas_id: str) -> str:
    return "%s:%s" % (nama, berkas_id)


def _kini() -> int:
    return int(time.time())


def tangani_get(penangan, jalur: str) -> bool:
    """GET detail `/admin/lomba/contoh/<id>`. False untuk jalur lain; gerbang tertutup = 404 identik."""
    pecahan = _pecah(jalur)
    if pecahan is None or pecahan[1] is not None:
        return False
    principal = contoh._gerbang(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    contoh._jalankan(penangan, principal, lambda: _tampil(penangan, principal, pecahan[0]))
    return True


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/admin/lomba/contoh/<id>/{pemetaan,kirim,putusan}`. False untuk jalur lain."""
    pecahan = _pecah(jalur)
    if pecahan is None or pecahan[1] is None:
        return False
    principal = contoh._gerbang(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    berkas_id, nama = pecahan
    contoh._jalankan(penangan, principal, lambda: _TULIS[nama](penangan, principal, berkas_id))
    return True


# --- GET -----------------------------------------------------------------------------------------

def _hasil(penangan) -> Optional[str]:
    try:
        kueri = h._query(penangan, diizinkan=frozenset({KUNCI_HASIL}))
    except ValueError:
        raise contoh._TidakAda() from None
    hasil = kueri.get(KUNCI_HASIL)
    if hasil is not None and hasil not in dpages.HASIL_DETAIL:
        raise contoh._TidakAda()
    return hasil


def _berkas_aktif(berkas_id: str) -> dict:
    baris = dasar.ambil(berkas_id)
    if baris is None:
        raise contoh._TidakAda()
    return baris


def _nama_bank(bank_id: str) -> str:
    if bank_id in BANK.BANK_LOMBA:
        return BANK.BANK_LOMBA[bank_id]
    draf = dasar.ambil_draf(bank_id)
    return bank_id if draf is None else draf["nama"]


def _tokens(penangan, principal, berkas_id: str) -> Optional[dict]:
    if principal.metode != "cookie":
        return None
    sesi = h._wajib_cookie(penangan, principal)
    return {nama: contoh._token(principal, sesi, _aksi(nama, berkas_id)) for nama in AKSI_SAH}


def _pilihan_jenis() -> list:
    return [(id_jenis, "%s · %s" % (id_jenis, BANK.LABEL_TOPIK_BANK.get(topik, topik)))
            for id_jenis, topik in peta.katalog_jenis()]


def _tampilkan(penangan, principal, isi: str) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SEKSI, isi, penangan=penangan, skrip=True, judul=halaman.JUDUL, subjudul=halaman.SUBJUDUL),
        200, skrip=True)


def _tampil(penangan, principal, berkas_id: str) -> None:
    hasil = _hasil(penangan)
    berkas = _berkas_aktif(berkas_id)
    isi = dpages.halaman(
        berkas=berkas, peta=peta.peta_berkas(berkas_id), nama_bank=_nama_bank(berkas["bank_tujuan"]),
        tokens=_tokens(penangan, principal, berkas_id), hasil=hasil, jenis=_pilihan_jenis())
    _tampilkan(penangan, principal, isi)


# --- POST ----------------------------------------------------------------------------------------

def _baca_post(penangan, principal, berkas_id: str, aksi: str, *, batas: int, maksimum: int) -> dict:
    """Sesi berkuki, form dengan asal sama, token terikat aksi, lalu berkas harus masih aktif."""
    sesi = contoh._sesi(penangan, principal)
    data = admin_security.baca_form(penangan, batas=batas, maksimum_field=maksimum)
    contoh._pastikan_token(principal, sesi, data.get(KUNCI_TOKEN), _aksi(aksi, berkas_id))
    _berkas_aktif(berkas_id)
    return data


def _pastikan_kunci(data: Mapping, diizinkan: frozenset) -> None:
    if set(data) - diizinkan:
        raise contoh._Tolak(400, COPY_ISIAN)


def _kunci_pemetaan() -> frozenset:
    return frozenset({KUNCI_TOKEN} | {"%s_%d" % (kolom, i) for kolom in KOLOM_FORM for i in range(B.MAKS_BARIS_FORM)})


def _baris(data: Mapping, indeks: int) -> Optional[dict]:
    isi = {kolom: data.get("%s_%d" % (kolom, indeks), "").strip() for kolom in KOLOM_FORM}
    if not any(isi.values()):
        return None
    if not (isi["nomor"] and isi["ringkas"] and isi["status"]):
        raise contoh._Tolak(400, COPY_BARIS_SEBAGIAN)
    if not isi["nomor"].isascii() or not isi["nomor"].isdigit():
        raise contoh._Tolak(400, COPY_ISIAN)
    return {"nomor": int(isi["nomor"]), "ringkas": isi["ringkas"], "topik": isi["topik"],
            "status": isi["status"], "jenis_id": isi["jenis"]}


def baris_dari_form(data: Mapping) -> list:
    """Bentuk baris form saja: kunci dikenal, baris kosong dilewati, baris sebagian = 400. Aturan isi di `peta`."""
    _pastikan_kunci(data, _kunci_pemetaan())
    hasil = (_baris(data, indeks) for indeks in range(B.MAKS_BARIS_FORM))
    return [satu for satu in hasil if satu is not None]


def putusan_dari_form(data: Mapping) -> dict:
    usulan = {}
    for kunci, nilai in data.items():
        if kunci == KUNCI_TOKEN:
            continue
        cocok = POLA_FORM_PUTUSAN.fullmatch(kunci)
        if cocok is None:
            raise contoh._Tolak(400, COPY_ISIAN)
        usulan[int(cocok.group(1))] = nilai
    return usulan


def _tulis_pemetaan(penangan, principal, berkas_id: str) -> None:
    data = _baca_post(penangan, principal, berkas_id, AKSI_PEMETAAN, batas=BATAS_PEMETAAN, maksimum=MAKS_FIELD_PEMETAAN)
    peta.simpan_pemetaan(berkas_id, baris_dari_form(data), principal.pengguna, _kini())
    h._redirect(penangan, _rute(berkas_id) + "?hasil=pemetaan")


def _tulis_kirim(penangan, principal, berkas_id: str) -> None:
    data = _baca_post(penangan, principal, berkas_id, AKSI_KIRIM, batas=BATAS_KIRIM, maksimum=MAKS_FIELD_KIRIM)
    _pastikan_kunci(data, frozenset({KUNCI_TOKEN}))
    peta.kirim(berkas_id, principal.pengguna, _kini())
    h._redirect(penangan, _rute(berkas_id) + "?hasil=kirim")


def _tulis_putusan(penangan, principal, berkas_id: str) -> None:
    data = _baca_post(penangan, principal, berkas_id, AKSI_PUTUSAN, batas=BATAS_PUTUSAN, maksimum=MAKS_FIELD_PUTUSAN)
    peta.simpan_putusan(berkas_id, putusan_dari_form(data), principal.pengguna, _kini())
    h._redirect(penangan, _rute(berkas_id) + "?hasil=putusan")


_TULIS = {AKSI_PEMETAAN: _tulis_pemetaan, AKSI_KIRIM: _tulis_kirim, AKSI_PUTUSAN: _tulis_putusan}

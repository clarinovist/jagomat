"""Rute admin antrean "Pesan WhatsApp" (/admin/kelas/pesan-wa), Fase 3 semi-otomatis (P2).

Gerbang `WA_ANTREAN_AKTIF` mati atau bukan admin = 404 identik. Halaman: momen yang belum ditandai (diturunkan ulang
server tiap muat), tombol "Buka WhatsApp" (wa.me, tab baru, `rel="noopener noreferrer"`), dan form "Tandai terkirim"
(CSRF + tinjauan bertanda tangan, `target_id` = kunci momen; pola `ruang_guru_admin_http`). Server menghitung ulang
antrean saat POST: kunci yang sudah tidak ada di antrean = 404 tanpa tulis. Respons privat (no-store) karena memuat
nomor WhatsApp orang tua dan tautan pribadi /ortu. Kontak tidak pernah dirender di sisi murid/tautan.
"""
from __future__ import annotations

import html
import sqlite3
from typing import List, Mapping

import admin_http as h
import admin_pesanan_aksi as aksi
import admin_pesanan_pages as daftar_ui
import admin_store
import admin_store_core
import admin_verifikasi_pages as vp
import database
import jadwal_admin_http as jah
import jadwal_store
import pesanan_alur as alur
import wa_antrean
import wa_antrean_aturan
import wa_tanda
import wa_templat

RUTE = "/admin/kelas/pesan-wa"
RUTE_TEMPLAT = RUTE + "/templat"
AKSI_TANDAI = "pesan_wa_tandai"
AKSI_TEMPLAT = "pesan_wa_templat"
COPY_TEMPLAT = ("Ubah teks pesan per momen. Wajib memuat {nama} (nama anak) dan {url} (tautan orang tua); {ke} = nomor "
                "pertemuan (catatan les). Perubahan berlaku untuk pesan di antrean berikutnya; riwayat disimpan.")
COPY_ISIAN_TEMPLAT = ("Templat tidak sah: 20-700 karakter, wajib memuat {nama} dan {url}, penanda lain hanya {ke}. "
                      "Tidak ada yang diubah.")
SECTION = "kelas_belajar"
JUDUL = "Pesan WhatsApp"
SUBJUDUL = "Pesan siap kirim untuk orang tua. Buka WhatsApp, kirim, lalu tandai terkirim."
COPY_PETUNJUK = ("Daftar ini disusun otomatis dari pendaftaran, catatan les, tagihan, dan paket selesai "
                 "({hari} hari terakhir, bisa diubah di Pengaturan les). Server tidak mengirim apa pun: pesan baru "
                 "terkirim setelah Anda menekan Kirim di WhatsApp.")
COPY_KOSONG = "Tidak ada pesan yang menunggu."
COPY_TANPA_WA = "Nomor WhatsApp orang tua belum ada."
COPY_TANPA_TAUTAN = "Tautan orang tua belum dibuat. Buat dulu di menu Tautan orang tua."
COPY_KONFLIK = "Pesan ini sudah tidak ada di antrean. Muat ulang halaman."
COPY_LAYANAN = "Antrean pesan belum siap. Coba lagi beberapa saat; tidak ada yang diubah."
_GALAT_LAYANAN = (admin_store_core.StoreBelumSiap, sqlite3.Error, OSError)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def nomor_samar(wa: str) -> str:
    """+62 ••• 1234: halaman hanya menampilkan empat digit terakhir; nomor lengkap hanya di tautan wa.me."""
    return "+62 ••• " + wa[-4:]


def _baris(item: dict, token) -> str:
    if item["wa"] is None:
        aksi_html = f'<span class="admin-meta">{_e(COPY_TANPA_WA)}</span>'
    elif item["tautan_wa"] is None:
        aksi_html = f'<span class="admin-meta">{_e(COPY_TANPA_TAUTAN)}</span>'
    else:
        aksi_html = (f'<a class="admin-tombol" href="{_e(item["tautan_wa"])}" target="_blank" '
                     f'rel="noopener noreferrer">Buka WhatsApp</a>')
    form = ""
    if token is not None:
        form = (f'<form method="post" action="{RUTE}" class="admin-form-pendek">{vp._hidden(token["csrf"], token["tinjauan"])}'
                '<button class="admin-tombol" type="submit">Tandai terkirim</button></form>')
    teks = _e(item["teks"]) if item["teks"] else _e(COPY_TANPA_TAUTAN)
    wa = nomor_samar(item["wa"]) if item["wa"] else "-"
    return (f'<tr><td>{_e(wa_antrean.LABEL[item["momen"]])}<br><span class="admin-meta">{_e(item["waktu"] or "")}</span>'
            f'</td><td>{_e(item["nama"])}<br><span class="admin-meta">{_e(wa)}</span></td>'
            f'<td><p class="admin-meta">{teks}</p></td><td>{aksi_html}{form}</td></tr>')


def _form_templat(momen: str, teks: str, token) -> str:
    if token is None:
        return f'<h3>{_e(wa_antrean.LABEL[momen])}</h3><p class="admin-meta">{_e(teks)}</p>'
    return (f'<form method="post" action="{RUTE_TEMPLAT}" class="admin-form">{vp._hidden(token["csrf"], token["tinjauan"])}'
            f'<label>{_e(wa_antrean.LABEL[momen])}<textarea name="teks" rows="4" maxlength="{wa_templat.PANJANG_MAKS}" '
            f'required>{_e(teks)}</textarea></label><button class="admin-tombol" type="submit">Simpan templat</button></form>')


def bagian_templat(templat: Mapping[str, str], token_templat: Mapping[str, object]) -> str:
    isi = "".join(_form_templat(m, templat[m], token_templat.get(m)) for m in wa_antrean.LABEL)
    return (f'<section class="admin-kartu" id="templat-pesan"><h2>Templat pesan</h2>'
            f'<p class="admin-meta">{_e(COPY_TEMPLAT)}</p>{isi}</section>')


def halaman(daftar: List[dict], token: Mapping[str, object], templat: Mapping[str, str] = None,
            token_templat: Mapping[str, object] = None) -> str:
    baris = "".join(_baris(i, token.get(i["kunci"])) for i in daftar)
    petunjuk = COPY_PETUNJUK.format(hari=wa_antrean.jendela_hari())
    return (f'<section class="admin-kartu"><h2>{_e(JUDUL)}</h2><p class="admin-meta">{_e(petunjuk)}</p></section>'
            + vp._tabel(JUDUL, ("Momen", "Anak", "Pesan", "Kirim"), baris, COPY_KOSONG)
            + bagian_templat(templat or wa_antrean.TEMPLAT, token_templat or {}))


def _kirim(penangan, principal, isi: str, kode: int = 200) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION, isi, penangan=penangan, skrip=True, judul=JUDUL, subjudul=SUBJUDUL), kode, skrip=True)


def _antrean(kini: str) -> List[dict]:
    with database.buka() as kon_belajar:
        try:
            with jadwal_store.buka(admin_store.BAWAAN) as kon_jadwal:
                return wa_antrean.antrean(kon_belajar, kon_jadwal, kini)
        except admin_store_core.StoreBelumSiap:
            return wa_antrean.antrean(kon_belajar, None, kini)


def _get(penangan, principal) -> None:
    if principal.metode != "cookie":
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    try:
        h._query(penangan, diizinkan=frozenset())
    except ValueError:
        return h._tidak_ada(penangan)
    try:
        daftar = _antrean(alur.waktu_sekarang())
        token = {i["kunci"]: jah.bentuk_token(penangan, principal, AKSI_TANDAI, {"target_id": i["kunci"]})
                 for i in daftar}
        with database.buka() as kon:
            templat = wa_templat.berlaku(kon, wa_antrean.TEMPLAT)
        token_templat = {m: jah.bentuk_token(penangan, principal, AKSI_TEMPLAT, {"target_id": m})
                         for m in wa_antrean.LABEL}
    except PermissionError:
        return h._galat(penangan, 403, daftar_ui.COPY_GALAT_FORM)
    except _GALAT_LAYANAN:
        return _kirim(penangan, principal, daftar_ui.halaman_tidak_siap(), 503)
    _kirim(penangan, principal, halaman(daftar, token, templat, token_templat))


def _tandai(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_TANDAI)
    aksi.wajib_field(data, frozenset())
    kunci = tinjauan["data"].get("target_id")
    if not wa_tanda.kunci_sah(kunci):
        raise ValueError("kunci tidak sah")
    kini = alur.waktu_sekarang()
    try:
        item = next((i for i in _antrean(kini) if i["kunci"] == kunci), None)
        if item is None:
            raise LookupError("momen tidak ada di antrean")
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            wa_tanda.tandai(kon, kunci, item["siswa_id"], principal.id_akun, kini)
    except _GALAT_LAYANAN as galat:
        raise OSError("penanda pesan tidak bisa ditulis") from galat
    h._redirect(penangan, RUTE)


def _simpan_templat(penangan, principal) -> None:
    tinjauan, data = jah._terima(penangan, principal, AKSI_TEMPLAT)
    aksi.wajib_field(data, frozenset({"teks"}))
    momen = tinjauan["data"].get("target_id")
    try:
        with database.buka() as kon:
            kon.execute("BEGIN IMMEDIATE")
            wa_templat.simpan(kon, momen, data["teks"], principal.id_akun, alur.waktu_sekarang(),
                              momen_sah=frozenset(wa_antrean.LABEL))
    except _GALAT_LAYANAN as galat:
        raise OSError("templat pesan tidak bisa ditulis") from galat
    h._redirect(penangan, RUTE + "#templat-pesan")


def _principal(penangan):
    """Admin DAN gerbang hidup; selain itu None (pemanggil memberi 404 identik)."""
    if not wa_antrean_aturan.aktif():
        return None
    return h._principal_admin(penangan)


def tangani_get(penangan, jalur) -> bool:
    if jalur != RUTE:
        return False
    principal = _principal(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    _get(penangan, principal)
    return True


def tangani_post(penangan, jalur) -> bool:
    if jalur not in (RUTE, RUTE_TEMPLAT):
        return False
    principal = _principal(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    if jalur == RUTE_TEMPLAT:
        aksi.jalankan_aman(penangan, lambda: _simpan_templat(penangan, principal), copy_konflik=COPY_KONFLIK,
                           copy_isian=COPY_ISIAN_TEMPLAT, copy_layanan=COPY_LAYANAN)
        return True
    aksi.jalankan_aman(penangan, lambda: _tandai(penangan, principal), copy_konflik=COPY_KONFLIK,
                       copy_layanan=COPY_LAYANAN)
    return True

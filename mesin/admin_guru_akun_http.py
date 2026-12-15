"""Rute admin `/admin?section=guru`: daftar Guru les, halaman "Buat akun guru", detail guru bertab, dan tinjauan aksi akun.

Hanya GET dan hanya membaca. Aksi tetap lewat rute POST yang sudah ada: `/admin/akun`, `/admin/lembaga/anggota`,
`/admin/guru/kontak`, `/admin/guru/rekening`, `/admin/kelas/ruang-guru`, `/admin/jadwal/kapasitas?aksi=guru_kelas`,
dan `/admin/guru/nonaktifkan|aktifkan` (token tinjauan, CSRF, sandi ulang admin). Modul ini hanya merender
halaman tinjauan untuk target guru yang tampil di daftar (bukan orang tua alur lama, bukan akun lain).

Daftar hanya berisi guru les (punya lembaga atau daftar sendiri, K1); detail tetap bisa dibuka untuk akun yang
dulu tampil di daftar lama, jadi URL lama tidak menjadi 404 baru.
"""
from __future__ import annotations

import logging
import secrets
import sqlite3

import admin_guru_akun as G
import admin_guru_akun_pages as ui
import admin_guru_baca as B
import admin_guru_penghargaan_http as penghargaan_http
import admin_guru_rumah_pages as rumah
import admin_http as h
import admin_lembaga_pages as lembaga_ui
import nama_akun as nama_akun_mod
import admin_pages
import admin_security
import auth
import database
import guru_buat_tambahan
import guru_honor_dasar as honor_dasar
import guru_jadwal_tetap_aturan as tetap_aturan
import jadwal_admin_http as jah
import lembaga_store
import pesanan_alur as alur
from admin_contracts import AKSI_BUAT_GURU, AKSI_HAPUS_LOGIN

_log = logging.getLogger(__name__)

SECTION = "guru"
AKSI_TINJAU = frozenset(("account_password_reset", "account_session_revoke", AKSI_HAPUS_LOGIN))


def _kirim(penangan, principal, isi: str, *, judul: str = rumah.JUDUL,
           subjudul: str = rumah.SUBJUDUL, aksi_header: str = "", kode: int = 200,
           subjudul_html=None) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SECTION, isi, penangan=penangan, skrip=True, judul=judul, subjudul=subjudul,
        aksi_header=aksi_header, subjudul_html=subjudul_html), kode, skrip=True)


def _kontak_token(penangan, principal, guru: G.GuruRingkas):
    if principal.metode != "cookie":
        return None
    akun = h._akun_principal(principal)
    sesi = h._wajib_cookie(penangan, principal)
    target = h._target_akun(guru.id_akun)
    if akun is None or target is None or target.get("peran") != "guru":
        return None
    tinjauan = admin_security.buat_tinjauan(akun, sesi, "admin_guru_kontak", {
        "target_id": target["id_akun"], "target_revisi": auth.revisi_auth(target),
        "target_peran": "guru", "section": SECTION})
    return h._csrf(akun, sesi), tinjauan


def _sesi_cookie(penangan, principal):
    """(akun admin, token sesi) untuk sesi berkuki; selain itu None (halaman baca-saja)."""
    if principal.metode != "cookie":
        return None, None
    akun = h._akun_principal(principal)
    return akun, h._wajib_cookie(penangan, principal)


def _token(akun, sesi, aksi: str, isi: dict):
    return admin_security.buat_tinjauan(akun, sesi, aksi, isi)


def halaman_buat(penangan, principal, *, isian=None, galat: str = "", kode: int = 200) -> None:
    """Halaman "Buat akun guru": form buat akun guru yang sudah ada + alur CSV yang sudah ada.

    `isian` dan `galat` dipakai saat aksi buat akun ditolak: form dirender ulang dengan token dan CSRF baru.
    """
    akun, sesi = _sesi_cookie(penangan, principal)
    if akun is None:
        return _kirim(penangan, principal, rumah.render_buat(form="", bulk="", boleh_aksi=False),
                      judul=rumah.JUDUL_BUAT, subjudul=rumah.SUBJUDUL_BUAT, kode=kode)
    csrf = h._csrf(akun, sesi)
    token = _token(akun, sesi, AKSI_BUAT_GURU, {
        "target_id": "candidate_" + secrets.token_hex(16), "target_peran": "guru", "section": SECTION})
    form = admin_pages.form_buat_keluarga(
        csrf, token, lembaga=guru_buat_tambahan.daftar_pilihan(), isian=isian, galat=galat, jejak=False)
    token_bulk = _token(akun, sesi, "bulk_teacher_create", {"section": SECTION})
    bulk = admin_pages.render_bulk_awal(csrf, token_bulk)
    _kirim(penangan, principal, rumah.render_buat(form=form, bulk=bulk, boleh_aksi=True),
           judul=rumah.JUDUL_BUAT, subjudul=rumah.SUBJUDUL_BUAT, kode=kode)


def _token_ruang(penangan, principal, guru: G.GuruRingkas):
    token = jah.bentuk_token(penangan, principal, "ruang_guru_ubah", {"target_id": guru.id_akun})
    return None if token is None else (token["csrf"], token["tinjauan"])


def _token_kelas(penangan, principal, guru: G.GuruRingkas):
    if not tetap_aturan.guru_jadwal_tetap_aktif():
        return None
    token = jah.bentuk_token(penangan, principal, "guru_kelas", {"target_id": guru.id_akun, "halaman": "guru"})
    return None if token is None else (token["csrf"], token["tinjauan"])


def _token_rekening(penangan, principal, guru: G.GuruRingkas):
    if not honor_dasar.aktif():
        return None
    akun, sesi = _sesi_cookie(penangan, principal)
    if akun is None:
        return None
    return h._csrf(akun, sesi), _token(akun, sesi, "honor_rekening", {"target_id": guru.id_akun})


def _lembaga_calon(penangan, principal, kon, guru: G.GuruRingkas):
    """Lembaga yang belum berisi guru ini, dengan token tambah-anggota yang sudah ada."""
    akun, sesi = _sesi_cookie(penangan, principal)
    if akun is None or guru.nonaktif:
        return ()
    try:
        daftar = lembaga_store.daftar_lembaga(kon)
    except sqlite3.Error:  # galat baca lembaga tidak boleh menjatuhkan detail guru
        return ()
    csrf = h._csrf(akun, sesi)
    hasil = []
    for baris, anggota in daftar:
        if baris["pemilik"] == guru.pengguna or guru.pengguna in anggota:
            continue
        hasil.append((
            int(baris["id"]), baris["nama"], csrf,
            _token(akun, sesi, lembaga_ui.AKSI_TAMBAH,
                   {"target_id": int(baris["id"]), "halaman": "guru", "akun": guru.id_akun}),
        ))
    return tuple(hasil)


def get(penangan, principal, query) -> None:
    """Daftar guru les (filter `status`), halaman buat (`buat`), atau detail satu guru (`id` + `tab`)."""
    akun, mentah = auth.muat_akun(), auth.muat_sandi()
    with database.buka() as kon:
        if query.get("buat"):
            return halaman_buat(penangan, principal)
        if query.get("id"):
            guru = G.satu_guru(kon, akun, mentah, query["id"])
            if guru is None:
                return h._tidak_ada(penangan)
            boleh_aksi = principal.metode == "cookie"
            # Redirect setelah menyimpan rekening honor mendarat di tab Honor supaya form dan pesannya satu layar.
            tab = query.get("tab") or ("honor" if query.get("pesan") == "rekening" else "ringkasan")
            try:
                data = B.baca_detail(
                    kon, guru, akun, mentah, path_admin=h._path_admin(), sekarang=alur.waktu_sekarang())
            except sqlite3.Error as galat:
                _log.warning("Guru: detail tidak terbaca (%s)", type(galat).__name__)
                return _kirim(penangan, principal, rumah.render_galat_detail(), judul=guru.pengguna, kode=503)
            return _kirim(
                penangan, principal,
                rumah.render_detail(
                    data, tab=tab, boleh_aksi=boleh_aksi,
                    kontak_token=_kontak_token(penangan, principal, guru),
                    rekening_token=_token_rekening(penangan, principal, guru),
                    kelas_token=_token_kelas(penangan, principal, guru),
                    ruang_token=_token_ruang(penangan, principal, guru),
                    lembaga=_lembaga_calon(penangan, principal, kon, guru),
                    pesan=query.get("pesan", ""),
                    peta_nama=nama_akun_mod.peta(),
                ),
                judul=guru.pengguna, subjudul=rumah.ringkas_kepala(data),
                subjudul_html=rumah.kepala_sub_html(data),
                aksi_header=rumah.aksi_kepala(data, boleh_aksi=boleh_aksi),
            )
        sekarang = alur.waktu_sekarang()
        try:
            data = B.baca_daftar(
                kon, akun, mentah, path_admin=h._path_admin(), saring=query.get("status", "semua"),
                sekarang=sekarang)
        except sqlite3.Error as galat:
            _log.warning("Guru: daftar tidak terbaca (%s)", type(galat).__name__)
            return _kirim(penangan, principal, rumah.render_galat_daftar(), kode=503)
        penghargaan = penghargaan_http.kondisi_daftar(penangan, principal, kon, data.bintang, sekarang)
    boleh_aksi = principal.metode == "cookie"
    _kirim(penangan, principal,
           rumah.render_daftar(data, boleh_aksi=boleh_aksi, penghargaan=penghargaan, pesan=query.get("pesan", ""),
                               kini=sekarang),
           aksi_header=rumah.aksi_daftar(boleh_aksi=boleh_aksi))


def _kotak_galat_reset(pesan: str) -> str:
    if not pesan:
        return ""
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>Sandi belum direset</h2><p>%s</p></section>'
            % ui.e(pesan))


def tinjau(penangan, principal, aksi: str, id_akun: str, akun_admin, token_sesi, csrf, *,
           galat: str = "", kode: int = 200) -> None:
    """Halaman tinjauan aksi akun untuk guru (`dari=guru`); token baru hanya untuk guru yang tampil di daftar.

    `galat`/`kode` dipakai saat reset sandi ditolak (sandi admin salah, belum verifikasi, sandi baru pendek):
    tinjauan dirender ulang dengan token baru dan form kosong."""
    if aksi not in AKSI_TINJAU:
        return h._tidak_ada(penangan)
    target = h._target_akun(id_akun)
    with database.buka() as kon:
        guru = G.satu_guru(kon, auth.muat_akun(), auth.muat_sandi(), id_akun)
    if guru is None or target is None or target.get("peran") != "guru":
        return h._tidak_ada(penangan)
    if aksi == AKSI_HAPUS_LOGIN and guru.lembaga:
        tindakan = '<section class="admin-kartu admin-catatan"><p>%s</p></section>' % ui.e(ui.COPY_TAHAN_HAPUS % (
            "pemilik" if guru.peran_lembaga == G.PERAN_KOORDINATOR else "anggota", guru.lembaga))
    else:
        token = admin_security.buat_tinjauan(akun_admin, token_sesi, aksi, {
            "target_id": target["id_akun"], "target_revisi": auth.revisi_auth(target),
            "target_peran": "guru", "section": SECTION})
        tindakan = admin_pages.form_tindakan_akun(
            target["pengguna"], "guru", csrf, {aksi: token}, kembali=ui.alamat_guru(guru.id_akun),
            jumlah_siswa=guru.jumlah_siswa, jumlah_sesi=guru.jumlah_sesi)
    _kirim(penangan, principal, ui.render_detail(
        guru, tindakan=_kotak_galat_reset(galat) + tindakan, peta_nama=nama_akun_mod.peta()), kode=kode)

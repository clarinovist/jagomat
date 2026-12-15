"""Sandi sementara anak dari tab Login detail anak (keputusan 8 Des, paket K2, Kritis).

`POST /admin/siswa/sandi-sementara`: sandi dibuat server (`secrets`), tampil sekali di respons ini (no-store), dan
tidak masuk log, URL, Location, atau riwayat (riwayat hanya mencatat "Setel ulang sandi"). Gerbang berurutan, berhenti
di langkah pertama yang gagal, tanpa efek:

1. principal admin (bukan admin -> 404 identik rute tak dikenal);
2. CSRF, tinjauan aksi ini, dan sandi admin (`h._token_final`);
3. centang "pemohon sudah diverifikasi" wajib bernilai "1"; field lain ditolak;
4. ikatan: akun murid aktif anak harus cocok dengan tinjauan (`admin_anak_kontak_http._periksa_ikatan`);
5. layanan admin menyetel sandi lewat jalur reset yang sama dengan halaman tinjau, lalu sandi ditampilkan sekali.

Dipasang dari `admin_anak_kontak_http.tangani_post` (rute POST anak yang sudah terdaftar di `admin_http`).
"""
from __future__ import annotations

import html

import admin_accounts
import admin_akses_dialog
import admin_anak_kontak_http as kontak
import admin_store
import admin_http as h
import admin_security
import admin_service
import admin_pesanan_aksi as aksi
import auth
import database
from admin_contracts import AKSI_RESET_SANDI, PerintahAkun

RUTE = "/admin/siswa/sandi-sementara"
SECTION = "siswa"
AKSI_SANDI_SEMENTARA = "admin_anak_sandi_sementara"
FIELD_VERIFIKASI = "verifikasi"
COPY_BELUM_VERIFIKASI = "Centang dulu bahwa pemohon sudah diverifikasi lewat jalur terpisah."
COPY_KONFLIK = "Data akun anak berubah di tab lain. Muat ulang halaman."
COPY_ISIAN = "Isian tidak sah. Centang verifikasi dan isi sandi admin, lalu coba lagi."
COPY_LAYANAN = "Sandi sementara belum bisa dibuat. Coba lagi sebentar."


def _markup(csrf: str, tinjauan: str) -> str:
    return (
        '<div class="admin-form-pendek"><h3>Buat sandi sementara</h3>'
        '<form method="post" action="%s">'
        '<input type="hidden" name="csrf" value="%s">'
        '<input type="hidden" name="tinjauan" value="%s">'
        '<label><input type="checkbox" name="%s" value="1" required> '
        'Pemohon sudah saya verifikasi lewat jalur terpisah (bukan hanya WhatsApp)</label>'
        '<label>Sandi admin<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Buat sandi sementara</button>'
        '<p class="admin-meta">Sandi dibuat sistem dan tampil sekali di halaman berikutnya. Sampaikan ke orang tua.</p>'
        '</form></div>'
    ) % (RUTE, html.escape(csrf, quote=True), html.escape(tinjauan, quote=True), FIELD_VERIFIKASI)


def form_sandi(kon, akun_admin: dict, sesi: str, csrf: str, siswa_id: int) -> str:
    """Form sandi sementara untuk akun murid aktif anak; kosong bila anak belum punya akun murid."""
    akun_murid = kontak._akun_murid_aktif(kon, siswa_id, auth.muat_akun())
    if akun_murid is None:
        return ""
    tinjauan = admin_security.buat_tinjauan(akun_admin, sesi, AKSI_SANDI_SEMENTARA, {
        "siswa_id": siswa_id, "target_id": akun_murid["id_akun"],
        "target_revisi": auth.revisi_auth(akun_murid), "target_peran": "murid", "section": SECTION,
    })
    return _markup(csrf, tinjauan)


def _pastikan_verifikasi(data: dict) -> None:
    """Centang wajib bernilai "1"; field itu dibuang dari data agar sisa field tetap diperiksa ketat."""
    if data.pop(FIELD_VERIFIKASI, None) != "1":
        raise PermissionError(COPY_BELUM_VERIFIKASI)


def _perintah(akun: dict, tinjauan: dict, token: str) -> PerintahAkun:
    meta = tinjauan["data"]
    return PerintahAkun(
        tinjauan["op"], akun["id_akun"], auth.revisi_auth(akun),
        AKSI_RESET_SANDI, meta["target_id"], int(meta["target_revisi"]), "murid",
        h.token_domain(token),
    )


def _kirim_sandi(penangan, principal, siswa_id: int, alias: str, sandi: str) -> None:
    """Pop-up sekali tampil (15 Des 2026) dengan tombol Salin pesan untuk orang tua."""
    kembali = "/admin?section=siswa&id=%d&tab=login" % siswa_id
    isi = admin_akses_dialog.latar("Sandi sementara %s sudah dibuat." % alias, kembali)
    isi += admin_akses_dialog.render_sandi_sementara(alias, sandi, kembali=kembali)
    h._kirim_akses(principal, penangan, SECTION, isi, judul="Sandi sementara dibuat")


def _proses(penangan, principal) -> None:
    data = admin_security.baca_form(penangan)
    akun, tinjauan, token = h._token_final(penangan, principal, data, AKSI_SANDI_SEMENTARA)
    _pastikan_verifikasi(data)
    if data:
        raise ValueError("Field tidak dikenal.")
    meta = tinjauan["data"]
    siswa_id = int(meta["siswa_id"])
    with database.buka() as kon:
        akun_murid = kontak._akun_murid_aktif(kon, siswa_id, auth.muat_akun())
    kontak._periksa_ikatan(siswa_id, meta, akun_murid)
    sandi = admin_accounts.buat_sandi_awal()
    hasil = h._pastikan_sukses(admin_service.jalankan(
        h._path_admin(), auth.BERKAS_SANDI, _perintah(akun, tinjauan, token),
        sandi_baru=sandi, path_db=database.BAWAAN,
    ))
    if hasil.credential_sekali is None:
        raise admin_store.KonflikOperasi("sandi sementara tidak dibuat")
    target = h._target_akun(meta["target_id"])
    _kirim_sandi(penangan, principal, siswa_id, target["pengguna"] if target else "Akun", hasil.credential_sekali)


def tangani_post(penangan, jalur: str) -> bool:
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    aksi.jalankan_aman(
        penangan,
        lambda: _proses(penangan, principal),
        copy_konflik=COPY_KONFLIK,
        copy_isian=COPY_ISIAN,
        copy_layanan=COPY_LAYANAN,
    )
    return True

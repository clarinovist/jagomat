"""Admin menghapus PIN tirai halaman orang tua (orang tua lupa PIN): `POST /admin/siswa/pin-hapus`.

Plan `docs/plan/2026-12-02-pin-tirai-admin-dan-tautan.md` tahap 1. Pola ringan `tautan_ortu_admin` (token form terikat
aksi + anak, bukan registry `operasi_admin`) ditambah sandi ulang admin (`admin_http._sandi_ulang`, pembatas 5 gagal /
15 menit). Gerbang berurutan, berhenti di langkah pertama yang gagal, semuanya tanpa efek:

1. principal admin (bukan admin -> 404 identik rute tak dikenal);
2. asal sama + bentuk isian (`admin_security.baca_form`);
3. token form domain sendiri, aksi `pin-hapus:<siswa_id>` (403);
4. centang "permintaan dari nomor WhatsApp orang tua yang tercatat" (400);
5. sandi ulang admin (403). Diletakkan SETELAH token dan centang supaya form palsu/basi tidak menghabiskan jatah
   sandi ulang admin;
6. anak ada (404 identik).

Lalu DELETE PIN + satu baris `pin_orang_tua_jejak` dalam SATU transaksi DB utama (`pin_orang_tua_store`), dan
setelah commit `tirai_orang_tua.tutup_siswa` menutup tirai anak itu di semua sesi. Anak tanpa PIN: tanpa jejak.
Hasil: 303 ke tab Orang tua dengan kode pesan tetap (`pesan=pin-dihapus` / `pin-tidak-ada`), tanpa memantulkan isian.
Admin hanya menghapus; PIN baru dipasang orang tua sendiri. PIN tirai bukan batas keamanan data.
"""

from __future__ import annotations

import html
import logging
import sqlite3
import time

import admin_http as h
import admin_security
import database
import form_token
import pin_orang_tua_store as pin_store
import tirai_orang_tua as tirai
import tirai_tautan

_log = logging.getLogger(__name__)
RUTE = "/admin/siswa/pin-hapus"
DOMAIN_TOKEN = b"pin-tirai-admin-form-v1:"
MAKS_FIELD = 5
MAKS_DIGIT_SISWA = 18
KUNCI_SISWA = "siswa_id"
KUNCI_TOKEN = "token"
KUNCI_VERIFIKASI = "verifikasi_wa"
KUNCI_SANDI = "reauth"
PESAN_DIHAPUS = "pin-dihapus"
PESAN_TIDAK_ADA = "pin-tidak-ada"
COPY_TOKEN = "Form kedaluwarsa atau tidak sah. Muat ulang halaman, lalu coba lagi."
COPY_ISIAN = "Isian hapus PIN tirai tidak sah. Centang verifikasi wajib diisi."
COPY_SANDI = "Sandi admin salah atau terlalu banyak percobaan. PIN tidak dihapus."
COPY_LAYANAN = "PIN tirai belum bisa dihapus sekarang. Coba lagi sebentar."
COPY_KONSEKUENSI = ("PIN tirai anak ini dihapus. Halaman orang tua di akun anak langsung terbuka tanpa PIN sampai "
                    "orang tua memasang PIN baru, dan semua tirai yang sedang terbuka ditutup. Tindakan tercatat.")
COPY_VERIFIKASI = "Permintaan datang dari nomor WhatsApp orang tua yang tercatat untuk anak ini."
COPY_KONFIRMASI_JS = "Hapus PIN tirai anak ini? Halaman orang tua terbuka tanpa PIN sampai orang tua memasang PIN baru."
_ISIAN = (ValueError, KeyError, TypeError)


class _TokenTidakSah(Exception):
    pass


class _SandiSalah(Exception):
    pass


def _aksi(siswa_id: int) -> str:
    return f"pin-hapus:{siswa_id}"


def form_hapus(principal, sesi, siswa_id: int) -> str:
    """Lipatan "Hapus PIN tirai...": konsekuensi persis, centang verifikasi, sandi admin, tombol destruktif."""
    token = form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=_aksi(siswa_id))
    return (
        '<details class="admin-lipat-kecil"><summary>Hapus PIN tirai\u2026</summary>'
        f'<form method="post" action="{RUTE}" data-konfirmasi="{html.escape(COPY_KONFIRMASI_JS)}">'
        f'<p class="admin-meta">{html.escape(COPY_KONSEKUENSI)}</p>'
        f'<input type="hidden" name="{KUNCI_SISWA}" value="{siswa_id}">'
        f'<input type="hidden" name="{KUNCI_TOKEN}" value="{html.escape(token)}">'
        f'<label><input type="checkbox" name="{KUNCI_VERIFIKASI}" value="1" required> '
        f'{html.escape(COPY_VERIFIKASI)}</label>'
        f'<label>Sandi admin saat ini<input type="password" name="{KUNCI_SANDI}" required '
        'autocomplete="current-password"></label>'
        '<button class="admin-tombol admin-bahaya" type="submit">Hapus PIN tirai</button></form></details>'
    )


def _siswa_id(nilai) -> int:
    """ID anak kanonis: digit ASCII tanpa angka nol di depan, positif."""
    if type(nilai) is not str or not nilai.isascii() or not nilai.isdigit() or len(nilai) > MAKS_DIGIT_SISWA:
        raise ValueError("ID anak tidak sah.")
    siswa_id = int(nilai)
    if siswa_id < 1 or str(siswa_id) != nilai:
        raise ValueError("ID anak tidak sah.")
    return siswa_id


def _periksa_token(principal, penangan, data: dict, siswa_id: int) -> None:
    token = data.get(KUNCI_TOKEN)
    if type(token) is not str:
        raise _TokenTidakSah()
    sesi = h._wajib_cookie(penangan, principal)
    if not form_token.token_sah(principal, sesi, token, domain=DOMAIN_TOKEN, aksi=_aksi(siswa_id)):
        raise _TokenTidakSah()


def _periksa_sandi(principal, data: dict) -> None:
    try:
        h._sandi_ulang(principal, data)
    except PermissionError:
        raise _SandiSalah() from None


def _hapus(siswa_id: int, oleh: str) -> bool:
    """Transaksi tulis DB utama; LookupError bila anak tidak ada. True bila PIN terhapus."""
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        if kon.execute("SELECT 1 FROM siswa WHERE id = ?", (siswa_id,)).fetchone() is None:
            raise LookupError("anak tidak ada")
        return pin_store.hapus_oleh_admin(kon, siswa_id, oleh, int(time.time()))


def _jalankan(penangan, principal) -> str:
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD)
    siswa_id = _siswa_id(data.get(KUNCI_SISWA))
    _periksa_token(principal, penangan, data, siswa_id)
    if data.get(KUNCI_VERIFIKASI) != "1":
        raise ValueError("verifikasi belum dicentang")
    _periksa_sandi(principal, data)
    terhapus = _hapus(siswa_id, principal.id_akun)
    if terhapus:
        tirai.tutup_siswa(siswa_id)
        tirai_tautan.tutup_siswa(siswa_id)
    kode = PESAN_DIHAPUS if terhapus else PESAN_TIDAK_ADA
    return "/admin?section=siswa&id=%d&tab=orang_tua&pesan=%s" % (siswa_id, kode)


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/admin/siswa/pin-hapus`. False bila jalur bukan milik modul ini."""
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        tujuan = _jalankan(penangan, principal)
    except (_TokenTidakSah, PermissionError):
        h._galat(penangan, 403, COPY_TOKEN)
    except _SandiSalah:
        h._galat(penangan, 403, COPY_SANDI)
    except LookupError:
        h._tidak_ada(penangan)
    except _ISIAN:
        h._galat(penangan, 400, COPY_ISIAN)
    except (sqlite3.Error, OSError) as galat:
        _log.warning("hapus PIN tirai admin gagal: %s", type(galat).__name__)
        h._galat(penangan, 503, COPY_LAYANAN)
    else:
        h._redirect(penangan, tujuan)
    return True

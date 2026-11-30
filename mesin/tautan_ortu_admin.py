"""Pengelola tautan orang tua: `POST /admin/tautan-ortu/putar` (putar = tautan lama mati, tautan baru dibuat).

Hanya admin (`admin_http._principal_admin`). Form wajib membawa token terikat aksi dan anak (`form_token`),
konfirmasi eksplisit, dan lolos CSRF same-origin dari `admin_security.baca_form`. Tautan baru ditampilkan sekali
di respons privat (tanpa cache) untuk diteruskan ke orang tua; token tidak pernah masuk log. Tombol dipasang di
detail siswa `/admin?section=siswa&id=` lewat `kartu_putar`.
"""

from __future__ import annotations

import html
import logging
import sqlite3

import admin_http as h
import admin_security
import brand
import database
import form_token
import tautan_ortu_dasar as dasar
import tautan_ortu_token as tok

_log = logging.getLogger(__name__)
RUTE = "/admin/tautan-ortu/putar"
DOMAIN_TOKEN = b"tautan-ortu-admin-form-v1:"
MAKS_FIELD = 4
MAKS_DIGIT_SISWA = 18
SEKSI = "kelas_belajar"
JUDUL = "Tautan orang tua"
SUBJUDUL = "Tautan pribadi per anak. Putar mematikan tautan lama."
KUNCI_SISWA = "siswa_id"
KUNCI_TOKEN = "token"
KUNCI_KONFIRMASI = "konfirmasi"
COPY_TOKEN = "Form kedaluwarsa atau tidak sah. Muat ulang halaman, lalu coba lagi."
COPY_ISIAN = "Isian tautan orang tua tidak sah."
COPY_LAYANAN = "Tautan orang tua belum bisa dibuat sekarang. Coba lagi sebentar."
COPY_HASIL = "Tautan baru untuk orang tua. Tautan lama sudah tidak bisa dipakai."
COPY_PERINGATAN = ("Jangan muat ulang halaman ini. Memuat ulang mengirim form lagi, memutar tautan, "
                   "dan mencabut tautan yang baru ditampilkan.")
_ISIAN = (ValueError, KeyError, TypeError)
_GALAT_LAYANAN = (tok.KunciTidakAda, sqlite3.Error, OSError)


def _aksi(siswa_id: int) -> str:
    return f"tautan-ortu:putar:{siswa_id}"


def kartu_putar(principal, sesi, siswa_id: int) -> str:
    """Kartu "Tautan orang tua" untuk halaman admin (detail siswa): penjelasan + form putar."""
    return ('<section class="admin-kartu"><h2>Tautan orang tua</h2>'
            '<p class="admin-meta">Satu tautan pribadi per anak. Putar mematikan tautan lama; bagikan tautan baru '
            'hanya ke orang tua anak ini.</p>%s</section>' % form_putar(principal, sesi, siswa_id))


def form_putar(principal, sesi, siswa_id: int) -> str:
    """Formulir putar untuk halaman admin: token form terikat aksi dan anak, konfirmasi wajib."""
    token = form_token.buat_token(principal, sesi, domain=DOMAIN_TOKEN, aksi=_aksi(siswa_id))
    return (
        f'<form method="post" action="{RUTE}">'
        f'<input type="hidden" name="{KUNCI_SISWA}" value="{siswa_id}">'
        f'<input type="hidden" name="{KUNCI_TOKEN}" value="{html.escape(token)}">'
        f'<label><input type="checkbox" name="{KUNCI_KONFIRMASI}" value="1" required> '
        'Tautan lama tidak bisa dipakai lagi.</label>'
        '<button type="submit">Putar tautan</button></form>'
    )


def _siswa_id(nilai) -> int:
    """ID anak kanonis: digit ASCII tanpa angka nol di depan, positif."""
    if type(nilai) is not str or not nilai.isascii() or not nilai.isdigit() or len(nilai) > MAKS_DIGIT_SISWA:
        raise ValueError("ID anak tidak sah.")
    siswa_id = int(nilai)
    if siswa_id < 1 or str(siswa_id) != nilai:
        raise ValueError("ID anak tidak sah.")
    return siswa_id


def _siswa_ada(siswa_id: int) -> bool:
    with database.buka() as kon:
        return kon.execute("SELECT 1 FROM siswa WHERE id = ?", (siswa_id,)).fetchone() is not None


def _periksa_token(principal, penangan, data: dict, siswa_id: int) -> None:
    token = data.get(KUNCI_TOKEN)
    if type(token) is not str:
        raise PermissionError("token tautan orang tua tidak sah")
    sesi = h._wajib_cookie(penangan, principal)
    if not form_token.token_sah(principal, sesi, token, domain=DOMAIN_TOKEN, aksi=_aksi(siswa_id)):
        raise PermissionError("token tautan orang tua tidak sah")


def _isi_hasil(token: str) -> str:
    tautan = f"{brand.URL_SITUS}/ortu/{token}"
    return (f"<p>{html.escape(COPY_HASIL)}</p><p><code>{html.escape(tautan)}</code></p>"
            f"<p>{html.escape(COPY_PERINGATAN)}</p>")


def _jalankan(penangan, principal) -> str:
    data = admin_security.baca_form(penangan, maksimum_field=MAKS_FIELD)
    siswa_id = _siswa_id(data.get(KUNCI_SISWA))
    if data.get(KUNCI_KONFIRMASI) != "1":
        raise ValueError("konfirmasi belum dicentang")
    _periksa_token(principal, penangan, data, siswa_id)
    if not _siswa_ada(siswa_id):
        raise LookupError("anak tidak ada")
    token = dasar.putar_tautan(siswa_id, principal.id_akun)
    return _isi_hasil(token)


def _kirim_hasil(penangan, principal, isi: str) -> None:
    h._kirim_privat(penangan, h._halaman_admin(
        principal, SEKSI, isi, penangan=penangan, judul=JUDUL, subjudul=SUBJUDUL), 200)


def tangani_post(penangan, jalur: str) -> bool:
    """POST `/admin/tautan-ortu/putar`. False bila jalur bukan milik modul ini."""
    if jalur != RUTE:
        return False
    principal = h._principal_admin(penangan)
    if principal is None:
        h._tidak_ada(penangan)
        return True
    try:
        isi = _jalankan(penangan, principal)
    except PermissionError:
        h._galat(penangan, 403, COPY_TOKEN)
    except _ISIAN:
        h._galat(penangan, 400, COPY_ISIAN)
    except LookupError:
        h._tidak_ada(penangan)
    except _GALAT_LAYANAN as galat:
        _log.warning("tautan orang tua admin gagal: %s", type(galat).__name__)
        h._galat(penangan, 503, COPY_LAYANAN)
    else:
        _kirim_hasil(penangan, principal, isi)
    return True

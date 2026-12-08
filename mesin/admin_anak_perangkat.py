"""Perangkat aktif anak untuk tab Login detail (mockup anakD, keputusan 8 Des 2026).

Baca-saja dari berkas sesi yang sudah ada. Yang keluar hanya jumlah sesi aktif dan waktu masuk terakhir; token sesi,
hash, dan kunci tidak pernah masuk ke nilai kembalian maupun HTML. Sesi dihitung milik akun bila `id_akun` dan
`revisi_auth` sama dengan akun saat ini (jalur autentikasi yang sama); sesi lama tanpa `id_akun` tidak dihitung.
Sesi tidak diperpanjang setelah dibuat, jadi waktu masuk = kedaluarsa - TTL.

Juga memuat formulir "Keluarkan perangkat": POST `/admin/akun` yang sama dengan halaman tinjau. Sandi admin dan
konfirmasi tetap diperiksa server; isian di sini hanya tampilannya.
"""
from __future__ import annotations

import html
import time
from dataclasses import dataclass
from typing import Iterable, Mapping, Optional

import auth
import sessions
from admin_contracts import AKSI_CABUT_SESI

ACTION_AKUN = "/admin/akun"
COPY_KELUARKAN = "Keluarkan perangkat"
COPY_SANDI_ADMIN = "Sandi admin saat ini"
COPY_KONFIRMASI = "Saya memahami semua cookie akun ini langsung tidak berlaku."


@dataclass(frozen=True)
class RingkasPerangkat:
    jumlah: int
    masuk_terakhir: Optional[float]  # epoch detik; None bila tidak ada sesi aktif


def _kedaluarsa_milik_akun(entri, akun_id, revisi: int, sekarang: float) -> Optional[float]:
    """Kedaluarsa sesi bila milik akun (id dan revisi cocok) dan belum lewat; selain itu None."""
    if not isinstance(entri, Mapping) or entri.get("id_akun") != akun_id or entri.get("revisi_auth") != revisi:
        return None
    kedaluarsa = entri.get("kedaluarsa")
    if isinstance(kedaluarsa, bool) or not isinstance(kedaluarsa, (int, float)) or kedaluarsa <= sekarang:
        return None
    return float(kedaluarsa)


def ringkas(entri: Iterable, akun: Mapping, sekarang: float, ttl: int) -> RingkasPerangkat:
    """Hitung sesi aktif milik `akun` dari nilai entri sesi; kunci token tidak pernah dibaca."""
    akun_id = akun.get("id_akun")
    revisi = auth.revisi_auth(akun)
    aktif = [k for k in (_kedaluarsa_milik_akun(e, akun_id, revisi, sekarang) for e in entri) if k is not None]
    if not aktif:
        return RingkasPerangkat(0, None)
    return RingkasPerangkat(len(aktif), max(aktif) - ttl)


def baca(akun: Mapping, sekarang: Optional[float] = None) -> RingkasPerangkat:
    """Baca berkas sesi yang ada (berkas rusak = tanpa sesi) lalu hitung untuk `akun`."""
    kini = time.time() if sekarang is None else sekarang
    return ringkas(sessions.muat().values(), akun, kini, sessions.TTL_DETIK)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def form_keluarkan(csrf: str, tinjauan: str) -> str:
    """Tombol Keluarkan perangkat di tab Login: POST cabut sesi yang sama dengan halaman tinjau."""
    return (
        '<form class="admin-form-pendek anak-keluarkan" method="post" action="%s">'
        '<input type="hidden" name="aksi" value="%s">'
        '<input type="hidden" name="csrf" value="%s">'
        '<input type="hidden" name="tinjauan" value="%s">'
        '<label>%s<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<label><input type="checkbox" name="konfirmasi" value="1" required> %s</label>'
        '<button class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" type="submit">%s</button>'
        '</form>'
    ) % (ACTION_AKUN, AKSI_CABUT_SESI, _e(csrf), _e(tinjauan), COPY_SANDI_ADMIN, COPY_KONFIRMASI, COPY_KELUARKAN)

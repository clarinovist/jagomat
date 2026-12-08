"""Jendela sandi admin 15 menit di memori proses, terikat token sesi (FK, 2 Des 2026).

Jendela HANYA dibuka oleh sandi ulang yang berhasil. Isinya tidak ditulis ke berkas atau database:
restart proses membuat semua admin harus mengetik sandi lagi (keputusan Pemilik). Durasi memakai
``time.monotonic()`` supaya pergeseran jam dinding tidak memperpanjang jendela, dan tidak diperbarui
oleh aksi rutin. Kunci berupa sha256(token sesi): token mentah tidak pernah disimpan di sini.

Aksi rutin yang boleh memakai jendela ada di satu daftar putih di bawah. Aksi berat (akun, harga,
sakelar, lembaga, kurikulum, dan sejenisnya) TETAP meminta sandi setiap kali.
"""
from __future__ import annotations

import hashlib
import math
import threading
import time

DURASI_DETIK = 15 * 60  # tetap, tidak sliding

# Keputusan Pemilik: bukti tiga jenis pembayaran + jadwal Private/Mini/penempatan.
AKSI_BUKTI = frozenset((
    "setujui_transfer", "tolak_transfer",            # Peta Kemampuan
    "setujui_langganan", "tolak_langganan",          # Latihan Harian
    "setujui_kelas", "tolak_kelas",                  # Paket Belajar
))
AKSI_JADWAL = frozenset((
    "jadwal_kelompok_buat", "jadwal_kelompok_ubah",
    "jadwal_tempatkan", "jadwal_lepas",
    "jadwal_pertemuan_ubah", "jadwal_pertemuan_batal",
    "jadwal_private_setujui", "jadwal_private_tolak",
    "jadwal_private_pola_setujui", "jadwal_private_pola_tolak",
))
# Catatan: aksi jadwal/penempatan saat ini tidak meminta sandi sama sekali (jalur `jah._terima`), jadi daftar
# ini hanya berlaku bila suatu hari aksi itu lewat `_token_final`. Jangan menambah nama generik (mis. "kunci").
AKSI_DIINGATKAN = AKSI_BUKTI | AKSI_JADWAL

_JENDELA = {}
# Jendela yang sudah lewat, hanya untuk spanduk habis (fungsi habis); tidak pernah memberi akses.
_HABIS = {}
_KUNCI = threading.Lock()


class SandiPerluDiketik(PermissionError):
    """Jendela habis saat form dikirim: aksi tidak dijalankan dan sandi diminta lagi."""

    def __init__(self):
        super().__init__("Sandi perlu diketik lagi.")


def _sekarang() -> float:
    return time.monotonic()


def _kunci(token) -> str | None:
    if not isinstance(token, str) or not token:
        return None
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _admin_sah(principal) -> bool:
    return (
        principal is not None
        and getattr(principal, "peran", None) == "admin"
        and isinstance(getattr(principal, "id_akun", None), str)
        and bool(principal.id_akun)
        and isinstance(getattr(principal, "revisi_auth", None), int)
    )


def _bersihkan(sekarang: float) -> None:
    for kunci, entri in list(_JENDELA.items()):
        if entri["berlaku_sampai"] <= sekarang:
            _JENDELA.pop(kunci, None)
            _HABIS[kunci] = entri
    for kunci, entri in list(_HABIS.items()):
        if entri["berlaku_sampai"] + DURASI_DETIK <= sekarang:
            _HABIS.pop(kunci, None)


def buka(token, principal, sekarang: float | None = None) -> bool:
    """Buka jendela setelah sandi ulang benar; mengembalikan False bila identitas tidak sah."""
    if not _admin_sah(principal):
        return False
    kunci = _kunci(token)
    if kunci is None:
        return False
    saat = _sekarang() if sekarang is None else sekarang
    with _KUNCI:
        _bersihkan(saat)
        _HABIS.pop(kunci, None)
        _JENDELA[kunci] = {
            "id_akun": principal.id_akun,
            "revisi_auth": principal.revisi_auth,
            "berlaku_sampai": saat + DURASI_DETIK,
        }
    return True


def sah(token, principal, sekarang: float | None = None) -> bool:
    """Jendela masih berlaku untuk akun, revisi, dan peran principal ini (tanpa memperpanjang)."""
    if not _admin_sah(principal):
        return False
    kunci = _kunci(token)
    if kunci is None:
        return False
    saat = _sekarang() if sekarang is None else sekarang
    with _KUNCI:
        entri = _JENDELA.get(kunci)
        if entri is None:
            return False
        if entri["berlaku_sampai"] <= saat:
            _bersihkan(saat)
            return False
        return (
            entri["id_akun"] == principal.id_akun
            and entri["revisi_auth"] == principal.revisi_auth
        )


def sisa_detik(token, principal, sekarang: float | None = None) -> int:
    """Sisa jendela dalam detik (pembulatan ke atas); 0 bila tidak sah."""
    saat = _sekarang() if sekarang is None else sekarang
    if not sah(token, principal, saat):
        return 0
    kunci = _kunci(token)
    with _KUNCI:
        entri = _JENDELA.get(kunci)
        return 0 if entri is None else max(1, int(math.ceil(entri["berlaku_sampai"] - saat)))


def habis(token, principal, sekarang: float | None = None) -> bool:
    """True bila jendela sesi ini pernah sah lalu lewat dan belum dibuka lagi (spanduk saja; tidak memberi akses)."""
    if not _admin_sah(principal):
        return False
    kunci = _kunci(token)
    if kunci is None:
        return False
    saat = _sekarang() if sekarang is None else sekarang
    if sah(token, principal, saat):
        return False
    with _KUNCI:
        _bersihkan(saat)
        bekas = _HABIS.get(kunci)
    return bekas is not None and bekas["id_akun"] == principal.id_akun and bekas["revisi_auth"] == principal.revisi_auth


def tutup(token) -> None:
    """Tutup jendela satu token sesi (logout)."""
    kunci = _kunci(token)
    if kunci is None:
        return
    with _KUNCI:
        _JENDELA.pop(kunci, None)
        _HABIS.pop(kunci, None)


def tutup_akun(id_akun: str) -> None:
    """Tutup semua jendela akun (keluar semua perangkat/reset sandi)."""
    if not isinstance(id_akun, str) or not id_akun:
        return
    with _KUNCI:
        for kunci, entri in list(_JENDELA.items()) + list(_HABIS.items()):
            if entri["id_akun"] == id_akun:
                _JENDELA.pop(kunci, None)
                _HABIS.pop(kunci, None)

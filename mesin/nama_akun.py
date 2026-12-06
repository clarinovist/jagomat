"""Nama login untuk id akun yang tampil di panel admin (kolom Oleh/Pelaku/Akun): baca-saja, tanpa kontak/sandi.

Id akun (`akun_` + 32 hex) tidak bermakna bagi pengelola. Modul ini menggantinya dengan nama login dari sandi.json:

- id sah yang ada di peta -> nama login;
- id sah yang tak ada di peta (akun dihapus/tombstone) -> "Akun terhapus (akun_xxxxxxxx)";
- nilai lain (nama lama, "Tidak tercatat", "admin") -> apa adanya.

sandi.json tak terbaca = peta kosong (halaman tetap tampil dengan id singkat), bukan galat: nama hanya kosmetik.
"""
from __future__ import annotations

import html
import logging
from typing import Mapping, Optional

import auth

_log = logging.getLogger(__name__)

PANJANG_ID_SINGKAT = 13  # 'akun_' + 8 hex, sama dengan _PANJANG_AKUN_SINGKAT di pesanan_admin*
COPY_AKUN_TERHAPUS = "Akun terhapus (%s)"
AWALAN_TOMBSTONE = "keluarga_dihapus_"  # sama dengan guru_status.AWALAN_TOMBSTONE (guru_status tak diimpor: cegah siklus)


def peta() -> dict:
    """id_akun -> nama login untuk semua peran; tombstone hapus keluarga dilewati. Galat baca = {}."""
    try:
        akun_semua = auth.muat_akun()
    except Exception as galat:  # noqa: BLE001  baca-saja: nama hanya kosmetik, halaman tetap harus tampil
        _log.warning("nama akun tidak terbaca: %s", type(galat).__name__)
        return {}
    return {
        akun["id_akun"]: str(akun.get("pengguna", ""))
        for akun in akun_semua
        if akun.get("id_akun") and str(akun.get("pengguna", "")).strip()
        and not str(akun.get("pengguna", "")).startswith(AWALAN_TOMBSTONE)
    }


def nama(nilai, peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Teks tampil untuk satu pelaku/akun. `peta_nama` None = baca peta sekarang (satu kali per panggilan)."""
    teks = str(nilai or "")
    if not auth.id_akun_sah(teks):
        return teks
    sumber = peta() if peta_nama is None else peta_nama
    hasil = sumber.get(teks)
    return hasil if hasil else COPY_AKUN_TERHAPUS % teks[:PANJANG_ID_SINGKAT]


def nama_html(nilai, peta_nama: Optional[Mapping[str, str]] = None, kosong: str = "—") -> str:
    """`nama` yang sudah di-escape; nilai kosong = `kosong`."""
    teks = nama(nilai, peta_nama)
    return html.escape(teks) if teks else html.escape(kosong)

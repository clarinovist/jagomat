"""Nama login untuk id akun yang tampil di panel admin (kolom Oleh/Pelaku/Akun): baca-saja, tanpa kontak/sandi.

Id akun (`akun_` + 32 hex) tidak bermakna bagi pengelola. Modul ini menggantinya dengan nama login dari sandi.json:

- id sah yang ada di peta -> nama login;
- id sah yang tak ada di peta (akun dihapus/tombstone) -> "Akun terhapus (akun_xxxxxxxx)";
- nilai lain (nama lama, "Tidak tercatat", "admin") -> apa adanya.

sandi.json tak terbaca = peta kosong (halaman tetap tampil dengan id singkat), bukan galat: nama hanya kosmetik.

Akun murid internal (`anak_<24 heks>`, dibuat untuk anak di akun orang tua) namanya acak dan tidak boleh tampil di
halaman mana pun (audit 24 Des 2026, L2): pakai `login_tampil` atau `label_akun`.
"""
from __future__ import annotations

import html
import logging
import re
from typing import Mapping, Optional

import auth

_log = logging.getLogger(__name__)

PANJANG_ID_SINGKAT = 13  # 'akun_' + 8 hex, sama dengan _PANJANG_AKUN_SINGKAT di pesanan_admin*
COPY_AKUN_TERHAPUS = "Akun terhapus (%s)"
AWALAN_TOMBSTONE = "keluarga_dihapus_"  # sama dengan guru_status.AWALAN_TOMBSTONE (guru_status tak diimpor: cegah siklus)

POLA_MURID_INTERNAL = r"anak_[0-9a-f]{24}"  # nama acak buatan `akun_ortu_layanan`
TEKS_LEWAT_ORTU = "lewat akun orang tua"
PANJANG_EKOR_ID = 4  # pembeda beberapa akun internal dalam satu daftar


def murid_internal(pengguna) -> bool:
    return re.fullmatch(POLA_MURID_INTERNAL, str(pengguna or "")) is not None


def login_tampil(pengguna: str) -> str:
    """Nama login apa adanya; akun murid internal = `TEKS_LEWAT_ORTU`."""
    return TEKS_LEWAT_ORTU if murid_internal(pengguna) else pengguna


def label_akun(akun: Mapping, panggilan: str = "") -> str:
    """Sebutan satu entri akun yang harus bisa dibedakan: nama login, atau untuk akun internal nama panggilan anak
    (bila diberikan) beserta ekor id akun."""
    pengguna = str(akun.get("pengguna", ""))
    if not murid_internal(pengguna):
        return pengguna
    ekor = str(akun.get("id_akun", ""))[-PANJANG_EKOR_ID:]
    if panggilan:
        return "%s · %s · %s" % (panggilan, TEKS_LEWAT_ORTU, ekor)
    return "Anak %s · %s" % (TEKS_LEWAT_ORTU, ekor)


def peta() -> dict:
    """id_akun -> nama login untuk semua peran; tombstone hapus keluarga dilewati. Galat baca = {}."""
    try:
        akun_semua = auth.muat_akun()
    except Exception as galat:  # noqa: BLE001  baca-saja: nama hanya kosmetik, halaman tetap harus tampil
        _log.warning("nama akun tidak terbaca: %s", type(galat).__name__)
        return {}
    return {
        akun["id_akun"]: label_akun(akun)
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

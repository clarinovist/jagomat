"""Field tambahan opsional pada "Buat akun guru" (butir E rilis gabungan).

Modul ini hanya memvalidasi dan menulis setelah akun dibuat lewat jalur lama
``admin_service.buat_akun``. Validasi membaca seluruh field SEBELUM akun dibuat:
nomor WhatsApp lewat ``kontak_akun.normalisasi_wa``, id lembaga yang benar-benar
ada, dan rentang kelas memakai batas ``guru_kelas``. Form lama tanpa field ini
tetap diterima (semua nilai dianggap kosong = perilaku lama).

Setiap tulisan lanjutan berdiri sendiri dan tidak menggugurkan akun yang sudah
dibuat. Kegagalan satu bagian hanya dilaporkan, bukan dijadikan 500.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import admin_pola
import auth
import database
import guru_kelas
import kontak_akun
import lembaga_store

_log = logging.getLogger(__name__)
from admin_komponen import e

NAMA_WA = "wa"
NAMA_LEMBAGA = "lembaga_id"
NAMA_DARI = "kelas_dari"
NAMA_SAMPAI = "kelas_sampai"

BAGIAN_WA = "WhatsApp guru"
BAGIAN_KELAS = "kelas guru"
BAGIAN_LEMBAGA = "lembaga guru"

_POLA_LEMBAGA = re.compile(r"[1-9][0-9]{0,17}")
_ZONA_WIB = timezone(timedelta(hours=7))


@dataclass(frozen=True)
class TambahanGuru:
    """Nilai tervalidasi; None berarti field kosong dan tidak ada tulisan."""
    wa: Optional[str] = None
    lembaga_id: Optional[int] = None
    kelas_min: Optional[int] = None
    kelas_maks: Optional[int] = None

    @property
    def ada(self) -> bool:
        return any(x is not None for x in (self.wa, self.lembaga_id, self.kelas_min))


def _nilai(data: dict, nama: str) -> str:
    nilai = data.pop(nama, "")
    if nilai is None:
        return ""
    if type(nilai) is not str:
        raise ValueError("Isian %s tidak sah." % nama)
    return nilai.strip()


def _rentang(dari: str, sampai: str):
    if not dari and not sampai:
        return None, None
    if not dari or not sampai:
        raise ValueError("Kelas dari dan sampai harus diisi bersamaan.")
    if not (dari.isascii() and dari.isdigit() and sampai.isascii() and sampai.isdigit()):
        raise ValueError("Rentang kelas tidak sah.")
    a, b = int(dari), int(sampai)
    if not (guru_kelas.KELAS_MIN <= a <= b <= guru_kelas.KELAS_MAKS):
        raise ValueError("Rentang kelas tidak sah.")
    return a, b


def _lembaga_ada(lembaga_id: int) -> bool:
    try:
        with database.buka() as kon:
            return any(int(b["id"]) == lembaga_id for b, _ in lembaga_store.daftar_lembaga(kon))
    except sqlite3.Error:
        raise ValueError("Daftar lembaga belum bisa dibaca.") from None


def siapkan(data: dict) -> TambahanGuru:
    """Ambil dan validasi field baru dari `data` (field asing tetap tersisa untuk handler)."""
    wa_mentah = _nilai(data, NAMA_WA)
    lembaga_mentah = _nilai(data, NAMA_LEMBAGA)
    dari = _nilai(data, NAMA_DARI)
    sampai = _nilai(data, NAMA_SAMPAI)

    wa = None
    if wa_mentah:
        wa = kontak_akun.normalisasi_wa(wa_mentah)
        if wa is None:
            raise ValueError("Nomor WhatsApp guru tidak sah.")

    lembaga_id = None
    if lembaga_mentah:
        if _POLA_LEMBAGA.fullmatch(lembaga_mentah) is None:
            raise ValueError("Lembaga tidak sah.")
        lembaga_id = int(lembaga_mentah)
        if not _lembaga_ada(lembaga_id):
            raise ValueError("Lembaga tidak ada.")

    a, b = _rentang(dari, sampai)
    return TambahanGuru(wa=wa, lembaga_id=lembaga_id, kelas_min=a, kelas_maks=b)


def daftar_pilihan() -> tuple:
    """[(id, nama lembaga)] untuk select form; galat baca tidak menjatuhkan halaman."""
    try:
        with database.buka() as kon:
            return tuple((int(b["id"]), b["nama"]) for b, _ in lembaga_store.daftar_lembaga(kon))
    except sqlite3.Error:
        return ()


def _sekarang_iso() -> str:
    return datetime.now(_ZONA_WIB).replace(tzinfo=None).isoformat(timespec="seconds")


def _tulis_wa(id_akun: str, wa: str, sekarang: str) -> None:
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        kontak_akun.simpan(kon, id_akun, wa, sekarang)
        kon.commit()


def _tulis_lembaga(id_akun: str, lembaga_id: int, alias: str) -> None:
    akun = auth.cari_akun(alias)
    if akun is None:
        raise ValueError("Akun baru tidak ditemukan.")
    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        lembaga_store.tambah_anggota(kon, lembaga_id=lembaga_id, guru=akun["pengguna"])
        kon.commit()


def tulis_lanjutan(id_akun: str, tambahan: TambahanGuru, *, alias: str = "",
                   sekarang: Optional[str] = None) -> tuple:
    """Tulis WA → kelas → lembaga. Kembalikan nama bagian yang gagal (urutan tetap)."""
    if not tambahan.ada:
        return ()
    when = sekarang or _sekarang_iso()
    gagal = []
    if tambahan.wa is not None:
        try:
            _tulis_wa(id_akun, tambahan.wa, when)
        except Exception as galat:  # akun tetap ada; bagian ini dilaporkan ke admin
            _log.warning("buat akun guru: tulis %s gagal id_akun=%s (%s)", BAGIAN_WA, id_akun, type(galat).__name__)
            gagal.append(BAGIAN_WA)
    if tambahan.kelas_min is not None:
        try:
            guru_kelas.simpan(id_akun, tambahan.kelas_min, tambahan.kelas_maks, oleh=alias or id_akun, kini=when)
        except Exception as galat:  # akun tetap ada; bagian ini dilaporkan ke admin
            _log.warning("buat akun guru: tulis %s gagal id_akun=%s (%s)", BAGIAN_KELAS, id_akun, type(galat).__name__)
            gagal.append(BAGIAN_KELAS)
    if tambahan.lembaga_id is not None:
        try:
            _tulis_lembaga(id_akun, tambahan.lembaga_id, alias)
        except Exception as galat:  # akun tetap ada; bagian ini dilaporkan ke admin
            _log.warning("buat akun guru: tulis %s gagal id_akun=%s (%s)", BAGIAN_LEMBAGA, id_akun, type(galat).__name__)
            gagal.append(BAGIAN_LEMBAGA)
    return tuple(gagal)


def render_gagal(bagian, id_akun: str) -> str:
    """Pesan hasil: akun tetap ada, sebut bagian yang gagal, dan tautan ke detail guru."""
    daftar = ", ".join(str(x) for x in bagian)
    isi = (
        '<p role="alert">Akun guru sudah dibuat. Bagian yang belum tersimpan: <strong>%s</strong>. '
        'Buka detail guru untuk melengkapi tanpa membuat akun ulang.</p>'
        '<p class="admin-aksi-baca"><a class="admin-tautan" href="/admin?section=guru&amp;id=%s">'
        'Buka detail guru</a></p>'
    ) % (e(daftar), e(id_akun))
    return admin_pola.zona_bahaya("Sebagian isian belum tersimpan", isi)

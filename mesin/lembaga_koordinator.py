"""Ganti koordinator (pemilik) lembaga beserta anak yang dipegangnya — butir F.

Operasi Kritis: seluruh pemeriksaan dilakukan sebelum ada tulisan, lalu semua
tulisan berada di satu SAVEPOINT/transaksi. Modul ini tidak mengubah store atau
skema; untuk jejak pemindahan anak dan aturan nama kembar dipakai pembaca dan
penulis yang sudah ada di ``lembaga_store``.

Koordinator lama tetap menjadi anggota; guru baru keluar dari daftar anggota
(karena ``lembaga.pemilik`` UNIQUE dan anggota bersifat implisit). Anak milik
koordinator lama dalam lembaga itu dipindahkan ke guru baru dengan pembeda nama
yang sama seperti ``lembaga_store.pindahkan`` (pembeda lewat ``_rencana_nama``, sesi berjalan menahan).
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import auth
import lembaga_store

STATUS_OK = "ok"
STATUS_SAMA = "sama"

SAVEPOINT = "ganti_koordinator"


class GantiKoordinatorDitolak(ValueError):
    """Penolakan bisnis; pesannya aman ditampilkan ke admin."""


class PemulihanTertunda(GantiKoordinatorDitolak):
    """Ada pendaftaran tertunda yang mengikat nama koordinator lama."""


class SesiBerjalan(GantiKoordinatorDitolak):
    """Anak koordinator lama masih punya sesi berjalan atau belum dikonfirmasi (``_sesi_berjalan``), seperti pindah anak."""


@dataclass(frozen=True)
class HasilGanti:
    status: str
    jumlah_anak: int = 0

    @property
    def berubah(self) -> bool:
        return self.status == STATUS_OK


def _baris_lembaga(kon, lembaga_id: int):
    return next((b for b, _ in lembaga_store.daftar_lembaga(kon) if int(b["id"]) == lembaga_id), None)


def _guru_aktif(nama: str) -> str:
    if not isinstance(nama, str) or not nama.strip():
        raise GantiKoordinatorDitolak("Guru baru tidak sah.")
    akun = auth.cari_akun(nama)
    if akun is None or akun.get("peran", "guru") != "guru" or akun.get("dinonaktifkan"):
        raise GantiKoordinatorDitolak("Guru baru bukan akun guru yang aktif.")
    return akun["pengguna"]


def pemulihan_terikat(kon, pemilik_lama: str, path_auth=None) -> bool:
    """True bila ada intent registrasi 'pending' yang mengikat nama koordinator lama.

    ``admin_registration`` menyimpan sidik nama koordinator (bukan nama) di intent
    mode anak. Mengganti pemilik sebelum pemulihan selesai membuat binding itu
    gagal, jadi operasi harus ditolak. Tidak menyalin kredensial atau data anak.
    """
    import admin_registration
    mentah = auth.muat_sandi(path_auth)
    if not isinstance(mentah, dict):
        # Gagal tertutup: data pendaftaran tidak terbaca = jangan ganti koordinator.
        raise PemulihanTertunda("Data pendaftaran tidak bisa dibaca; coba lagi nanti.")
    try:
        intent = admin_registration._intent_profil(mentah)
    except (ValueError, TypeError, KeyError):
        raise PemulihanTertunda("Data pendaftaran tidak bisa dibaca; coba lagi nanti.") from None
    sidik = admin_registration._sidik_registrasi(pemilik_lama.casefold())
    return any(
        isinstance(r, dict) and r.get("status") == "pending" and r.get("pemilik_sidik") == sidik
        for r in intent.values()
    )


def _rencana_anak(kon, pemilik_lama: str, guru_baru: str):
    """(id, nama baru) semua anak koordinator lama; menolak bila ada sesi berjalan."""
    anak = kon.execute(
        "SELECT id, nama FROM siswa WHERE pemilik = ? ORDER BY id", (pemilik_lama,)).fetchall()
    for baris in anak:
        if lembaga_store._sesi_berjalan(kon, int(baris["id"])):
            raise SesiBerjalan(
                "Ganti koordinator ditolak: masih ada anak dengan sesi berjalan atau belum dikonfirmasi.")
    return lembaga_store._rencana_nama(kon, anak, guru_baru)


def ganti(kon, lembaga_id, guru_baru, admin_id):
    """Ganti pemilik lembaga dalam satu transaksi tulis; idempoten bila guru sama.

    ``admin_id`` = id akun admin (hanya dipakai sebagai pelaku jejak pindah anak).
    Semua penolakan terjadi sebelum tulisan; galat di tengah menggulirkan seluruh
    SAVEPOINT. Pemanggil boleh sudah membuka ``BEGIN IMMEDIATE``.
    """
    if type(lembaga_id) is not int or lembaga_id <= 0:
        raise GantiKoordinatorDitolak("Lembaga tidak sah.")
    if not isinstance(admin_id, str) or not admin_id.strip():
        raise GantiKoordinatorDitolak("Pelaku tidak sah.")
    lembaga = _baris_lembaga(kon, lembaga_id)
    if lembaga is None:
        raise GantiKoordinatorDitolak("Lembaga tidak ada.")
    lama = lembaga["pemilik"]
    if isinstance(guru_baru, str) and guru_baru.strip() == lama:
        return HasilGanti(STATUS_SAMA, 0)  # idempoten: tanpa tulisan, tanpa prasyarat lain
    baru = _guru_aktif(guru_baru)
    if baru == lama:
        return HasilGanti(STATUS_SAMA, 0)

    anggota = lembaga_store.anggota(kon, lembaga_id)
    if baru not in anggota:
        raise GantiKoordinatorDitolak("Guru baru harus menjadi anggota aktif lembaga ini.")
    if lembaga_store.lembaga_milik(kon, baru) is not None:
        raise GantiKoordinatorDitolak("Guru baru sudah menjadi koordinator lembaga lain.")
    terikat = lembaga_store.lembaga_dari_anggota(kon, baru)
    if terikat is None or int(terikat["id"]) != lembaga_id:
        raise GantiKoordinatorDitolak("Guru baru terikat pada lembaga lain.")
    if pemulihan_terikat(kon, lama):
        raise PemulihanTertunda(
            "Ada pemulihan pendaftaran tertunda yang mengikat koordinator lama. "
            "Selesaikan pemulihan itu dulu sebelum mengganti koordinator.")
    rencana = _rencana_anak(kon, lama, baru)

    kon.execute("SAVEPOINT " + SAVEPOINT)
    try:
        ubah = kon.execute(
            "UPDATE lembaga SET pemilik = ? WHERE id = ? AND pemilik = ?",
            (baru, lembaga_id, lama),
        )
        if ubah.rowcount != 1:
            raise RuntimeError("koordinator berubah saat disimpan")
        if kon.execute(
            "DELETE FROM anggota_lembaga WHERE lembaga_id = ? AND guru = ?",
            (lembaga_id, baru),
        ).rowcount != 1:
            raise RuntimeError("keanggotaan guru baru berubah saat disimpan")
        if lama not in lembaga_store.anggota(kon, lembaga_id):
            kon.execute(
                "INSERT INTO anggota_lembaga (lembaga_id, guru) VALUES (?, ?)",
                (lembaga_id, lama),
            )
        for siswa_id, nama_baru in rencana:
            lembaga_store._tulis_pindah(
                kon, lembaga_id=lembaga_id, siswa_id=siswa_id, dari=lama, ke=baru,
                nama_baru=nama_baru, oleh=admin_id,
            )
    except Exception:
        kon.execute("ROLLBACK TO " + SAVEPOINT)
        kon.execute("RELEASE " + SAVEPOINT)
        raise
    kon.execute("RELEASE " + SAVEPOINT)
    return HasilGanti(STATUS_OK, len(rencana))

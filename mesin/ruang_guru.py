"""Ruang kelas tetap per guru untuk Private (keputusan Pemilik O2, 29 Nov 2026): satu tautan Zoom/Meet per guru.

Disimpan di tabel aditif `ruang_guru` (append-only) di `jadwal-private.db` lewat `jadwal_private_dasar`; baris terbaru
per guru yang berlaku, `tautan` None = dikosongkan. Hanya admin yang menulis (`ruang_guru_admin_http`). Tautan divalidasi
`jadwal_tautan.periksa_tautan_meeting` saat tulis DAN saat baca (data rusak = None). Modul sengaja bukan berkas
`*store*` (kontrak recovery tidak bergeser). Tautan TIDAK pernah dirender ke HTML anak: hanya redirect server
`/murid/kelas/masuk` dalam jendela waktu.
"""
from __future__ import annotations

from typing import Dict, Iterable, Optional

import auth
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_tautan as jt

TABEL = "ruang_guru"
PANJANG_OLEH_MAKS = 64
_SQL_SISIP = "INSERT INTO ruang_guru (guru_id, tautan, dibuat, oleh) VALUES (?, ?, ?, ?)"
_SQL_TERBARU = "SELECT tautan FROM ruang_guru WHERE guru_id=? ORDER BY id DESC LIMIT 1"
_SQL_SEMUA = ("SELECT r.guru_id, r.tautan FROM ruang_guru r JOIN (SELECT guru_id, MAX(id) AS id FROM ruang_guru "
              "GROUP BY guru_id) t ON t.id=r.id")


def _periksa_guru(guru_id) -> str:
    if not auth.id_akun_sah(guru_id):
        raise ValueError("ID akun guru tidak sah.")
    return guru_id


def _tautan_isian(nilai) -> Optional[str]:
    """Isian form: kosong/spasi = None (dikosongkan); selain itu wajib tautan Zoom/Meet sah."""
    if type(nilai) is not str:
        raise jd.JadwalTidakSah(jt.GALAT_TAUTAN)
    if nilai.strip() == "":
        return None
    return jt.periksa_tautan_meeting(nilai)


def simpan(guru_id: str, tautan, *, oleh: str, kini: str, path=None) -> Optional[str]:
    """Catat tautan ruang guru (atau kosongkan). Mengembalikan tautan tersimpan. Isian tak sah = JadwalTidakSah."""
    _periksa_guru(guru_id)
    if type(oleh) is not str or not 1 <= len(oleh) <= PANJANG_OLEH_MAKS:
        raise ValueError("Pelaku tidak sah.")
    bersih = _tautan_isian(tautan)
    with dsr.dengan_tulis(path, buat=True) as kon:
        kon.execute(_SQL_SISIP, (guru_id, bersih, kini, oleh))
    return bersih


def _sah_atau_none(nilai) -> Optional[str]:
    return nilai if nilai is not None and jt.tautan_meeting_sah(nilai) else None


def tautan_guru(guru_id: str, *, path=None) -> Optional[str]:
    """Tautan ruang guru yang berlaku, atau None (belum diisi, dikosongkan, berkas/tabel belum ada, data rusak)."""
    _periksa_guru(guru_id)

    def _baca(kon):
        if not dsr.ada_tabel(kon, TABEL):
            return None
        baris = kon.execute(_SQL_TERBARU, (guru_id,)).fetchone()
        return None if baris is None else _sah_atau_none(baris["tautan"])
    return dsr.dengan_baca(path, _baca, None)


def semua(guru_ids: Iterable[str], *, path=None) -> Dict[str, Optional[str]]:
    """`{guru_id: tautan atau None}` untuk daftar guru (halaman admin)."""
    ids = [_periksa_guru(g) for g in guru_ids]

    def _baca(kon):
        if not dsr.ada_tabel(kon, TABEL):
            return {}
        return {b["guru_id"]: _sah_atau_none(b["tautan"]) for b in kon.execute(_SQL_SEMUA).fetchall()}
    terbaca = dsr.dengan_baca(path, _baca, {})
    return {g: terbaca.get(g) for g in ids}

"""Guard akses bersama alat diagnosis lama untuk guru (P3 tahap 3a, plan `docs/plan/2026-12-02-tab-latihan-diagnosis-v2.md`).

Keputusan Pemilik 2 Des 2026 K1 = (a): guru boleh memakai alat diagnosis (sesi, lembar, lampiran, bagikan, hapus,
konfirmasi/tinjauan, profil `/anak/<id>`, laporan) untuk anak bila ia **pemilik keluarga** (`siswa.pemilik`) ATAU
punya **penugasan aktif** atas anak itu (`guru_murid_baca.murid_saya`: penempatan Private/kelompok Mini atau ganti
guru permanen, order AKTIF). Guru pengganti karena izin (satu sesi) TIDAK mendapat akses; akses penugasan berakhir saat
order tidak aktif. Admin selalu boleh. Satu sumber: `web._bisa_lihat_siswa/_bisa_lihat_sesi` memanggil modul ini.

Fail-closed: DB jadwal tidak terbaca -> cabang penugasan False (cabang pemilik tetap berlaku). Cabang penugasan hanya
dibaca bila cabang pemilik gagal. Guard sesi diturunkan dari `sesi.siswa_id` (tabel sesi tidak punya kolom guru).
"""
from __future__ import annotations

import logging
import sqlite3

import admin_store
import admin_store_core
import database
import pengembalian_kelas_baca as pkb

_log = logging.getLogger(__name__)
PERAN_ADMIN = "admin"
PERAN_GURU = "guru"
_GALAT_JADWAL = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)


def _kini() -> str:
    """Waktu baku yang sama dengan profil murid v2 (`guru_jadwal_http._kini`), bisa disuntik lewat `pesanan_alur`."""
    import kelas_dasar
    import pesanan_alur
    return kelas_dasar.ke_baku(pesanan_alur.waktu_sekarang())


def _siswa_ditugaskan(guru_id: str, siswa_id: int, kini=None) -> bool:
    """True bila guru ini punya penugasan AKTIF atas anak ini (bukan pengganti izin). Galat -> False."""
    import guru_murid_baca
    import jadwal_store
    waktu = _kini() if kini is None else kini
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            murid = guru_murid_baca.murid_saya(kon, guru_id, waktu)
            order = [m["order_id"] for m in murid if m.get("siswa_id") == siswa_id]
            return any(not _akses_habis(kon, order_id, waktu) for order_id in order)
    except _GALAT_JADWAL as galat:
        _log.warning("guard akses guru: jadwal tidak terbaca: %s", type(galat).__name__)
        return False


def _akses_habis(kon, order_id: str, kini) -> bool:
    """Masa akses order lewat (`MAX(kelas_akses.berakhir) <= kini`, aturan `guru_jadwal_baca._akses_habis`).

    Status order lunas tetap "aktif" selamanya (`kelas_status`), jadi guard memeriksa masa akses sendiri: akses guru
    penugasan berakhir bersama masa paket (opsi teraman, plan 3a). Tanpa baris akses = tidak dianggap habis.
    """
    import kelas_dasar
    if pkb.sudah_direfund(kon, order_id, kelas_dasar.ke_baku(kini)):
        return True
    baris = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE order_id = ?", (order_id,)).fetchone()
    berakhir = baris[0] if baris else None
    return berakhir is not None and berakhir <= kelas_dasar.ke_baku(kini)


def boleh_siswa(kon_belajar, principal, siswa_id, *, pengguna=None, peran=None, kini=None) -> bool:
    """Admin | pemilik keluarga | penugasan aktif (bukan pengganti). `principal` None = mode lokal (pakai pengguna/peran)."""
    peran = principal.peran if principal is not None else peran
    pengguna = principal.pengguna if principal is not None else pengguna
    if not pengguna:
        return False
    if peran == PERAN_ADMIN:
        return True
    if database.siswa_milik(kon_belajar, siswa_id, pengguna):
        return True
    if peran != PERAN_GURU or principal is None or not getattr(principal, "id_akun", None):
        return False
    if type(siswa_id) is not int or siswa_id < 1:  # cabang penugasan hanya untuk id kanonis
        return False
    return _siswa_ditugaskan(principal.id_akun, siswa_id, kini)


def boleh_sesi(kon_belajar, principal, sesi_id, *, pengguna=None, peran=None, kini=None) -> bool:
    """Guard sesi = guard anak pemilik sesi itu."""
    baris = kon_belajar.execute("SELECT siswa_id FROM sesi WHERE id = ?", (sesi_id,)).fetchone()
    if baris is None:
        return False
    return boleh_siswa(kon_belajar, principal, int(baris[0]), pengguna=pengguna, peran=peran, kini=kini)

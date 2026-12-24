"""Tugas guru lama yang ikut berpindah ke guru hasil ganti guru permanen (keputusan Pemilik 24 Des 2026).

Guru lama tidak lagi memegang tugas anak itu (`guru_tugas_baca`), jadi guru baru yang memeriksanya supaya pekerjaan anak
tidak menggantung. Yang berpindah hanya tugas dari order yang gurunya diganti: tugas bertautan pertemuan order itu, atau
tugas tanpa pertemuan buatan guru yang pernah memegang order itu dan kini tidak lagi mengajar anaknya. Tugas kelompok
Mini dan tugas guru lain yang masih mengajar anak itu tidak berpindah. Hanya baca; galat baca = tidak ada yang berpindah.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Set

import guru_izin
import guru_jadwal_http as jadwal_http
import guru_periksa_dasar as periksa_dasar
import guru_tugas_baca as tb
import guru_tugas_buat as gtb
import guru_tugas_dasar as tugas_dasar
import jadwal_private_dasar as dsr

_log = logging.getLogger(__name__)
SEJAK_AWAL = ""


def _pemegang_lama(kon, order_id: str) -> Set[str]:
    """Guru penempatan dan semua guru hasil ganti guru yang pernah tercatat untuk order ini."""
    asal = {b[0] for b in kon.execute(
        "SELECT guru_id FROM jadwal_penempatan WHERE order_id=? AND guru_id IS NOT NULL", (order_id,))}
    pertemuan = {int(b[0]) for b in kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=?", (order_id,))}
    return asal | {guru for _, pid, guru, _ in guru_izin.ganti_guru_sejak(SEJAK_AWAL) if pid in pertemuan}


def _order_alihan(kon, guru_akun: str, siswa: Set[int]) -> List[dict]:
    """Order yang kini dipegang `guru_akun` karena ganti guru dan anaknya masih ia ajar: {order_id, siswa_id, lama}."""
    ganti = tb._guru_ganti(kon) or {}
    hasil = []
    for order_id in sorted(o for o, guru in ganti.items() if guru == guru_akun):
        baris = kon.execute("SELECT siswa_id FROM kelas_order WHERE id=?", (order_id,)).fetchone()
        if baris is not None and baris["siswa_id"] in siswa:
            hasil.append({"order_id": order_id, "siswa_id": int(baris["siswa_id"]),
                          "lama": _pemegang_lama(kon, order_id) - {guru_akun}})
    return hasil


def _muat_order(guru_akun: str, siswa: Set[int]) -> List[dict]:
    def _muat(kon) -> List[dict]:
        try:
            return _order_alihan(kon, guru_akun, siswa)
        except (dsr.GalatJadwalPrivate, OSError) as galat:
            _log.warning("tugas alihan: riwayat ganti guru tidak terbaca: %s", type(galat).__name__)
            return []
    return jadwal_http._baca_admin(_muat, [])


def _ikut(tugas: dict, order: dict, tautan: Dict[int, dict], masih_mengajar: Dict[str, Set[int]]) -> bool:
    pertemuan = tautan.get(tugas["sesi_id"])
    if pertemuan is not None:
        return pertemuan["pertemuan_ref"].startswith(order["order_id"] + ":")
    pembuat = tugas["guru_akun"]
    return pembuat in order["lama"] and order["siswa_id"] not in masih_mengajar[pembuat]


def tugas_alihan(guru_akun: str, siswa: Set[int], kini: str) -> List[dict]:
    """Tugas buatan guru lain yang kini diperiksa `guru_akun`, bentuk sama dengan `guru_tugas_dasar.daftar_guru`.

    `siswa`: anak yang tertaut ke guru ini (`guru_tugas_buat.siswa_tertaut`).
    """
    hasil: Dict[int, dict] = {}
    for order in _muat_order(guru_akun, siswa):
        calon = [t for t in tugas_dasar.daftar_siswa(order["siswa_id"]) if t["guru_akun"] != guru_akun]
        tautan = periksa_dasar.tautan_per_sesi([t["sesi_id"] for t in calon])
        masih = {guru: gtb.siswa_tertaut(guru, kini) for guru in order["lama"]}
        hasil.update({t["sesi_id"]: t for t in calon if _ikut(t, order, tautan, masih)})
    return list(hasil.values())

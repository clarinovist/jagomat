"""Guru pengganti (Fase 2 sisa mockup, K-D): kepemilikan sesi efektif untuk jadwal guru dan catat kehadiran/jurnal.

Pertemuan yang diberi guru pengganti (`guru_izin.pengganti_aktif`, hanya saat sakelar izin hidup) menjadi milik guru
pengganti untuk SESI ITU SAJA: guru pengganti melihatnya di Jadwal saya dan boleh mencatat kehadiran/jurnalnya; guru asal
tidak lagi melihat/mencatatnya. Bukan pengganti = 404 identik di pemanggil (None). Tidak memberi akses tugas, profil
murid, atau kelas. Kepemilikan dasar tetap di SQL (`guru_jadwal_baca`); modul ini hanya memilih guru pemilik yang
diteruskan ke SQL itu. Gagal baca DB izin = peta kosong (kepemilikan asal berlaku).
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional

import guru_izin
import guru_izin_aturan
import guru_jadwal_baca as baca
import jadwal_private_dasar as dsr
import penempatan_riwayat as riwayat

_log = logging.getLogger(__name__)
_SQL_ASAL = ("SELECT COALESCE(k.guru_id, p.guru_id) FROM jadwal_pertemuan s "
             "LEFT JOIN jadwal_kelompok k ON k.id = s.kelompok_id "
             "LEFT JOIN riwayat p ON p.order_id = s.order_id AND " + riwayat.SESI_SEBELUM_SAMPAI
             + " WHERE s.id = ?")


def peta() -> Dict[int, str]:
    """{pertemuan_id: guru efektif}. Dasarnya guru hasil ganti guru admin (Penempatan Murid) terbaru, yang selalu
    berlaku; ditimpa pengganti izin bila itu penanganan terbaru dan sakelar izin hidup. Jadwal ulang atau pengganti
    yang izinnya mati sesudah ganti guru tidak mengembalikan pertemuan ke guru awal."""
    try:
        ganti = guru_izin.ganti_guru_terbaru()
        tangan = guru_izin.penanganan()
    except (dsr.GalatJadwalPrivate, OSError) as galat:
        _log.warning("pengganti tidak terbaca: %s", type(galat).__name__)
        return {}
    pemegang = {pid: guru for pid, (_, guru) in ganti.items()}
    if not guru_izin_aturan.aktif():
        return pemegang
    return {**pemegang, **{pid: v["guru_id"] for pid, v in tangan.items()
                           if v["cara"] == guru_izin.CARA_PENGGANTI and v["guru_id"]}}


def guru_asal(kon, pertemuan_id: int, *, sumber=None) -> Optional[str]:
    """Guru kelompok/penempatan pertemuan (sebelum perpanjangan: dari arsip). `sumber` = hasil `riwayat.cte()`."""
    cte, isi = sumber or riwayat.cte()
    baris = kon.execute(cte + _SQL_ASAL, (*isi, pertemuan_id)).fetchone()
    return None if baris is None else baris[0]


def pertemuan_milik(kon, guru_id: str, pertemuan_id, kini, *, ganti: Optional[Dict[int, str]] = None):
    ganti = peta() if ganti is None else ganti
    if type(pertemuan_id) is int and pertemuan_id in ganti:
        if ganti[pertemuan_id] != guru_id:
            return None
        asal = guru_asal(kon, pertemuan_id)
        return None if asal is None else baca.pertemuan_milik(kon, asal, pertemuan_id, kini)
    return baca.pertemuan_milik(kon, guru_id, pertemuan_id, kini)


def _efektif(kon, guru_id: str, kini, fungsi, ganti: Dict[int, str]) -> List[dict]:
    sendiri = [p for p in fungsi(kon, guru_id, kini) if ganti.get(p["id"], guru_id) == guru_id]
    tambahan = []
    sumber = riwayat.cte()
    for pid in sorted(pid for pid, g in ganti.items() if g == guru_id):
        asal = guru_asal(kon, pid, sumber=sumber)
        if asal is None or asal == guru_id:
            continue
        tambahan += [{**p, "pengganti": True} for p in fungsi(kon, asal, kini) if p["id"] == pid]
    return sendiri + tambahan


def pertemuan_mendatang(kon, guru_id: str, kini) -> List[dict]:
    hasil = _efektif(kon, guru_id, kini, baca.pertemuan_mendatang, peta())
    return sorted(hasil, key=lambda p: (p["mulai"], p["jenis"], p["ke"]))


def pertemuan_dalam_jendela(kon, guru_id: str, kini) -> List[dict]:
    hasil = sorted(_efektif(kon, guru_id, kini, baca.pertemuan_dalam_jendela, peta()), key=lambda p: p["id"])
    return sorted(hasil, key=lambda p: p["mulai"], reverse=True)

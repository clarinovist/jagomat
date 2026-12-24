"""Tanggal "Terakhir mengajar" per guru untuk daftar Guru admin (baca-saja).

Sumbernya pertemuan jadwal yang SUDAH SELESAI (tidak dibatalkan dan `mulai + menit` sudah lewat), bukan data login:
guru efektif pertemuan = pengganti/ganti guru bila ada (`guru_pengganti.peta()`), selain itu guru penempatan atau
kelompok, sama dengan atribusi honor. Tanpa tulis dan tanpa data anak; hasilnya hanya {id_akun: waktu mulai UTC}.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict

import admin_labels as L
import guru_pengganti
import guru_pertemuan_aturan as aturan_p
import jadwal_store
import penempatan_riwayat as riwayat

_WIB = timedelta(hours=7)
_FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
_SQL = (
    "SELECT s.id, s.mulai, s.menit, k.guru_id AS k_guru, p.guru_id AS p_guru "
    "FROM jadwal_pertemuan s "
    "LEFT JOIN jadwal_kelompok k ON k.id = s.kelompok_id "
    "LEFT JOIN riwayat p ON p.order_id = s.order_id AND " + riwayat.SESI_SEBELUM_SAMPAI + " "
    "WHERE s.dibatalkan = 0 AND s.mulai <= ?"
)


def peta_terakhir_mengajar(path_admin, kini_utc: str) -> Dict[str, str]:
    """{id_akun guru: `mulai` UTC pertemuan selesai terbaru}. Galat baca merambat ke pemanggil."""
    ganti = guru_pengganti.peta()
    terakhir: Dict[str, str] = {}
    cte, isi = riwayat.cte()
    with jadwal_store.buka(path_admin) as kon:
        for baris in kon.execute(cte + _SQL, (*isi, kini_utc)):
            guru = ganti.get(int(baris["id"])) or baris["k_guru"] or baris["p_guru"]
            if not guru or aturan_p.selesai(baris["mulai"], int(baris["menit"])) > kini_utc:
                continue
            if baris["mulai"] > terakhir.get(guru, ""):
                terakhir[guru] = baris["mulai"]
    return terakhir


def tanggal_wib(mulai_utc: str) -> str:
    """"3 Des 2026" menurut tanggal WIB; teks tak sah menjadi string kosong."""
    try:
        waktu = datetime.strptime(mulai_utc, _FORMAT_BAKU) + _WIB
    except (TypeError, ValueError):
        return ""
    return "%d %s %d" % (waktu.day, L.BULAN[waktu.month - 1], waktu.year)

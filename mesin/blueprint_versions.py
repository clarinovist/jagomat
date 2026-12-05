"""Sakelar blueprint cek 20 soal (kelas 4, 5, dan 6): pembaca mengenal topik `cek-blueprint`, pembuat dikunci.

Inventaris pembaca (`topics.PAKET`, REGISTRI, label, kartu) selalu memuat topik
`cek-blueprint` supaya sesi cek yang kelak dibuat tetap terbaca. Topik dan
jenis-jenisnya hanya boleh DIBUAT bila `OSN_CEK_BLUEPRINT=1`; bawaan 0 menjaga
cek semua kelas tetap 15 soal seperti sebelumnya. Sakelar admin: baris DB menang, env hanya fallback dan nilai awal.

Ini hanya sakelar pembuatan. Larangan masuk Campuran, siklus terpandu,
Pendamping, dan sisi murid adalah palang `Topik.hanya_manual`. Aktivasi menunggu
persetujuan isi template oleh Pemilik dan izin rilis.
"""
from __future__ import annotations

import feature_switch
from basic_numbers_versions import (
    NAMA_SAKELAR_BLUEPRINT as NAMA_SAKELAR,
    TEMPLATE_BARU_BLUEPRINT as TEMPLATE_BARU,
    dari_env_blueprint as dari_env,
)

TOPIK_ID = "cek-blueprint"
PESAN_BELUM_DIBUKA = "Materi ini belum dibuka."


def blueprint_aktif() -> bool:
    """Sakelar admin: baris DB menang; env hanya fallback (lihat `feature_switch.aktif`)."""
    return feature_switch.aktif(NAMA_SAKELAR, dari_env)


def topik_dibuka(topik_id: str) -> bool:
    """Palang penawaran topik; topik lain tidak terpengaruh sakelar ini."""
    return topik_id != TOPIK_ID or blueprint_aktif()


def template_dibuka(template_id: str) -> bool:
    """Palang pembuat per template; pembaca histori tidak memakainya."""
    return template_id not in TEMPLATE_BARU or blueprint_aktif()

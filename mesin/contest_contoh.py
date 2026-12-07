"""Soal contoh untuk kartu "Sering salah" di halaman orang tua: dibuat baru per anak, per jenis, dan per hari.

Contoh memakai template Latihan yang sama, tetapi angkanya diambil dari seed turunan SHA-256 (bukan `hash()`, yang berbeda
tiap proses), jadi untuk anak, jenis, dan hari yang sama hasilnya selalu sama tanpa menyimpan apa pun. Tanda contoh hari
itu dilarang dalam Latihan Fokus (`contest_store`); Latihan/Simulasi biasa tidak memeriksanya (golden perakitan tetap).
Modul murni: tanpa DB dan tanpa jam sistem (pemanggil memberi epoch).
"""
from __future__ import annotations

import functools
import hashlib
import random
from typing import Dict, Optional

import contest_core as C
import contest_paket as PK
import contest_templates

BYTE_SEED = 8                     # 64 bit dari awal digest SHA-256


@functools.lru_cache(maxsize=1)
def _templates() -> Dict[str, C.Template]:
    return {template.id: template for template in contest_templates.katalog()}


def hari_contoh(sekarang: int) -> int:
    """Kunci hari WIB untuk contoh (awal hari, epoch detik): satu nilai sepanjang hari kalender WIB."""
    return PK.awal_hari_wib(sekarang)


def _seed(template_id: str, siswa_id: int, hari: int) -> int:
    kunci = f"contoh:{int(siswa_id)}:{template_id}:{int(hari)}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(kunci).digest()[:BYTE_SEED], "big")


def contoh_soal(template_id: str, siswa_id: int, hari: int) -> Optional[C.SoalLomba]:
    """Soal contoh jenis `template_id` untuk anak ini pada `hari`; None bila id tak dikenal atau gagal dibuat."""
    template = _templates().get(template_id)
    if template is None:
        return None
    try:
        return C.buat_soal(template, random.Random(_seed(template_id, siswa_id, hari)))
    except C.GagalMembuatSoal:
        return None


def tanda_contoh(template_id: str, siswa_id: int, hari: int) -> Optional[str]:
    """Tanda tangan soal contoh (untuk larangan Latihan Fokus); None bila tidak ada contoh."""
    soal = contoh_soal(template_id, siswa_id, hari)
    return None if soal is None else C.tanda_tangan(soal)

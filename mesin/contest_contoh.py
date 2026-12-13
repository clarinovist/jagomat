"""Soal contoh untuk kartu "Sering salah" di halaman orang tua: dibuat baru per anak, per jenis, dan per hari.

Contoh memakai template Latihan yang sama, tetapi angkanya diambil dari seed turunan SHA-256 (bukan `hash()`, yang berbeda
tiap proses), jadi untuk anak, jenis, dan hari yang sama hasilnya selalu sama tanpa menyimpan apa pun.

Invarian: contoh yang tampil TIDAK PERNAH sama (tanda tangan) dengan soal yang tersimpan di sesi anak itu, termasuk sesi
yang masih berjalan; halaman orang tua bisa dibuka dari akun anak, jadi jawaban contoh tidak boleh menjadi jawaban soal
yang sedang/pernah dikerjakan. Bila setiap percobaan bertabrakan, tidak ada contoh. Kartu orang tua dan larangan Latihan
Fokus (`contest_store`) memakai fungsi pemilihan yang sama (`contoh_anak`), jadi keduanya tidak bisa bergeser.
Latihan/Simulasi biasa tidak memeriksa contoh (golden perakitan tetap). Satu-satunya akses DB: `tanda_tersimpan` (SELECT).
"""
from __future__ import annotations

import functools
import hashlib
import random
from typing import Dict, FrozenSet, Iterable, Optional

import contest_core as C
import contest_paket as PK
import contest_templates

BYTE_SEED = 8                     # 64 bit dari awal digest SHA-256
MAKS_PERCOBAAN_CONTOH = 8         # seed bergaram berikutnya bila contoh bertabrakan dengan soal tersimpan


@functools.lru_cache(maxsize=1)
def _templates() -> Dict[str, C.Template]:
    return {template.id: template for template in contest_templates.semua_template()}


def topik_jenis(template_id: str) -> str:
    """Label topik jenis soal (`C.LABEL_TOPIK`); "" bila id tak dikenal."""
    template = _templates().get(template_id)
    return "" if template is None else C.LABEL_TOPIK.get(template.topik, template.topik)


def hari_contoh(sekarang: int) -> int:
    """Kunci hari WIB untuk contoh (awal hari, epoch detik): satu nilai sepanjang hari kalender WIB."""
    return PK.awal_hari_wib(sekarang)


def _seed(template_id: str, siswa_id: int, hari: int, percobaan: int = 0) -> int:
    garam = f":{percobaan}" if percobaan else ""          # percobaan 0 = seed asli (tetap sama dengan versi awal)
    kunci = f"contoh:{int(siswa_id)}:{template_id}:{int(hari)}{garam}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(kunci).digest()[:BYTE_SEED], "big")


def contoh_soal(template_id: str, siswa_id: int, hari: int,
                hindari: FrozenSet[str] = frozenset()) -> Optional[C.SoalLomba]:
    """Soal contoh jenis `template_id` untuk anak ini pada `hari` yang tanda tangannya tidak ada di `hindari`.

    None bila id tak dikenal, generator gagal, atau semua percobaan bertabrakan.
    """
    template = _templates().get(template_id)
    if template is None:
        return None
    for percobaan in range(MAKS_PERCOBAAN_CONTOH):
        try:
            soal = C.buat_soal(template, random.Random(_seed(template_id, siswa_id, hari, percobaan)))
        except C.GagalMembuatSoal:
            return None
        if C.tanda_tangan(soal) not in hindari:
            return soal
    return None


def tanda_contoh(template_id: str, siswa_id: int, hari: int, hindari: FrozenSet[str] = frozenset()) -> Optional[str]:
    """Tanda tangan soal contoh (lihat `contoh_soal`); None bila tidak ada contoh."""
    soal = contoh_soal(template_id, siswa_id, hari, hindari)
    return None if soal is None else C.tanda_tangan(soal)


def tanda_tersimpan(kon, siswa_id: int, template_ids: Iterable[str]) -> FrozenSet[str]:
    """Tanda tangan semua soal tersimpan anak ini untuk jenis-jenis itu (semua sesi, termasuk yang berjalan). SELECT saja."""
    ids = sorted(set(template_ids))
    if not ids:
        return frozenset()
    tanda = ", ".join("?" for _ in ids)
    baris = kon.execute(
        "SELECT q.tanda_tangan FROM lomba_soal q JOIN lomba_sesi s ON s.id = q.sesi_id "
        f"WHERE s.siswa_id = ? AND q.template_id IN ({tanda})", (int(siswa_id), *ids)).fetchall()
    return frozenset(r[0] for r in baris)


def contoh_anak(kon, siswa_id: int, template_ids: Iterable[str], sekarang: int) -> Dict[str, Optional[C.SoalLomba]]:
    """Contoh hari ini per jenis untuk anak ini, menghindari semua soal tersimpannya. Dipakai kartu orang tua DAN Fokus."""
    ids = list(dict.fromkeys(template_ids))
    hindari = tanda_tersimpan(kon, siswa_id, ids)
    hari = hari_contoh(sekarang)
    return {template_id: contoh_soal(template_id, siswa_id, hari, hindari) for template_id in ids}

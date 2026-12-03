"""Aturan isian form sesi Panel Guru v2 (P3 tahap 3c, T4a). Murni: tanpa DB dan tanpa HTTP.

Isian yang lolos aturan ini dipetakan ke layanan pembuatan sesi yang sama dengan rute lama. Level dikirim sebagai
pilihan relatif (sesuai, turun, naik) lalu dihitung dari tingkat anak; materi yang tidak mendukung level itu memakai profil terdekat di layanan sesi. Pesan galat
tidak memantulkan nilai dari klien.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Tuple

import templates
import topics

JENIS_DIAGNOSTIK = "diagnostik"  # Diagnostik baku: paket tetap lintas materi
JENIS_CAMPURAN = "campuran"  # Diagnostik: materi dengan mode diagnostik
JENIS_CEPAT = "cepat"  # Latihan cepat: materi dengan mode drill
JENIS_SAH = (JENIS_CAMPURAN, JENIS_CEPAT, JENIS_DIAGNOSTIK)
JUMLAH_PILIHAN = (5, 8, 10, 15, 20, 30)
JUMLAH_BAWAAN = 10
DURASI_PILIHAN = 20  # menit; "" berarti tanpa batas waktu
DURASI_TANPA_TIMER = 15  # nilai bawaan layanan lama saat timer tidak dipakai
LEVEL_RELATIF = {"sesuai": 0, "turun": -1, "naik": 1}
LEVEL_RELATIF_BAWAAN = "sesuai"
CARA_AKUN = "akun"
CARA_TAUTAN = "tautan"
CARA_CETAK = "cetak"
CARA_PILIHAN = (CARA_AKUN, CARA_TAUTAN, CARA_CETAK)
CARA_BAWAAN = CARA_AKUN
FORMAT_BAWAAN = "isian"
FIELD_WAJIB = frozenset({"token", "jenis", "topik", "jumlah_soal", "durasi_menit", "level", "cara", "kembali"})
FIELD_OPSIONAL = frozenset()
_TEKS_JUMLAH = tuple(str(n) for n in JUMLAH_PILIHAN)
_TEKS_DURASI = ("", str(DURASI_PILIHAN))


class IsianTidakSah(ValueError):
    """Isian melanggar aturan; pesannya hanya menyebut aturan, tidak nilai klien."""


@dataclass(frozen=True)
class Rencana:
    jenis: str
    level: str
    cara: str
    topik: str = ""
    jumlah: Optional[int] = None
    durasi_menit: Optional[int] = None


def opsi_level(tingkat: str) -> Tuple[Tuple[str, str], ...]:
    """Pilihan level relatif yang tetap di kelas 1 sampai 6, berpasangan dengan kelas hasilnya."""
    dasar = _indeks_level(tingkat)
    return tuple(
        (kode, templates.LEVEL[dasar + selisih])
        for kode, selisih in LEVEL_RELATIF.items()
        if 0 <= dasar + selisih < len(templates.LEVEL)
    )


def rencana_dari_isian(isian: Mapping, tingkat: str) -> Rencana:
    """Rencana sesi dari isian yang sudah berbentuk benar; IsianTidakSah bila nilainya tidak sah.

Waktu hanya untuk Latihan cepat: pilihan waktu pada jenis lain tetap divalidasi bentuknya lalu diabaikan (tanpa
timer), sama dengan layanan sesi yang memaksa timer tanpa untuk mode diagnostik. Form tidak perlu JS untuk menonaktifkan
pilihan waktu.
"""
    jenis = _pilihan(isian["jenis"], JENIS_SAH, "jenis sesi")
    cara = _pilihan(isian["cara"], CARA_PILIHAN, "cara")
    level = _level(isian["level"], tingkat)
    if jenis == JENIS_DIAGNOSTIK:
        _durasi(isian["durasi_menit"])
        return Rencana(jenis, level, cara)
    topik = _topik(isian["topik"])
    return Rencana(jenis, level, cara, topik=topik, jumlah=_jumlah(isian["jumlah_soal"]),
                   durasi_menit=_durasi(isian["durasi_menit"]) if jenis == JENIS_CEPAT else _abaikan_durasi(isian))


def _indeks_level(tingkat: str) -> int:
    return templates.LEVEL.index(tingkat if tingkat in templates.LEVEL else templates.LEVEL_BAWAAN)


def _level(kode: str, tingkat: str) -> str:
    selisih = LEVEL_RELATIF.get(kode)
    if selisih is None:
        raise IsianTidakSah("level bukan pilihan")
    indeks = _indeks_level(tingkat) + selisih
    if not 0 <= indeks < len(templates.LEVEL):
        raise IsianTidakSah("level di luar kelas 1 sampai 6")
    return templates.LEVEL[indeks]


def _pilihan(teks: str, pilihan: Tuple[str, ...], nama: str) -> str:
    if teks not in pilihan:
        raise IsianTidakSah("%s tidak dikenal" % nama)
    return teks


def _topik(teks: str) -> str:
    if teks not in topics.daftar_topik():
        raise IsianTidakSah("materi tidak dikenal")
    return teks


def _jumlah(teks: str) -> int:
    if teks not in _TEKS_JUMLAH:
        raise IsianTidakSah("jumlah soal di luar pilihan")
    return int(teks)


def _durasi(teks: str) -> Optional[int]:
    if teks not in _TEKS_DURASI:
        raise IsianTidakSah("waktu di luar pilihan")
    return int(teks) if teks else None


def _abaikan_durasi(isian: Mapping) -> None:
    """Jenis selain Latihan cepat: nilai waktu harus salah satu pilihan, tetapi sesi tetap tanpa timer."""
    _durasi(isian["durasi_menit"])
    return None

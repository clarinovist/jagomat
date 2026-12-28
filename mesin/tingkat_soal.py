"""Level soal anak: `siswa.tingkat`, atau kelas sekolah bila tingkat kosong (keputusan Pemilik 28 Des 2026).

Pendaftaran publik menyimpan kelas di `profil_belajar.kelas_sekolah` dan membiarkan `siswa.tingkat` kosong. Nilai kosong
itu dipakai siklus belajar sebagai tanda "pemetaan pertama belum disiapkan", jadi modul ini HANYA membaca: kelas n
menjadi level Pn tanpa menulis kolom mana pun. Tingkat yang sudah terisi selalu menang.
"""
from __future__ import annotations

from typing import Dict, Iterable, Optional

AWALAN_LEVEL = "P"
_KUERI = ("SELECT s.id, s.tingkat, p.kelas_sekolah FROM siswa s "
          "LEFT JOIN profil_belajar p ON p.siswa_id = s.id WHERE s.id IN (%s)")


def _pilih(tingkat: str, kelas: Optional[int]) -> str:
    if tingkat or kelas is None:
        return tingkat
    return AWALAN_LEVEL + str(kelas)


def efektif_banyak(kon, siswa_ids: Iterable[int]) -> Dict[int, str]:
    """`{siswa_id: level}`; "" bila tingkat dan kelas kosong, tanpa entri bila anak tidak ada."""
    ids = tuple(siswa_ids)
    if not ids:
        return {}
    baris = kon.execute(_KUERI % ",".join("?" * len(ids)), ids).fetchall()
    return {int(b[0]): _pilih(b[1], b[2]) for b in baris}


def efektif(kon, siswa_id: int) -> Optional[str]:
    """Level satu anak; "" bila belum diketahui, None hanya bila anak tidak ada."""
    return efektif_banyak(kon, (siswa_id,)).get(siswa_id)

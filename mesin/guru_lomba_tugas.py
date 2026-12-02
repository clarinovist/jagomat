"""Tulis "Tugaskan banyak anak" ke event Lomba (7d): aturan kelas peserta dan penugasan aktif per anak.

Modul ini hanya menulis `lomba_penugasan` lewat `contest_assignment_store` (satu-satunya pemilik SQL tabel itu).
Kepemilikan (`guru_akses`), token, dan asal sudah diperiksa pemanggil (`guru_lomba_http`) SEBELUM `atur_ke_event`.
Penugasan lama dipertahankan: target, hitung mundur, durasi, tanggal, dan nama per anak ikut dibawa (pola
`contest_account.proses`). Tidak commit sendiri; pemanggil memegang transaksi.
"""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

import contest_assignment_store as AS
import contest_event as CE

MAKS_ANAK_PER_TUGAS = 50


def di_luar_rentang(kelas: Optional[int], rentang: Optional[Tuple[int, int]]) -> bool:
    """True bila kelas anak terbaca dan di luar `kelas_min..kelas_maks` event. Kelas belum diisi tidak dibatasi (KP-17)."""
    if rentang is None or kelas is None:
        return False
    return not rentang[0] <= kelas <= rentang[1]


def sudah_event_lain(penugasan: Optional[AS.Penugasan], event_id: str, kon) -> bool:
    """Anak sudah aktif di event lain yang masih berstatus aktif; penugasan itu tidak dipindahkan diam-diam."""
    if penugasan is None or not penugasan.aktif or penugasan.paket_id == event_id:
        return False
    return CE.aktif(kon, penugasan.paket_id)


def atur_ke_event(kon, siswa_ids: Sequence[int], event_id: str, oleh: str, sekarang: int) -> None:
    """Aktifkan penugasan setiap anak ke event; nilai override lama (target, durasi, dst.) dipertahankan."""
    for siswa_id in siswa_ids:
        lama = AS.ambil(kon, siswa_id)
        AS.atur(kon, siswa_id, aktif=True,
                target_harian=lama.target_harian if lama else None,
                tampil_hitung_mundur=lama.tampil_hitung_mundur if lama else None,
                durasi_latihan_detik=lama.durasi_latihan_detik if lama else None,
                durasi_simulasi_detik=lama.durasi_simulasi_detik if lama else None,
                tanggal_lomba=lama.tanggal_lomba if lama else None,
                nama_lomba=lama.nama_lomba if lama else None,
                sekarang=sekarang, oleh=oleh[:AS.MAKS_PANJANG_OLEH], paket_id=event_id)

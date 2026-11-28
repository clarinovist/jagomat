"""Pembaca catatan sesi untuk halaman orang tua: BACA-SAJA, per anak, hanya versi `terkirim`.

Hasil hanya berisi isi untuk satu anak: `ke` (nomor pertemuan), `mulai` (waktu baku UTC), `materi` (daftar teks),
`catatan` (kalimat anak itu), `catatan_kelompok` (materi kelompok Mini, atau None untuk Private), dan `nama_guru`
(None: belum ada sumber nama guru per akun). Tidak ada id, kunci, atau data anak lain.

PENTING untuk pemanggil (kartu "Catatan les terakhir"): isi adalah teks mentah dari guru. Pemanggil WAJIB meng-escape
HTML saat menampilkan. `GalatCatatanSesi` berarti catatan tak terbaca: tampilkan kartu kosong, jangan tampilkan galat.
"""

from __future__ import annotations

from typing import Optional

import guru_catatan_dasar as dasar


def catatan_terakhir(siswa_id: int, *, path=None) -> Optional[dict]:
    """Catatan terkirim terbaru untuk satu anak, atau None bila belum ada yang dikirim."""
    baris = dasar.terkirim_terakhir(siswa_id, path=path)
    if baris is None:
        return None
    return {
        "ke": baris["pertemuan_ke"],
        "mulai": baris["mulai"],
        "materi": baris["materi"],
        "catatan": baris["catatan_anak_ortu"],
        "catatan_kelompok": baris["catatan_kelompok"],
        "nama_guru": None,
    }

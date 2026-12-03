"""Format tampilan Latihan Lomba: tanggal WIB, durasi, persen, dan angka desimal ala Indonesia.

Fungsi murni tanpa akses DB. WIB dipakai sebagai UTC+7 tetap (Indonesia tidak memakai waktu musim panas).
"""
from __future__ import annotations

import datetime

OFFSET_WIB_DETIK = 7 * 3600
DETIK_PER_MENIT = 60
BULAN_SINGKAT = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
BULAN_PENUH = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
               "November", "Desember")
_NOL_UTC = datetime.datetime(1970, 1, 1)


def tanggal_wib(epoch: int) -> str:
    """Epoch detik -> "21 Nov 2026, 19:31" (WIB, bulan singkat Indonesia)."""
    waktu = _NOL_UTC + datetime.timedelta(seconds=int(epoch) + OFFSET_WIB_DETIK)
    return f"{waktu.day} {BULAN_SINGKAT[waktu.month - 1]} {waktu.year}, {waktu.hour:02d}:{waktu.minute:02d}"


def tanggal_pendek_wib(epoch: int) -> str:
    """Epoch detik -> "21 Nov 2026" (WIB, tanpa jam)."""
    return tanggal_wib(epoch).split(",")[0]


def durasi_menit_detik(detik: int) -> str:
    """Detik -> "05:03"; nilai negatif dianggap nol."""
    detik = max(0, int(detik))
    return f"{detik // DETIK_PER_MENIT:02d}:{detik % DETIK_PER_MENIT:02d}"


def menit_teks(detik: int) -> str:
    """Detik -> "15 menit" (dibulatkan ke bawah); di bawah satu menit -> "kurang dari 1 menit"."""
    menit = max(0, int(detik)) // DETIK_PER_MENIT
    return f"{menit} menit" if menit else "kurang dari 1 menit"


def persen(benar: int, total: int) -> int:
    """Persen bulat (dibulatkan ke bawah); 0 bila total 0."""
    if total <= 0:
        return 0
    return (int(benar) * 100) // int(total)


def desimal(nilai: float) -> str:
    """Satu angka di belakang koma dengan koma Indonesia: 6.5 -> "6,5", 7 -> "7,0"."""
    return f"{nilai:.1f}".replace(".", ",")


NAMA_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
_DETIK_PER_HARI = 24 * 3600


def _hari_wib(epoch: int) -> int:
    """Nomor hari kalender WIB sejak 1 Jan 1970."""
    return (int(epoch) + OFFSET_WIB_DETIK) // _DETIK_PER_HARI


def label_tanggal_relatif(epoch: int, sekarang: int) -> str:
    """Epoch -> "Hari ini, 13.14" / "Kemarin, 13.13" / "Jumat, 20 Nov" (WIB, tanpa tahun)."""
    waktu = _NOL_UTC + datetime.timedelta(seconds=int(epoch) + OFFSET_WIB_DETIK)
    selisih = _hari_wib(sekarang) - _hari_wib(epoch)
    jam = f"{waktu.hour:02d}.{waktu.minute:02d}"
    if selisih == 0:
        return f"Hari ini, {jam}"
    if selisih == 1:
        return f"Kemarin, {jam}"
    return f"{NAMA_HARI[waktu.weekday()]}, {waktu.day} {BULAN_SINGKAT[waktu.month - 1]}"


def tanggal_panjang(tanggal: datetime.date) -> str:
    """Tanggal kalender -> "Sabtu, 12 Des" (hari dan bulan singkat Indonesia, tanpa tahun)."""
    return f"{NAMA_HARI[tanggal.weekday()]}, {tanggal.day} {BULAN_SINGKAT[tanggal.month - 1]}"


def tanggal_panjang_penuh(tanggal: datetime.date) -> str:
    """Tanggal kalender -> "Sabtu, 12 Desember" (nama bulan lengkap, tanpa tahun)."""
    return f"{NAMA_HARI[tanggal.weekday()]}, {tanggal.day} {BULAN_PENUH[tanggal.month - 1]}"

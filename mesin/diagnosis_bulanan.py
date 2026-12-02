"""Agregat kode kesalahan diagnosis per bulan kalender WIB untuk satu anak (P3 tahap 3c, baca-saja).

Hanya butir dari konfirmasi AKTIF yang dihitung: konfirmasi terakhir yang cocok dengan fingerprint sesi, sesi tidak
dibatalkan, dan butir tidak dilewati. Syarat join disalin dari `report_metrics.statistik_laporan`. Tidak menulis DB.
"""
from __future__ import annotations

from datetime import date

KODE_URUT = ("B", "K", "H", "E", "N", "T")
_TANDA_KODE = ", ".join("?" for _ in KODE_URUT)
_KUERI = """
SELECT o.kode_final, COUNT(*)
FROM sesi se
JOIN sesi_soal ss ON ss.sesi_id = se.id
LEFT JOIN jawaban j ON j.sesi_soal_id = ss.id
LEFT JOIN konfirmasi_hasil kh ON kh.id = (
    SELECT aktif.id FROM konfirmasi_hasil aktif
    WHERE aktif.sesi_id = se.id
      AND se.dikonfirmasi_guru IS NOT NULL
      AND aktif.fingerprint = se.fingerprint_konfirmasi
    ORDER BY aktif.nomor_urut DESC, aktif.id DESC LIMIT 1
)
JOIN snapshot_outcome o ON o.konfirmasi_id = kh.id AND o.sesi_soal_id = ss.id
WHERE se.siswa_id = ? AND se.dibatalkan IS NULL
  AND COALESCE(o.dilewati, 0) = 0
  AND o.kode_final IN (%s)
  AND substr(COALESCE(j.dicatat, kh.dibuat), 1, 7) = ?
GROUP BY o.kode_final
""" % _TANDA_KODE


def kode_bulan_ini(kon, siswa_id: int, kini_wib: date) -> dict:
    """Jumlah butir per kode (B, K, H, E, N, T) pada bulan kalender `kini_wib`; kode tanpa butir bernilai 0."""
    bulan = "%04d-%02d" % (kini_wib.year, kini_wib.month)
    baris = kon.execute(_KUERI, (siswa_id, *KODE_URUT, bulan)).fetchall()
    angka = {str(kode): int(jumlah) for kode, jumlah in baris}
    return {kode: angka.get(kode, 0) for kode in KODE_URUT}

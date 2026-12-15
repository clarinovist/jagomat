"""Gerbang izin guru + guru pengganti (Fase 2 sisa mockup, K-D): konstanta kode, permanen hidup (sakelar adminnya
dipensiunkan 15 Des 2026).

Mati = rute guru `/guru/izin` 404 identik, kartu izin admin tidak tampil, POST izin admin 404, dan tidak ada baca/tulis
tabel izin. Izin juga butuh jadwal tetap hidup (izin hanya bermakna bila kapasitas dihitung).
"""

IZIN_GURU_AKTIF = True


def aktif() -> bool:
    import guru_jadwal_tetap_aturan
    return IZIN_GURU_AKTIF is True and guru_jadwal_tetap_aturan.guru_jadwal_tetap_aktif()


def hari_minimal() -> int:
    import pengaturan_les
    return int(pengaturan_les.nilai("izin_hari_minimal"))

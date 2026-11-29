"""Gerbang izin guru + guru pengganti (Fase 2 sisa mockup, K-D): konstanta kode DAN sakelar Pengaturan les.

Mati = rute guru `/guru/izin` 404 identik, kartu izin admin tidak tampil, POST izin admin 404, dan tidak ada baca/tulis
tabel izin. Izin juga butuh jadwal tetap hidup (izin hanya bermakna bila kapasitas dihitung).
"""

IZIN_GURU_AKTIF = True


def aktif() -> bool:
    if IZIN_GURU_AKTIF is not True:
        return False
    import guru_jadwal_tetap_aturan
    import pengaturan_les
    return guru_jadwal_tetap_aturan.guru_jadwal_tetap_aktif() and pengaturan_les.nilai("izin_guru_aktif") is True


def hari_minimal() -> int:
    import pengaturan_les
    return int(pengaturan_les.nilai("izin_hari_minimal"))

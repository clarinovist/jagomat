"""Isi topik matematika-awal (daftar eksplisit) dan baseline pembaca SEBELUM topik itu ada (HEAD 63f8756, 21 Nov 2026).

Pembaca (registri, daftar topik, daftar konteks) selalu mengenal topik baru; yang dibekukan di sini adalah isi lama,
dan isi baru hanya boleh BERTAMBAH. Sidik Campuran, siklus, mastery, dan Pendamping ada di baseline_bilangan_sekolah
(nilainya sama sebelum kedua topik ada). Kalau salah satu nilai berubah: cari penyebabnya, jangan perbarui angkanya.
"""
from __future__ import annotations

TOPIK = "matematika-awal"
# Jenis milik topik ini dan level pemakainya: daftar eksplisit (bukan dibaca dari topik) supaya
# tes bersama mengunci isi topik dengan `==`. Registri global tetap superset.
LEVEL_JENIS = {
    "kenali_bentuk": ("P1", "P2"),
    "kenali_bangun_awal": ("P1", "P2"),
    "baca_jam_awal": ("P2",),
    "ukur_sudut_awal": ("P5",),
    "tampak_kubus_awal": ("P6",),
    "piktogram_lima_awal": ("P5",),
    "ukur_satuan_tak_baku": ("P1",),
    "baca_diagram_gambar": ("P1", "P2"),
    "bilang_benda_awal": ("P1",),
    "tambah_kurang_20": ("P1",),
    "pola_posisi": ("P2",),
    "pecahan_setengah": ("P2",),
    "waktu_berat_awal": ("P2",),
    "turus_gambar_awal": ("P2",),
    "tambah_kurang_100": ("P2",),
    "ukur_konversi_awal": ("P3",),
    "unsur_bangun_datar": ("P3",),
    "pecahan_senilai_desimal": ("P4",),
    "luas_petak_volume_kubus": ("P4",),
    "ciri_komposisi_bangun": ("P4",),
    "bandingkan_ciri_bangun": ("P5",),
    "keliling_gabungan": ("P5",),
    "peluang_dasar": ("P6",),
    "pecahan_bilangan_asli_desimal": ("P6",),
    "pecahan_campur_awal": ("P6",),
}
TEMPLATE_AWAL = tuple(LEVEL_JENIS)
# Level yang punya jenis: P1 sampai P6 (semua level topik).
LEVEL_AWAL = ("P1", "P2", "P3", "P4", "P5", "P6")
JENIS_PER_LEVEL = {lv: frozenset(t for t, ls in LEVEL_JENIS.items() if lv in ls) for lv in LEVEL_AWAL}

# Pembaca: isi lama (sudah memuat bilangan-sekolah).
SIDIK_REGISTRI_LAMA = "055ff09e07fcb7ce3b36"
JUMLAH_REGISTRI_LAMA = 111
TOPIK_LAMA = [
    "aritmatika-lanjut", "aritmetika-dasar", "berhitung-sekolah", "bilangan-dasar",
    "bilangan-sekolah", "campuran", "geometri-datar", "geometri-ruang", "kombinatorik",
    "logika", "pengukuran", "pola-bilangan", "statistika", "teori-bilangan",
]
SIDIK_KONTEKS_LAMA = "513eb3718ebe796dbf18"


def konteks_lama() -> list:
    """Daftar konteks sekarang tanpa topik baru, urut tetap (untuk disidik)."""
    import question_context
    import topics
    # Topik cek-blueprint (lebih baru) juga dikecualikan dari konteks lama.
    baru = set(topics.ambil(TOPIK).templates) | set(topics.ambil("cek-blueprint").templates)
    return sorted((k.template_id, k.profil_parameter)
                  for k in question_context.daftar_konteks() if k.template_id not in baru)

"""Sakelar blueprint cek 20 soal (kelas 4, 5, dan 6): pembaca mengenal topik `cek-blueprint`, pembuat dikunci.

Inventaris pembaca (`topics.PAKET`, REGISTRI, label, kartu) selalu memuat topik
`cek-blueprint` supaya sesi cek yang kelak dibuat tetap terbaca. Topik dan
jenis-jenisnya hanya boleh DIBUAT bila `OSN_CEK_BLUEPRINT=1`; bawaan 0 menjaga
cek semua kelas tetap 15 soal seperti sebelumnya. Sakelar admin: baris DB menang, env hanya fallback dan nilai awal.

Ini hanya sakelar pembuatan. Larangan masuk Campuran, siklus terpandu,
Pendamping, dan sisi murid adalah palang `Topik.hanya_manual`. Aktivasi menunggu
persetujuan isi template oleh Pemilik dan izin rilis.
"""
from __future__ import annotations

import os

import feature_switch

NAMA_SAKELAR = "OSN_CEK_BLUEPRINT"
TOPIK_ID = "cek-blueprint"
TEMPLATE_BARU = frozenset({
    "pecahan_baca_penyebut", "satuan_baku_ingat", "pecahan_jumlah_cerita",
    "hitung_dua_langkah_cerita", "pecahan_dari_jumlah_cerita",
    "rata_rata_nilai_hilang", "keliling_luas_persegi_panjang_cerita",
    "desimal_persen_ingat",
    # Kelas 3 (Fase D, 30 Nov 2026).
    "lama_kegiatan_cerita", "data_jumlah_selisih_p3", "pecahan_bandingkan_cerita", "ukur_campuran_cerita",
    "data_agar_sama_banyak", "keliling_sisi_hilang",
    # Kelas 2 (Fase D, 30 Nov 2026).
    "pecahan_bagian_sama", "pecahan_dari_kumpulan_awal", "ukur_panjang_baku_awal", "data_selisih_awal",
    "pecahan_cerita_sisa_awal", "lama_jam_penuh_awal", "data_cerita_dua_langkah_awal", "bangun_gabung_awal",
    # Kelas 1 (Fase D, 30 Nov 2026).
    "lebih_panjang_berat_awal", "turus_baca_awal", "urut_kejadian_waktu_awal", "data_terbanyak_awal",
    "posisi_benda_awal", "cerita_tambah_kurang_awal", "ukur_tak_baku_cerita", "data_selisih_gambar_awal",
    "pola_bangun_awal",
})
PESAN_BELUM_DIBUKA = "Materi ini belum dibuka."


def dari_env() -> bool:
    """Nilai env saja: fallback sakelar dan nilai awal (seed) halaman admin. Hanya "0" atau "1"."""
    nilai = os.environ.get(NAMA_SAKELAR, "0").strip()
    if nilai not in ("0", "1"):
        raise ValueError(f"{NAMA_SAKELAR} hanya menerima 0 atau 1")
    return nilai == "1"


def blueprint_aktif() -> bool:
    """Sakelar admin: baris DB menang; env hanya fallback (lihat `feature_switch.aktif`)."""
    return feature_switch.aktif(NAMA_SAKELAR, dari_env)


def topik_dibuka(topik_id: str) -> bool:
    """Palang penawaran topik; topik lain tidak terpengaruh sakelar ini."""
    return topik_id != TOPIK_ID or blueprint_aktif()


def template_dibuka(template_id: str) -> bool:
    """Palang pembuat per template; pembaca histori tidak memakainya."""
    return template_id not in TEMPLATE_BARU or blueprint_aktif()

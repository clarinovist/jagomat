"""Sakelar penulis soal Bilangan Dasar: pembaca mengenal semua jenis, writer bertahap.

Inventaris pembaca (`Topik.komposisi`, REGISTRI, label, kartu) selalu memuat
semua jenis supaya sesi/bank yang sudah ada tetap terbaca. Jenis baru hanya
boleh DIBUAT bila `OSN_DASAR_LENGKAP=1`; bawaan 0 mempertahankan perilaku
produksi (10 soal `tambah_dasar`). Recovery yang dipin saat batch ini dibuat belum mengenal jenis baru,
jadi aktivasi menunggu ulasan guru, pasangan recovery baru, dan izin rilis.
Sakelar admin `OSN_DASAR_LENGKAP` (baris DB menang, env hanya fallback dan nilai awal; 30 Nov 2026). Komposisi writer dan
keterangan level TIDAK dibekukan saat impor: `topic_basic_numbers` menyerahkan `pilih_komposisi_writer` dan `keterangan_level`
sebagai penyedia (`Topik.writer_efektif`, `Topik.keterangan_efektif`), jadi sakelar yang diubah saat proses berjalan mengubah
writer, keterangan, dan palang pembuat bersama-sama.
"""
from __future__ import annotations

import os

import matematika_awal_versions
import sakelar_port
import school_numbers_versions

NAMA_SAKELAR = "OSN_DASAR_LENGKAP"
LEVEL_DASAR = ("P1", "P2")
JUMLAH_SOAL_LEMBAR = 10
TEMPLATE_AWAL = "tambah_dasar"
# Jenis yang hanya dibuat saat sakelar hidup.
TEMPLATE_BARU = frozenset({
    "kurang_dasar", "bilangan_hilang", "nilai_tempat", "bandingkan_bilangan",
})
PESAN_BELUM_DIBUKA = "Materi ini belum dibuka."
# Jenis cek blueprint (sakelar OSN_CEK_BLUEPRINT). Dipindah dari blueprint_versions agar inti tidak mengimpornya.
NAMA_SAKELAR_BLUEPRINT = "OSN_CEK_BLUEPRINT"
TEMPLATE_BARU_BLUEPRINT = frozenset({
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


KETERANGAN_MATI = {
    "P1": "Hasil penjumlahan sampai 10",
    "P2": "Hasil penjumlahan 11–20, termasuk melewati 10",
}
KETERANGAN_HIDUP = {
    "P1": "Campuran penjumlahan, pengurangan, bilangan yang hilang sampai 10, nilai tempat, dan membandingkan",
    "P2": "Campuran penjumlahan, pengurangan, bilangan yang hilang sampai 20, nilai tempat, dan membandingkan sampai 100",
}


def dari_env() -> bool:
    """Nilai env saja: fallback sakelar dan nilai awal (seed) halaman admin. Hanya "0" atau "1"."""
    nilai = os.environ.get(NAMA_SAKELAR, "0").strip()
    if nilai not in ("0", "1"):
        raise ValueError(f"{NAMA_SAKELAR} hanya menerima 0 atau 1")
    return nilai == "1"


def dasar_lengkap_aktif() -> bool:
    """Sakelar admin: baris DB menang; env hanya fallback (lihat `feature_switch.aktif`)."""
    return sakelar_port.aktif(NAMA_SAKELAR, dari_env)


def pilih_komposisi_writer():
    """Override writer, dibaca TIAP dipanggil (penyedia `Topik.komposisi_writer`): mati -> hanya tambah_dasar; hidup -> None."""
    if dasar_lengkap_aktif():
        return None
    return {level: (TEMPLATE_AWAL,) * JUMLAH_SOAL_LEMBAR for level in LEVEL_DASAR}


def keterangan_level():
    """Teks pilihan UI mengikuti apa yang benar-benar dibuat writer; dibaca TIAP dipanggil (penyedia `Topik.keterangan_level`)."""
    return dict(KETERANGAN_HIDUP if dasar_lengkap_aktif() else KETERANGAN_MATI)


def dari_env_blueprint() -> bool:
    """Nilai env saja untuk sakelar blueprint. Hanya "0" atau "1"."""
    nilai = os.environ.get(NAMA_SAKELAR_BLUEPRINT, "0").strip()
    if nilai not in ("0", "1"):
        raise ValueError(f"{NAMA_SAKELAR_BLUEPRINT} hanya menerima 0 atau 1")
    return nilai == "1"


def blueprint_aktif_gerbang() -> bool:
    """Sakelar blueprint lewat port: baris DB menang, env hanya fallback."""
    return sakelar_port.aktif(NAMA_SAKELAR_BLUEPRINT, dari_env_blueprint)


def template_dibuka(template_id: str) -> bool:
    """Palang pembuat per template; pembaca histori tidak memakainya.

    Satu pintu bagi semua pemanggil (generator, Pendamping, remedial, latihan
    serupa): jenis Bilangan Sekolah dan Matematika Awal ikut dijaga sakelarnya
    sendiri.
    """
    if not school_numbers_versions.template_dibuka(template_id):
        return False
    if not matematika_awal_versions.template_dibuka(template_id):
        return False
    if template_id in TEMPLATE_BARU_BLUEPRINT and not blueprint_aktif_gerbang():
        return False
    return template_id not in TEMPLATE_BARU or dasar_lengkap_aktif()


def pastikan_template_dibuka(template_ids) -> None:
    """Tolak pembuatan soal dari jenis baru saat sakelar mati."""
    if not all(template_dibuka(t) for t in template_ids):
        raise ValueError(PESAN_BELUM_DIBUKA)

"""Tingkat berpikir per template cek untuk "Aspek berpikir" laporan Peta.

Disetujui Pemilik (29 Nov 2026). Nilai awal adalah penilaian penyusun, bukan standar resmi kurikulum.

Tingkat: 1 Mengingat = satu langkah atau pengenalan langsung; 2 Memahami = konsep, representasi, atau konversi
satu langkah; 3 Menerapkan = prosedur minimal dua langkah atau cerita sederhana; 4 Menalar = cerita bertingkat
atau analisis. Template di luar komposisi cek kelas 3-6 (kelas 1-2, pola-bilangan lama) tidak punya tingkat (None).

Modul murni: tanpa DB dan tanpa impor modul cek atau snapshot, supaya pembaca proses bisa memakainya tanpa siklus impor.
"""
from __future__ import annotations

NAMA_TINGKAT = {1: "Mengingat", 2: "Memahami", 3: "Menerapkan", 4: "Menalar"}

TINGKAT_TEMPLATE = {
    # berhitung-sekolah
    "perkalian_dasar": 1,
    "nilai_tempat_ribuan": 2,
    "pembagian_dasar": 3,
    "pecahan_bagian_dasar": 2,
    # aritmetika-dasar
    "urutan_operasi_1": 3,
    "operasi_berkurung": 3,
    "fpb_dua_bilangan": 3,
    "pembulatan_taksiran": 3,
    "pecahan_operasi_campuran": 4,
    "pecahan_kali_bagi": 3,
    "urut_pecahan_desimal_persen": 2,
    # pengukuran
    "satuan_waktu_lama": 2,
    "jam_menit_detik": 2,
    "satuan_kuantitas": 2,
    "tangga_satuan_campuran": 4,
    "skala_peta": 3,
    "satuan_luas_volume": 2,
    "jam_selesai": 3,
    # aritmetika-lanjut
    "satuan_konversi": 2,
    "kecepatan_jarak_waktu": 3,
    "debit": 3,
    "perbandingan_senilai": 3,
    "perbandingan_berbalik": 4,
    "kerja_bersama": 4,
    "persen_diskon": 3,
    "persen_untung_rugi": 4,
    "persen_bertingkat": 4,
    # Blueprint cek kelas 4 (topik cek-blueprint, di balik OSN_CEK_BLUEPRINT).
    "pecahan_baca_penyebut": 1,
    "satuan_baku_ingat": 1,
    "pecahan_jumlah_cerita": 3,
    "hitung_dua_langkah_cerita": 4,
    "pecahan_dari_jumlah_cerita": 4,
    "rata_rata_nilai_hilang": 4,
    "keliling_luas_persegi_panjang_cerita": 4,
    "berpapasan": 4,
    "menyusul": 4,
    # statistika
    "jangkauan_data": 1,
    "median_modus": 2,
    "tabel_turus": 2,
    "diagram_batang_garis": 2,
    "piktogram": 2,
    "rata_rata": 3,
    "rata_rata_gabungan": 4,
    "diagram_lingkaran": 3,
    # geometri-datar
    "luas_kotak_satuan": 2,
    "simetri_bangun": 2,
    "keliling_luas_datar": 3,
    "sudut_pelurus_berpenyiku": 1,
    "jumlah_sudut_segitiga": 2,
    "luas_segitiga_jajargenjang": 3,
    "sudut_luar_segitiga": 4,
    "luas_segiempat_lain": 3,
    "lingkaran_keliling_luas": 3,
    "luas_arsiran": 4,
    "juring": 4,
    "perbandingan_ukuran": 4,
    # Blueprint cek kelas 5 (disetujui Pemilik 29 Nov 2026, docs/plan/2026-11-29-peta-b-kelas-3-5-6.md).
    "desimal_persen_ingat": 1,
    "nilai_tempat_besar": 1,
    "urutkan_bilangan": 2,
    # Blueprint cek kelas 3 (disetujui Pemilik 30 Nov 2026, contoh soal diperiksa).
    "unsur_bangun_datar": 1,
    "ukur_konversi_awal": 2,
    "lama_kegiatan_cerita": 3,
    "data_jumlah_selisih_p3": 3,
    "pecahan_bandingkan_cerita": 4,
    "ukur_campuran_cerita": 4,
    "data_agar_sama_banyak": 4,
    "keliling_sisi_hilang": 4,
    # Blueprint cek kelas 2 (contoh soal disetujui Pemilik 30 Nov 2026): hanya delapan jenis baru. Jenis lama
    # bilangan-dasar/matematika-awal TIDAK masuk peta global (cek 15 soal kelas 1-2 lama tetap tanpa tingkat);
    # tingkatnya di sesi blueprint dibaca dari sel `cek_materi.BLUEPRINT[kelas]` lewat `tingkat_untuk(..., kelas)`.
    "pecahan_bagian_sama": 2,
    "pecahan_dari_kumpulan_awal": 3,
    "ukur_panjang_baku_awal": 3,
    "data_selisih_awal": 3,
    "pecahan_cerita_sisa_awal": 4,
    "lama_jam_penuh_awal": 4,
    "data_cerita_dua_langkah_awal": 4,
    "bangun_gabung_awal": 4,
}


def tingkat_untuk(template_id, kelas=None):
    """Tingkat 1..4 untuk template cek; None bila template tidak ada di peta (termasuk None).

    `kelas` (opsional) = kelas sesi blueprint: bila template ada di `cek_materi.BLUEPRINT[kelas]`, tingkatnya dari
    sel itu (jenis yang sama boleh berada di tingkat berbeda antarkelas, mis. kelas 1 dan 2). Selain itu peta global.
    Selain teks atau None (mis. angka) -> ValueError, supaya tipe yang salah tidak lolos diam-diam.
    """
    if template_id is None:
        return None
    if type(template_id) is not str:
        raise ValueError("template_id harus teks")
    if kelas is not None:
        import cek_materi

        for tingkat, _materi, template in cek_materi.BLUEPRINT.get(kelas, ()):
            if template == template_id:
                return tingkat
    return TINGKAT_TEMPLATE.get(template_id)

"""Label jenis soal Latihan Lomba yang jelas untuk Guru, satu per template terdaftar.

Dipakai halaman guru ("Paling sering salah"); anak tidak melihat label ini. Id baru yang belum ada di sini
jatuh ke label turunan id (`contest_results.label_jenis`), dan tes mewajibkan setiap id terdaftar punya label.
"""
from __future__ import annotations

from typing import Dict

LABEL_JENIS: Dict[str, str] = {
    # Bangun datar dan ruang
    "bgn_benda_ruang": "Mengenali benda berbentuk bangun ruang",
    "bgn_jumlah_sisi": "Menjumlah sisi dari beberapa bangun datar",
    "bgn_keliling_susun": "Keliling bangun dari kotak yang disusun",
    "bgn_kubus_berlapis": "Menghitung kubus kecil yang ditumpuk berlapis",
    "bgn_persegi_kisi": "Menghitung persegi di papan kotak",
    "bgn_rusuk_titik_sisi": "Titik sudut, sisi, dan rusuk balok/kubus",
    "bgn_segitiga_diagonal": "Menghitung segitiga pada persegi panjang bergaris",
    "bgn_tempel_persegi": "Keliling setelah persegi ditempel",
    "bgn_titik_sudut": "Mengenali bangun dari titik sudut dan sisinya",
    # Bangun Level 2 (pengembangan)
    "bgn_l2_keliling_susun": "L2: Keliling terkecil/terbesar susunan persegi",
    "bgn_l2_kubus_cat": "L2: Kubus besar dicat lalu dibongkar",
    "bgn_l2_persegi_panjang": "L2: Menghitung semua persegi panjang di papan",
    "bgn_l2_persegi_papan": "L2: Menghitung persegi semua ukuran di papan",
    "bgn_l2_potong_pojok": "L2: Kubus/balok yang pojoknya dipotong",
    "bgn_l2_prisma_limas": "L2: Titik sudut, rusuk, sisi prisma dan limas",
    "bgn_l2_segitiga_garis": "L2: Segitiga bergaris dari puncak dan mendatar",
    "bgn_l2_sisi_balik": "L2: Banyak bangun dari jumlah sisi (kerja mundur)",
    "bgn_l2_tempel_jajar": "L2: Keliling persegi yang ditempel",
    # Bilangan
    "bil_cacah_syarat": "Menghitung bilangan dengan syarat angka",
    "bil_dua_angka_jumlah": "Bilangan dua angka dengan jumlah angka tertentu",
    "bil_genap_ganjil": "Menghitung kartu genap atau ganjil",
    "bil_kartu_nilai_tempat": "Membaca bilangan dari kartu puluhan dan satuan",
    "bil_nilai_angka": "Nilai angka menurut nilai tempat",
    "bil_pola_bertambah": "Pola gambar yang bertambah",
    "bil_pola_berulang": "Pola berulang",
    "bil_selisih_kartu": "Selisih bilangan terbesar dan terkecil dari kartu",
    "bil_syarat_jumlah_angka": "Bilangan terkecil dengan jumlah angka tertentu",
    # Bilangan Level 2 (pengembangan)
    "bil_l2_dua_angka_hitung": "L2: Menghitung bilangan dua angka dengan dua syarat",
    "bil_l2_kartu_sedikit": "L2: Kartu paling sedikit bila kartu 100 terbatas",
    "bil_l2_kartu_tukar": "L2: Nilai kartu yang harus ditukar (lebih dari 9 kartu)",
    "bil_l2_nilai_kembar": "L2: Selisih nilai dua angka kembar",
    "bil_l2_pasangan_kartu": "L2: Banyak pasangan kartu berjumlah genap/ganjil",
    "bil_l2_pola_suku": "L2: Suku ke-n pola dan kerja mundur",
    "bil_l2_pola_warna": "L2: Menghitung warna pada rentang pola berulang",
    "bil_l2_selisih_nol": "L2: Terbesar dikurangi terkecil dengan kartu 0",
    "bil_l2_syarat_genap": "L2: Terbesar/terkecil dengan syarat genap/ganjil",
    "bil_l2_tulis_angka": "L2: Berapa kali sebuah angka ditulis",
    # Operasi hitung
    "ops_ayam_kambing": "Kaki ayam dan kambing (jumlah kepala dan kaki)",
    "ops_berbagi_sisa": "Membagi sisa setelah diambil",
    "ops_cerita_dua_langkah": "Soal cerita dua langkah",
    "ops_deret_pasangan": "Menjumlah deret dengan memasangkan",
    "ops_hitung_gambar": "Menghitung dari gambar benda",
    "ops_inggris_dua_langkah": "Soal cerita dua langkah (bahasa Inggris)",
    "ops_inggris_jumlah_selisih": "Jumlah dan selisih dua gambar (bahasa Inggris)",
    "ops_jumlah_selisih": "Jumlah dan selisih dua gambar",
    "ops_kaki_hewan": "Menghitung kaki semua hewan",
    "ops_kotak_kosong": "Mencari nilai gambar pada persamaan",
    "ops_umur": "Selisih umur",
    # Operasi Level 2 (pengembangan; tangga simbol huruf)
    "ops_l2_aturan_rahasia": "L2: Menebak aturan hitung rahasia dari contoh",
    "ops_l2_huruf_cerita": "L2: Huruf dalam soal cerita (kerja mundur)",
    "ops_l2_huruf_dua": "L2: Dua huruf, membandingkan dua persamaan",
    "ops_l2_huruf_kali": "L2: Huruf dengan perkalian",
    "ops_l2_huruf_satu": "L2: Satu huruf, operasi kebalikan",
    "ops_l2_huruf_ulang": "L2: Huruf berulang dan huruf mengganti huruf",
    "ops_l2_mundur": "L2: Bilangan yang dipikirkan (kerja mundur dua langkah)",
    "ops_l2_teka_angka": "L2: Teka-teki angka huruf (AB dan BA)",
    # Pengukuran
    "ukur_jam_analog": "Membaca jam analog",
    "ukur_kalender_hari": "Mencari hari dari tanggal di kalender",
    "ukur_kalender_n_hari_lagi": "Mencari hari setelah sekian hari",
    "ukur_lama_kegiatan": "Lama kegiatan dari dua jam",
    "ukur_lama_menit": "Lama kegiatan dalam menit",
    "ukur_minggu_hari": "Mengubah minggu dan hari menjadi hari",
    "ukur_panjang_klip": "Mengukur panjang dengan klip",
    "ukur_timbangan_berantai": "Timbangan seimbang berantai",
    "ukur_uang_kembalian": "Uang kembalian",
    # Pengukuran Level 2 (pengembangan)
    "ukur_l2_banding_lama": "L2: Membandingkan lama dalam minggu dan hari",
    "ukur_l2_hari_jauh": "L2: Hari setelah/sebelum ratusan hari",
    "ukur_l2_jam_tambah": "L2: Jam setelah/sebelum, melewati pergantian jam",
    "ukur_l2_jengkal": "L2: Perbandingan jengkal (satuan tak baku)",
    "ukur_l2_kalender_bulan": "L2: Hari pada tanggal di bulan berikutnya",
    "ukur_l2_lama_istirahat": "L2: Lama belajar dikurangi istirahat",
    "ukur_l2_mulai_dari": "L2: Jam mulai dari jam selesai (kerja mundur)",
    "ukur_l2_timbangan_tiga": "L2: Timbangan seimbang tiga benda",
    "ukur_l2_uang_balik": "L2: Harga satuan dari bayar dan kembalian",
}

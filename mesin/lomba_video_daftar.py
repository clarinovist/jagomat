"""Daftar video cara mengerjakan soal lomba: nomor, judul, judul YouTube, dan jenis soal yang dibahas. Data murni, tanpa I/O.

Salinan dari `ide-konten/daftar-video-sasmo.md` (1-111) dan `soal-osn/daftar-video-osn.md` (201-287) di folder kerja video
(di luar repo, tidak dibaca saat aplikasi berjalan). Bila nomor atau judul di sana berubah, ubah juga di sini.
Dipakai admin Lomba > Video untuk mencari jenis soal dengan kata yang dipakai pembuat video, karena judul video sering
berbeda dari nama jenis di aplikasi ("Sepeda dan becak" = "Ayam dan kelinci"). Penghubungnya bukan nama, melainkan kode
keluarga (`ayam_kelinci`) dan kelas untuk SASMO, atau kode keluarga saja untuk OSN. Lomba Level belum punya daftar.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Tuple


KELAS_OSN = (5, 6)
AKHIRAN_ISIAN = "_isian"
# Jenis OSN yang hanya pilihan ganda; jenis OSN lain selalu punya pasangan `_isian`.
OSN_TANPA_ISIAN = frozenset({"ari_pecahan_campur", "ari_urut_bentuk", "bil_hari_ke", "bil_hasil_negatif", "bil_huruf_ke",
                             "kom_logika_kelompok"})


def _template_osn(keluarga: str) -> Tuple[str, ...]:
    template_id = "osn_" + keluarga
    return (template_id,) if keluarga in OSN_TANPA_ISIAN else (template_id, template_id + AKHIRAN_ISIAN)


@dataclass(frozen=True)
class Video:
    nomor: int
    judul: str
    judul_youtube: str     # bagian sebelum "|" pada judul unggahan; hanya untuk pencarian; kosong = tidak ada di YouTube
    keluarga: str          # kode jenis SASMO tanpa awalan bank, mis. "ayam_kelinci"; kosong = hanya dipakai OSN
    kelas: Tuple[int, ...]
    osn: Tuple[str, ...] = ()    # kode jenis OSN tanpa awalan bank, mis. "kom_jabat_tangan"

    @property
    def template_ids(self) -> Tuple[str, ...]:
        sasmo = tuple("sasmo_p%d_%s" % (kelas, self.keluarga) for kelas in self.kelas if self.keluarga)
        return sasmo + tuple(template_id for keluarga in self.osn for template_id in _template_osn(keluarga))


def _osn(nomor: int, judul: str, *keluarga: str) -> Video:
    """Video yang dibuat khusus untuk soal OSN: hanya ada di video.jagomat.id, jadi tanpa judul YouTube."""
    return Video(nomor, judul, "", "", KELAS_OSN, keluarga)


DAFTAR: Tuple[Video, ...] = (
    Video(1, "Jumlah dan selisih", "Soal Cerita Jumlah dan Selisih", "jumlah_selisih", (2,), ("ari_jumlah_selisih",)),
    Video(2, "Ayam dan kelinci", "Ayam dan Kambing, 16 Kaki: Berapa Kambingnya?", "ayam_kelinci", (2,), ("ari_kaki_hewan",)),
    Video(3, "Selisih umur", "Soal Umur Matematika Kelas 2 SD: Jangan Langsung Dibagi 3", "umur_rantai", (2,)),
    Video(4, "Lempar dadu", "Dua Dadu Dilempar: Berapa yang Jumlahnya Lebih dari 8?", "dadu", (2,)),
    Video(5, "Ambil tanpa melihat", "Ambil Kaus Kaki Tanpa Melihat", "sarang_merpati", (2,)),
    Video(6, "Jaring kubus", "Jaring-Jaring Kubus: Cara Cepat Mencari Sisi yang Berhadapan", "jaring_kubus", (2,)),
    Video(7, "Tumpukan kubus", "Cara Menghitung Kubus Satuan yang Tertutup", "tumpukan_kubus", (2,)),
    Video(8, "Kubus dicat", "Kubus Dicat Dipotong 27: Berapa yang Kena Cat 2 Sisi?", "kubus_cat", (2,)),
    Video(9, "Kerja mundur", "Tebak Angka Matematika: Berapa Bilanganku?", "kerja_mundur", (2,)),
    Video(10, "Jarak pohon berjajar", "Jalan 20 Meter, Pohon Tiap 5 Meter: Berapa Pohonnya?", "jarak_tiang", (2,)),
    Video(11, "Anak dalam antrean", "Ke-7 dari Depan, Ke-4 dari Belakang: Berapa Anak yang Antre?", "antrean", (2,)),
    Video(12, "Urutan anak berbaris", "Soal Logika Kelas 2 SD: Siapa yang Paling Depan?", "urutan_baris", (2,)),
    Video(13, "Jalan terpendek", "Ada Berapa Jalan Semut ke Gula?", "lintasan_grid", (2,)),
    Video(14, "Menghitung segitiga", "Berapa Banyak Segitiga pada Gambar Ini?", "hitung_segitiga", (2,)),
    Video(15, "Menghitung persegi", "Berapa Banyak Persegi Panjang? Jawabannya Bukan 4", "hitung_persegi_panjang", (2,)),
    Video(16, "Huruf menjadi angka", "Teka-Teki Huruf Angka: 2A + A3 = 7B", "kriptaritma", (2,)),
    Video(17, "Putar dan cermin", "Soal Rotasi Gambar: Diputar Setengah Putaran Jadi Apa?", "putar_cermin", (2,)),
    Video(18, "Hari dan tanggal", "Tanggal 4 Senin, Tanggal 20 Hari Apa?", "kalender_hari", (2,)),
    Video(19, "Barisan bilangan", "Pola Bilangan Kelas 2 SD: 5, 20, 7, 18, 9, Berapa Lagi?", "barisan", (2,)),
    Video(20, "Nomor halaman buku", "Nomor Halaman 1 Sampai 25: Berapa Banyak Angka yang Ditulis?", "digit_halaman", (2,)),
    Video(21, "Angka yang hilang", "Mencari Angka yang Hilang: 8 + 7 = □ + 5", "angka_hilang", (2,)),
    Video(22, "Tanda yang hilang", "Tambah atau Kurang? 9 □ 4 □ 3 = 8", "tanda_hilang", (2,)),
    Video(23, "Buah menjadi angka", "Teka-Teki Buah Matematika Kelas 2 SD: Apel dan Jeruk", "persamaan_lambang", (2,)),
    Video(24, "Hitung cepat", "Trik Hitung Cepat Penjumlahan dan Pengurangan Kelas 2 SD", "hitung_trik", (2,)),
    Video(25, "Kelipatan", "Kelipatan 4 dari 10 Sampai 30: Ada Berapa?", "kelipatan_hitung", (2,)),
    Video(26, "Menyusun bilangan", "Bilangan Ganjil Terbesar dari Kartu 0, 3, 5", "susun_bilangan", (2,)),
    Video(27, "Pola berulang", "Pola Gambar Kelas 2 SD: Bentuk Apa yang Ke-20?", "pola_berulang", (2,), ("bil_huruf_ke",)),
    Video(28, "Batang korek", "Pola Korek Api: Berapa Batang untuk 5 Persegi?", "korek", (2,)),
    Video(29, "Teka-teki kisi", "Kotak Ajaib Matematika 3x3: Berapa Angka yang Kosong?", "teka_kisi", (2,)),
    Video(30, "Angka diputar terbalik", "Angka 6 dan 9 Diputar: Kartu 19 Jadi Berapa?", "angka_terbalik", (2,)),
    Video(31, "Jam dan waktu", "Soal Jam Kelas 2 SD: Mulai 15.30, Selesai Jam Berapa?", "jam", (2,)),
    Video(32, "Satuan dan uang", "Cara Mengubah Jam ke Menit: 1 Jam 25 Menit", "konversi_satuan", (2,)),
    Video(33, "Membaca diagram", "Membaca Diagram Batang Kelas 2 SD: Berapa Selisihnya?", "diagram_batang", (2,)),
    Video(34, "Piktogram dan turus", "Membaca Piktogram Kelas 2 SD: Satu Gambar Berapa Buku?", "piktogram", (2,)),
    Video(35, "Jumlah dan selisih tiga anak", "Kelereng Tiga Anak: Jumlah dan Selisih", "jumlah_selisih", (3, 4)),
    Video(36, "Sepeda dan becak", "Sepeda dan Becak, 36 Roda: Berapa Becaknya?", "ayam_kelinci", (3, 4)),
    Video(37, "Umur beberapa tahun lalu", "Soal Umur 4 Tahun yang Lalu", "umur_rantai", (3, 4)),
    Video(38, "Selisih mata dadu", "Dua Dadu Dilempar: Berapa yang Selisihnya 2?", "dadu", (3, 4)),
    Video(39, "Jaring kubus bentuk tangga", "Jaring-Jaring Kubus Bentuk Tangga: Mana yang Berhadapan?", "jaring_kubus", (3, 4)),
    Video(40, "Kubus yang masih kurang", "Berapa Kubus Lagi yang Dibutuhkan? Kubus Satuan Kelas 3-4 SD", "tumpukan_kubus", (3, 4)),
    Video(41, "Kubus dicat 4 × 4 × 4", "Kubus Dicat Dipotong 64: Berapa yang Kena Cat 2 Sisi?", "kubus_cat", (3, 4)),
    Video(42, "Kerja mundur tiga langkah", "Tebak Angka Matematika 3 Langkah: Berapa Bilanganku?", "kerja_mundur", (3, 4)),
    Video(43, "Antrean disela", "Antrean Disela 5 Anak: Berapa Anak di Antara Mereka?", "antrean", (3, 4)),
    Video(44, "Enam anak berbaris", "Soal Logika Kelas 3-4 SD: Siapa di Urutan Kedua?", "urutan_baris", (3, 4),
          ("kom_logika_urutan",)),
    Video(45, "Jalan terpendek 3 × 3", "Ada Berapa Jalan Kurir ke Rumah?", "lintasan_grid", (3, 4)),
    Video(46, "Menghitung segitiga", "Cara Menghitung Banyak Segitiga pada Gambar", "hitung_segitiga", (3, 4)),
    Video(47, "Persegi panjang dua baris", "Berapa Banyak Persegi Panjang? Papan 2 x 3", "hitung_persegi_panjang", (3, 4)),
    Video(48, "Huruf menjadi angka, ada simpanan", "Teka-Teki Huruf Angka: A9 + 2B = B6", "kriptaritma", (3, 4)),
    Video(49, "Pencerminan kiri dan kanan", "Soal Pencerminan Gambar: Kiri Jadi Kanan", "putar_cermin", (3, 4)),
    Video(50, "Hari di bulan depan", "20 Maret Jumat, 12 April Hari Apa?", "kalender_hari", (3, 4)),
    Video(51, "Pola bilangan yang lompatannya membesar", "Pola Bilangan Kelas 3-4 SD: 2, 3, 6, 11, 18, Berapa Lagi?", "barisan", (3, 4)),
    Video(52, "Nomor halaman sampai 120", "Nomor Halaman 1 Sampai 120: Berapa Banyak Angka Ditulis?", "digit_halaman", (3, 4)),
    Video(53, "Bilangan yang tetap sama saat diputar", "Bilangan yang Tetap Sama Saat Diputar", "angka_terbalik", (3, 4)),
    Video(54, "Tanda hilang dengan perkalian", "Tambah, Kurang, atau Kali? 6 □ 2 □ 3 = 12", "tanda_hilang", (3, 4)),
    Video(55, "Tiga macam buah", "Teka-Teki Buah Matematika: Berapa Nilai Mangga?", "persamaan_lambang", (3, 4)),
    Video(56, "Perkalian cepat", "Trik Hitung Cepat Perkalian: 25 x 17 x 4", "hitung_trik", (3, 4)),
    Video(57, "Kelipatan dalam rentang besar", "Berapa Kelipatan 6 dari 50 Sampai 150?", "kelipatan_hitung", (3, 4)),
    Video(58, "Genap terkecil dari empat kartu", "Bilangan Genap Terkecil dari Kartu 0, 3, 4, 8", "susun_bilangan", (3, 4)),
    Video(59, "Menghitung isi pola", "Pola Gambar Kelas 3-4 SD: Ada Berapa Bintang?", "pola_berulang", (3, 4)),
    Video(60, "Korek dua baris", "Pola Korek Api 2 Baris: Berapa Batang?", "korek", (3, 4)),
    Video(61, "Kotak ajaib tanpa jumlah", "Kotak Ajaib Matematika 3x3: Jumlahnya Berapa?", "teka_kisi", (3, 4)),
    Video(62, "Jam tiba", "Soal Jam Kelas 3-4 SD: Kereta Tiba Pukul Berapa?", "jam", (3, 4)),
    Video(63, "Diagram dengan skala 5", "Membaca Diagram Batang Kelas 3-4 SD: Satu Garis Naik 5", "diagram_batang", (3, 4)),
    Video(64, "Cara membayar", "Bayar Rp8.000 Pas: Ada Berapa Cara?", "cara_bayar", (3, 4)),
    Video(65, "Angka agar habis dibagi 9", "Ciri Bilangan Habis Dibagi 9: Isi Kotak 52□6", "digit_hilang", (3, 4)),
    Video(66, "Memanggang ikan paling cepat", "Teka-Teki 3 Ikan, 1 Wajan: Paling Cepat Berapa Menit?", "jadwal_optimal", (3, 4)),
    Video(67, "Jujur atau bohong", "Siapa yang Memecahkan Vas? Teka-Teki Jujur dan Bohong", "logika_jujur", (3, 4)),
    Video(68, "Luas arsiran setengah kotak", "Cara Menghitung Luas Daerah yang Diarsir", "luas_arsir", (3, 4)),
    Video(69, "Mewarnai tiga daerah", "Mewarnai Peta 3 Warna: Ada Berapa Cara?", "pewarnaan_peta", (3, 4)),
    Video(70, "Tampak dari depan", "Kubus Dilihat dari Depan: Berapa Persegi?", "tampak_kubus", (3, 4)),
    Video(71, "Skor benar dan salah", "Benar 5, Salah Minus 2, Skor 72: Berapa yang Benar?", "ayam_kelinci", (5, 6),
          ("sta_skor_lomba",)),
    Video(72, "Umur empat orang, tahun lalu", "Soal Umur 4 Orang, 5 Tahun Lalu", "umur_rantai", (5, 6)),
    Video(73, "Peluang dua dadu", "Peluang Dua Dadu Berjumlah 7", "dadu", (5, 6), ("kom_dua_dadu",)),
    Video(74, "Jaring kubus berangka", "Jaring-Jaring Kubus Berangka: Jumlah Sisi Tegaknya?", "jaring_kubus", (5, 6)),
    Video(75, "Tumpukan empat lapis", "Cara Menghitung Kubus Satuan 4 Lapis", "tumpukan_kubus", (5, 6)),
    Video(76, "Kubus dicat tanpa alas", "Kubus Dicat Tanpa Alas: Berapa yang Kena 1 Sisi?", "kubus_cat", (5, 6)),
    Video(77, "Uang yang dibelanjakan", "Uang Rara Sisa Rp15.000: Berapa Mula-Mula?", "kerja_mundur", (5, 6)),
    Video(78, "Dua antrean digabung", "Dua Antrean Digabung: Maya Urutan Keberapa?", "antrean", (5, 6)),
    Video(79, "Tujuh anak berbaris", "Soal Logika Kelas 5-6 SD: 7 Anak Berbaris, Siapa Kelima?", "urutan_baris", (5, 6)),
    Video(80, "Jalan terpendek, ada simpang ditutup", "Satu Simpang Ditutup: Ada Berapa Jalan?", "lintasan_grid", (5, 6)),
    Video(81, "Segitiga bertingkat tiga", "Cara Cepat Menghitung Banyak Segitiga", "hitung_segitiga", (5, 6),
          ("geo_hitung_segitiga",)),
    Video(82, "Persegi pada papan 4 × 4", "Berapa Banyak Persegi pada Papan 4 x 4?", "hitung_persegi_panjang", (5, 6)),
    Video(83, "Huruf dalam perkalian", "Teka-Teki Huruf Angka: 6A x 3 = B9A", "kriptaritma", (5, 6)),
    Video(84, "Putar seperempat putaran", "Soal Rotasi Gambar: Putar Seperempat Putaran", "putar_cermin", (5, 6)),
    Video(85, "Hari di tahun lain", "17 Agustus 2028 Hari Apa? Cara Menentukan Hari dari Tanggal", "kalender_hari", (5, 6)),
    Video(86, "Suku ke-10", "Soal Pola Bilangan Kelas 5-6 SD: Suku ke-10 Berapa?", "barisan", (5, 6)),
    Video(87, "Mencari banyak halaman", "Nomor Halaman Memakai 300 Angka: Berapa Halaman Bukunya?", "digit_halaman", (5, 6)),
    Video(88, "Bilangan tiga angka yang tetap sama", "Bilangan 3 Angka yang Sama Saat Diputar: Ada Berapa?", "angka_terbalik", (5, 6)),
    Video(89, "Tanda hilang, angka lebih besar", "Isi Tanda yang Hilang: 14 □ 3 □ 9 = 33", "tanda_hilang", (5, 6)),
    Video(90, "Tiga timbangan buah", "Teka-Teki Timbangan Buah: Berapa Berat Mangga?", "persamaan_lambang", (5, 6)),
    Video(91, "Deret tambah-kurang panjang", "Trik Hitung Cepat: 100 - 99 + 98 - 97 ... - 1", "hitung_trik", (5, 6)),
    Video(92, "Habis dibagi 3 atau 5", "Habis Dibagi 3 atau 5 dari 1-100: Ada Berapa?", "kelipatan_hitung", (5, 6)),
    Video(93, "Banyak bilangan kelipatan 5", "Kartu 0, 2, 5, 7: Berapa Bilangan Kelipatan 5?", "susun_bilangan", (5, 6)),
    Video(94, "Jumlah pola bilangan", "Bilangan Berulang 2, 4, 6, 3: Jumlah 50 Pertama?", "pola_berulang", (5, 6)),
    Video(95, "Papan korek 3 × 5", "Papan Korek Api 3 x 5: Berapa Batang?", "korek", (5, 6)),
    Video(96, "Kotak ajaib 4 × 4", "Kotak Ajaib Matematika 4x4: Berapa Angka yang Hilang?", "teka_kisi", (5, 6)),
    Video(97, "Sudut jarum jam", "Sudut Jarum Jam Pukul 03.30: Bukan 90 Derajat!", "jam", (5, 6)),
    Video(98, "Rata-rata dari diagram", "Diagram Batang: Cara Mencari Rata-Rata", "diagram_batang", (5, 6)),
    Video(99, "Cara membayar, tiga jenis uang", "Bayar Rp5.000 Pas: Ada Berapa Cara?", "cara_bayar", (5, 6)),
    Video(100, "Angka agar habis dibagi 6", "Ciri Habis Dibagi 6: Isi Kotak 52□4", "digit_hilang", (5, 6)),
    Video(101, "Satu anak berbohong", "Hanya Satu yang Bohong: Siapa Pelakunya?", "logika_jujur", (5, 6)),
    Video(102, "Luas dari keliling", "Keliling 40 cm: Berapa Luas yang Diarsir?", "luas_arsir", (5, 6)),
    Video(103, "Mewarnai bendera empat garis", "Bendera 4 Garis, 3 Warna: Ada Berapa Cara?", "pewarnaan_peta", (5,)),
    Video(104, "Kubus yang tidak terlihat", "Berapa Kubus yang Tidak Terlihat?", "tampak_kubus", (5, 6)),
    Video(105, "Campuran beras", "Campuran Beras: Berapa Harga per Kg?", "campuran", (5, 6)),
    Video(106, "Angka satuan bilangan pangkat", "Angka Satuan 7 Pangkat 50? Tanpa Kalkulator", "digit_terakhir", (5, 6),
          ("bil_satuan_pangkat",)),
    Video(107, "Berpapasan", "Dua Orang Saling Mendekat: Bertemu di Mana?", "kecepatan_kerja", (5, 6)),
    Video(108, "Pecahan dari sisa", "Sepertiga dari Sisanya: Berapa Halaman Bukunya?", "pecahan_sisa", (5, 6),
          ("ari_pecahan_sisa",)),
    Video(109, "Diskon", "Cara Menghitung Diskon 25% dari Rp40.000", "persen_cerita", (5, 6), ("ari_diskon_dua",)),
    Video(110, "Perbandingan berubah", "Perbandingan 3 : 1 Jadi Sama: Berapa Kelerengnya?", "rasio_pindah", (5, 6)),
    Video(111, "Jumlah pecahan berantai", "Trik Jumlah Pecahan Berantai: 1/(1x2) + 1/(2x3) + ...", "teleskopik", (6,),
          ("bil_teleskop",)),
    _osn(201, "Nilai siswa yang menyusul", "sta_dua_remedial", "sta_rata_baru"),
    _osn(202, "Berapa lama belajarnya?", "sta_lama_kegiatan"),
    _osn(203, "Tabel penjualan roti", "sta_tabel"),
    _osn(204, "Jam di dua kota", "sta_zona_waktu"),
    _osn(205, "Satu nilai diganti", "sta_rata_tukar"),
    _osn(206, "Tangga satuan panjang", "sta_satuan_panjang"),
    _osn(207, "Rata-rata dua kelas", "sta_rata_gabung"),
    _osn(208, "Diagram lingkaran", "sta_lingkaran"),
    _osn(209, "Median, modus, jangkauan", "sta_ukuran_data"),
    _osn(210, "Berapa persen yang memilih?", "sta_data_persen"),
    _osn(211, "Ember, botol, gelas, sendok", "sta_takaran"),
    _osn(212, "Bungkus kado paling hemat", "geo_permukaan_min"),
    _osn(213, "Kamar kurang, kamar kosong", "ari_wadah_sisa"),
    _osn(214, "Habis dibagi bertingkat", "bil_bagi_bertingkat"),
    _osn(215, "Volume dari luas tiga sisi", "geo_volume_dari_sisi"),
    _osn(216, "Pengali terkecil agar jadi kuadrat", "bil_kuadrat_terkecil"),
    _osn(217, "Rata-rata kecepatan pulang-pergi", "ari_rata_kecepatan"),
    _osn(218, "Angka ke-251 dari 123456789…", "bil_digit_ke"),
    _osn(219, "Membagi donat yang sama", "kom_bagi_benda"),
    _osn(220, "Jalan terpendek lewat toko", "kom_jalur_larang", "kom_jalur_petak"),
    _osn(221, "AB + BA = 88", "kom_kriptaritma"),
    _osn(222, "Kotak tengah persegi ajaib", "kom_persegi_ajaib"),
    _osn(223, "Jumlah semua susunan angka", "kom_jumlah_susunan"),
    _osn(224, "Siapa punya berapa?", "kom_logika_nilai"),
    _osn(225, "Dua macam sisa", "bil_sisa_dua"),
    _osn(226, "Tiga bilangan dari jumlah berpasangan", "ari_jumlah_pasang"),
    _osn(227, "Sebesar mungkin", "kom_ekstrem"),
    _osn(228, "Kubus kecil di dalam kardus", "geo_kubus_kardus"),
    _osn(229, "Persegi dikurangi lingkaran", "geo_arsir_lingkaran"),
    _osn(230, "Rusuk, sisi, dan titik sudut", "geo_unsur_ruang"),
    _osn(231, "Air naik saat kubus masuk", "geo_air_naik"),
    _osn(232, "Keliling susunan persegi", "geo_keliling_susun"),
    _osn(233, "Kertas pembungkus balok", "geo_luas_permukaan"),
    _osn(234, "Volume tabung dan prisma", "geo_tabung"),
    _osn(235, "Persegi di papan 3 × 5", "geo_hitung_persegi"),
    _osn(236, "Balok dicat lalu dibongkar", "geo_kubus_cat"),
    _osn(237, "Roda berputar berapa kali?", "geo_roda"),
    _osn(238, "Segitiga di dalam persegi panjang", "geo_segitiga_dalam"),
    _osn(239, "Sudut dari perbandingan", "geo_sudut_banding", "geo_sudut_pelurus"),
    _osn(240, "Tangga di dinding", "geo_pythagoras"),
    _osn(241, "Luas bangun di kertas berpetak", "geo_luas_kisi"),
    _osn(242, "Jalan di sekeliling taman", "geo_arsir_bangun"),
    _osn(243, "Luas dari keliling", "geo_persegi_panjang"),
    _osn(244, "Habis dibagi 4, tidak oleh 8", "bil_bagi_rentang"),
    _osn(245, "Jumlah deret panjang", "bil_jumlah_deret"),
    _osn(246, "Jumlah dua bilangan prima", "bil_jumlah_prima"),
    _osn(247, "Suhu di bawah nol", "bil_bulat_negatif"),
    _osn(248, "Berapa kali angka 3 ditulis?", "bil_hitung_angka"),
    _osn(249, "Berapa nol di ujungnya?", "bil_nol_akhir"),
    _osn(250, "Prima yang genap cuma satu", "bil_prima_paritas"),
    _osn(251, "Kantong terbanyak, kedip bersama", "bil_fpb_kpk"),
    _osn(252, "100 hari yang lalu", "bil_hari_ke"),
    _osn(253, "Sisi dari luas persegi", "bil_akar_luas"),
    _osn(254, "Banyak faktor", "bil_banyak_faktor"),
    _osn(255, "Katak mulai dari mana?", "bil_hasil_negatif"),
    _osn(256, "40 batang korek, berapa persegi?", "bil_korek_api"),
    _osn(257, "Barisan yang dikali terus", "bil_barisan_kali"),
    _osn(258, "Suku yang jauh", "bil_suku_ke"),
    _osn(259, "Tanda hitung yang baru", "bil_operasi_baru"),
    _osn(260, "Gula dipakai lalu dibeli lagi", "ari_pecahan_campur"),
    _osn(261, "Kucing bertambah, hari berkurang", "ari_berbalik"),
    _osn(262, "Dua macam uang", "ari_koin"),
    _osn(263, "Pecahan, desimal, atau persen?", "ari_urut_bentuk"),
    _osn(264, "Resep untuk lebih banyak orang", "ari_resep"),
    _osn(265, "Jarak di peta", "ari_skala"),
    _osn(266, "Selisih dua perkalian", "ari_hitung_cerdik"),
    _osn(267, "Cari satu persennya dulu", "ari_persen_dasar"),
    _osn(268, "Tebak bilangan di dua sisi", "ari_tebak_bilangan"),
    _osn(269, "Bak bocor", "ari_debit_bocor"),
    _osn(270, "Memberi sampai sama banyak", "ari_rasio_pindah"),
    _osn(271, "Mengecat pagar berdua", "ari_kerja_bersama"),
    _osn(272, "Berpapasan setelah berapa menit?", "ari_papasan"),
    _osn(273, "Umur ayah dan anak", "ari_umur"),
    _osn(274, "Lama perjalanan dengan istirahat", "ari_waktu_tempuh"),
    _osn(275, "Belanja paling murah", "ari_paket_murah"),
    _osn(276, "Untung berapa persen?", "ari_untung_persen"),
    _osn(277, "Memilih anggota tim", "kom_pilih_tim"),
    _osn(278, "Setelan dengan larangan", "kom_setelan"),
    _osn(279, "Suka dua-duanya", "kom_irisan"),
    _osn(280, "Paling sial, lalu tambah satu", "kom_ambil_pasti"),
    _osn(281, "Bilangan dari kartu angka", "kom_bilangan_angka", "kom_bilangan_syarat"),
    _osn(282, "Duduk melingkar", "kom_duduk_melingkar"),
    _osn(283, "Siapa tinggal di RT 1?", "kom_logika_kelompok"),
    _osn(284, "Dua anak yang tidak mau setim", "kom_pilih_larang"),
    _osn(285, "Duduk bersebelahan", "kom_berdampingan"),
    _osn(286, "Tabel simbol", "kom_simbol_tabel"),
    _osn(287, "Jabat tangan", "kom_jabat_tangan"),
)

_PER_TEMPLATE: Mapping[str, Video] = {template_id: video for video in DAFTAR for template_id in video.template_ids}


def video_untuk(template_id: str) -> Optional[Video]:
    """Video di daftar yang membahas jenis soal ini; None bila jenisnya belum punya nomor video."""
    return _PER_TEMPLATE.get(template_id)

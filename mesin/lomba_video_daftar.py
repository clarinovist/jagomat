"""Daftar video cara mengerjakan soal lomba: nomor, judul, judul YouTube, dan jenis soal yang dibahas. Data murni, tanpa I/O.

Salinan dari `ide-konten/daftar-video-sasmo.md` di folder kerja video (di luar repo, tidak dibaca saat aplikasi berjalan).
Bila nomor atau judul di sana berubah, ubah juga di sini. Dipakai admin Lomba > Video untuk mencari jenis soal dengan kata
yang dipakai pembuat video, karena judul video sering berbeda dari nama jenis di aplikasi ("Sepeda dan becak" = "Ayam dan
kelinci"). Penghubungnya kode keluarga (`ayam_kelinci`) dan kelas, bukan nama. Bank OSN dan Lomba Level belum punya daftar.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Tuple


@dataclass(frozen=True)
class Video:
    nomor: int
    judul: str
    judul_youtube: str     # bagian sebelum "|" pada judul unggahan; hanya untuk pencarian
    keluarga: str          # kode jenis tanpa awalan bank, mis. "ayam_kelinci"
    kelas: Tuple[int, ...]

    @property
    def template_ids(self) -> Tuple[str, ...]:
        return tuple("sasmo_p%d_%s" % (kelas, self.keluarga) for kelas in self.kelas)


DAFTAR: Tuple[Video, ...] = (
    Video(1, "Jumlah dan selisih", "Soal Cerita Jumlah dan Selisih", "jumlah_selisih", (2,)),
    Video(2, "Ayam dan kelinci", "Ayam dan Kambing, 16 Kaki: Berapa Kambingnya?", "ayam_kelinci", (2,)),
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
    Video(27, "Pola berulang", "Pola Gambar Kelas 2 SD: Bentuk Apa yang Ke-20?", "pola_berulang", (2,)),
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
    Video(44, "Enam anak berbaris", "Soal Logika Kelas 3-4 SD: Siapa di Urutan Kedua?", "urutan_baris", (3, 4)),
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
    Video(71, "Skor benar dan salah", "Benar 5, Salah Minus 2, Skor 72: Berapa yang Benar?", "ayam_kelinci", (5, 6)),
    Video(72, "Umur empat orang, tahun lalu", "Soal Umur 4 Orang, 5 Tahun Lalu", "umur_rantai", (5, 6)),
    Video(73, "Peluang dua dadu", "Peluang Dua Dadu Berjumlah 7", "dadu", (5, 6)),
    Video(74, "Jaring kubus berangka", "Jaring-Jaring Kubus Berangka: Jumlah Sisi Tegaknya?", "jaring_kubus", (5, 6)),
    Video(75, "Tumpukan empat lapis", "Cara Menghitung Kubus Satuan 4 Lapis", "tumpukan_kubus", (5, 6)),
    Video(76, "Kubus dicat tanpa alas", "Kubus Dicat Tanpa Alas: Berapa yang Kena 1 Sisi?", "kubus_cat", (5, 6)),
    Video(77, "Uang yang dibelanjakan", "Uang Rara Sisa Rp15.000: Berapa Mula-Mula?", "kerja_mundur", (5, 6)),
    Video(78, "Dua antrean digabung", "Dua Antrean Digabung: Maya Urutan Keberapa?", "antrean", (5, 6)),
    Video(79, "Tujuh anak berbaris", "Soal Logika Kelas 5-6 SD: 7 Anak Berbaris, Siapa Kelima?", "urutan_baris", (5, 6)),
    Video(80, "Jalan terpendek, ada simpang ditutup", "Satu Simpang Ditutup: Ada Berapa Jalan?", "lintasan_grid", (5, 6)),
    Video(81, "Segitiga bertingkat tiga", "Cara Cepat Menghitung Banyak Segitiga", "hitung_segitiga", (5, 6)),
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
    Video(106, "Angka satuan bilangan pangkat", "Angka Satuan 7 Pangkat 50? Tanpa Kalkulator", "digit_terakhir", (5, 6)),
    Video(107, "Berpapasan", "Dua Orang Saling Mendekat: Bertemu di Mana?", "kecepatan_kerja", (5, 6)),
    Video(108, "Pecahan dari sisa", "Sepertiga dari Sisanya: Berapa Halaman Bukunya?", "pecahan_sisa", (5, 6)),
    Video(109, "Diskon", "Cara Menghitung Diskon 25% dari Rp40.000", "persen_cerita", (5, 6)),
    Video(110, "Perbandingan berubah", "Perbandingan 3 : 1 Jadi Sama: Berapa Kelerengnya?", "rasio_pindah", (5, 6)),
    Video(111, "Jumlah pecahan berantai", "Trik Jumlah Pecahan Berantai: 1/(1x2) + 1/(2x3) + ...", "teleskopik", (6,)),
)

_PER_TEMPLATE: Mapping[str, Video] = {template_id: video for video in DAFTAR for template_id in video.template_ids}


def video_untuk(template_id: str) -> Optional[Video]:
    """Video di daftar yang membahas jenis soal ini; None bila jenisnya belum punya nomor video."""
    return _PER_TEMPLATE.get(template_id)

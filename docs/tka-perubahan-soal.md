# Perubahan soal Tryout TKA (2 Januari 2027)

**Soal-soal di bawah ini belum diperiksa guru manusia sesudah diubah.** Atas penunjukan Pemilik, tiga agen AI (Haiku) mengerjakan 53 soal tanpa
kunci pada 2 Januari 2027: 53 cocok. Sesudah itu, atas
izin Pemilik, paket 1 nomor 28 pernyataan C diganti dari "ember cucian ukuran sedang" menjadi "ember kecil" karena ukurannya rancu.

Aturan yang dipakai: tiap pilihan salah berasal dari satu kesalahan nyata anak, cara salah yang umum tidak boleh
menghasilkan jawaban benar, dan tidak ada dua pilihan senilai. Keterangan per pilihan ada di `mesin/tka_keliru_<n>.py`.

Catatan rilis: isi soal berubah, jadi sidik ketiga tryout berubah. Jawaban yang tersimpan di HP anak untuk versi lama
tidak dipakai lagi. Jangan impor ulang `tka_data_<n>` dari lembar guru tanpa memindahkan perubahan ini.

## Paket 1

| No | Sebelum | Sesudah | Alasan | Kunci baru |
| --- | --- | --- | --- | --- |
| 1 | Gambar memuat tulisan "2/6" | Tulisan dihapus | Membocorkan bagian yang diarsir | B (1/3), tetap |
| 5 | Tambah 36 pensil; pilihan 30, 34, 36, 38 | Tambah 30 pensil; pilihan 30, 37, 35, 39 | Kunci 36 sama dengan angka di soal | C (35) |
| 6 | Pilihan 60 | Pilihan 69 (urutan jadi 54, 59, 68, 69) | 60 tidak punya salah langkah nyata | B (59), tetap |
| 7 | Pilihan 2/3 liter | 3/7 liter | Pembilang dan penyebut langsung dihitung | D (7/12), tetap |
| 8 | Pernyataan 5/6 − 1/6 | 5/8 − 2/4 | Atas bawah dikurangi menghasilkan 3/4 | B dan D (urutan diacak) |
| 13 | Tulisan DEPAN saja | Panah DEPAN | Arah pandang kurang jelas | C, tetap |
| 16 | Pilihan 1.500 m | 700 m | Menguji 1 km dikira 100 m | B (1.600 m), tetap |
| 18 | Pilihan 1.750 mL | 250 mL | Hanya satu liter yang dihitung | A (1.250 mL), tetap |
| 22 | Pernyataan "125 menit" | "215 menit" | 1 jam dikira 100 menit | A dan B benar, tetap |
| 23 | Pilihan 15 km per jam | 0,3 km per jam | Jarak langsung dibagi menit | D (18), tetap |
| 27 | Keterangan pilihan 125° tidak menyebut 125 | Keterangan ditulis ulang (soal tetap) | Hitungan tidak menunjuk pilihannya | C (115°), tetap |

## Paket 2

| No | Sebelum | Sesudah | Alasan | Kunci baru |
| --- | --- | --- | --- | --- |
| 1 | Pilihan 10/12 | 11/12 | Atas dan bawah ditambah 9 | C (8/12), tetap |
| 3 | Pilihan "3/5, 7/12, 5/8" | "3/5, 5/8, 7/12" | Hanya melihat pembilang | B, tetap |
| 5 | 36 kartu disimpan; pilihan 36, 42, 46, 48 | 54 kartu disimpan; pilihan 33, 42, 22, 51 | Kunci 36 sama dengan angka di soal | A (33) |
| 6 | Pilihan 177 | 60 | Yang dihitung baki terpakai | C (180), tetap |
| 7 | Pilihan 7/24 m | 7/10 m | Pembilang dan penyebut langsung dihitung | B (23/24), tetap |
| 8 | 7/8 − 1/3 dan 2/3 − 1/5 | 1/4 + 4/8 dan 7/6 − 2/4 | Keduanya kini bisa dikira 5/12 lewat salah langkah nyata | B dan D (urutan diacak) |
| 10 | 18 dan 24 kartu; pilihan 3, 6, 12, 72 | 24 dan 40 kartu; pilihan 4, 8, 16, 120 | Selisih 24 − 18 = 6 sama dengan FPB | B (8 paket) |
| 12 | Ukuran segitiga di pengantar | Ukuran pindah ke pernyataan pertama | Pernyataan lain tidak memakainya | B dan C benar, tetap |
| 13 | Tulisan DEPAN saja | Panah DEPAN | Arah pandang kurang jelas | B, tetap |
| 16 | Pilihan 850 m | 87 m | Kilometer tidak diubah | C (2.085 m), tetap |
| 20 | Pilihan 0,5 g | 1,25 g | Lupa dikali 4 bungkus | B (5 g), tetap |
| 21 | Pilihan 10.01 | 09.01 | 1 jam dikira 100 menit | C (09.41), tetap |
| 23 | Pilihan 20 km/jam | 40 km/jam | 1 jam dikira 100 menit | B (24), tetap |
| 26 | Rusuk 6 cm; pilihan 756, 936, 1.080, 1.584 | Rusuk 4 cm; pilihan 736, 784, 720, 1.296 | Luas permukaan kubus rusuk 6 sama dengan volumenya | B (784 cm³) |
| 27 | Pilihan 105°; label 142° dekat sinar B–C | Pilihan 85° (lupa meminjam); label pindah ke luar busur A–B | 105° tidak wajar; label tampak milik sudut BOC | D (75°), tetap |

## Paket 3

| No | Sebelum | Sesudah | Alasan | Kunci baru |
| --- | --- | --- | --- | --- |
| 3 | Pilihan "9/16, 5/9, 7/12" | "7/12, 9/16, 5/9" | Urutan dibalik | D, tetap |
| 4 | Keterangan "0,48 × 10 = 4,8%" | "0,48 × 10 = 4,8, ditulis 4,8%" (soal tetap) | Persamaannya tidak benar | A, tetap |
| 5 | "termasuk kelompok ini" | Ditegaskan kelompok ini juga menerima bagian dari 84 stiker | Kalimat membingungkan | C (254), tetap |
| 9 | Pilihan 10/3 meter | 30 meter | Dikali 4, bukan dibagi | B (15/8), tetap |
| 10 | Pilihan 144 detik | 432 detik (18 × 24) | Hasil kali dikira KPK | C (72), tetap |
| 13 | Depan 1 dan 3, belakang 2 dan 1; kunci "kiri 2, kanan 3" | Depan 2 dan 1, belakang kiri 3; pilihan baru | Melihat dari samping kiri juga benar | D (kiri 3, kanan 1) |
| 15 | Pilihan 14,3 cm | 15,3 cm | Angka persepuluh dikurangi terbalik | C (14,7), tetap |
| 17 | Air sesudah 180 mL; pilihan 30, 50, 180, 310 | Air sesudah 190 mL; pilihan 40, 60, 190, 320 | Salah baca garis skala tetap menghasilkan 50 | B (60 mL) |
| 21 | Pilihan 10.30 dan 10.50 | 10.00 dan 10.35 | 1 jam dikira 100 menit; 5 menit terlupa | C (10.40), tetap |
| 22 | Pernyataan "75 jam" | "41 jam" | 1 hari dikira 12 jam | A dan B benar (urutan diacak) |
| 23 | Pilihan 150 dan 350 m/menit | 25 dan 1.743 m/menit | Nol hasil bagi tertinggal; dikurangi, bukan dibagi | B (250), tetap |
| 26 | Pilihan 818 cm³ | 741 cm³ | 7 × 7 × 7 dikira 3 × 7 | C (1.063), tetap |

## Putaran kedua: sesudah dikerjakan enam penjawab buta

Semua kunci cocok. Yang diubah hanya kalimat, sebagian pilihan, dan urutan pilihan. Huruf kunci di tabel ini adalah
urutan yang tayang sekarang.

| Soal | Yang diubah | Kunci sekarang |
| --- | --- | --- |
| 1-2 | Urutan pernyataan diacak | A dan B benar |
| 1-8 | Urutan pilihan diacak | B dan D |
| 1-11 | Urutan pilihan diacak | B dan C |
| 1-20 | Konteks tepung diganti bubuk vitamin C di pabrik obat (angka tetap) | D (350.000 mg) |
| 1-25 | Urutan pilihan diacak | A dan D |
| 1-26 | Kalimat "hanya bersentuhan pada permukaannya" jadi "hanya menempel, tidak saling masuk" | D, tetap |
| 1-28 | Pintu "20 cm" jadi "1 m"; ember jadi "ember kecil" | A dan C benar, tetap |
| 1-30 | Urutan pernyataan diacak | B dan C benar |
| 2-1 | Kalimat pertanyaan dirapikan | C, tetap |
| 2-8 | Urutan pilihan diacak | B dan D |
| 2-11 | Urutan pilihan diacak | B dan C |
| 2-19 | Pilihan A (mengulang soal) jadi "Buah pala 400 g lebih berat daripada keranjang kosong" | A dan B, tetap |
| 2-24 | Soal menyebut ukuran karton dan sudut yang dipotong; label 4 cm pindah ke dalam bangun | D, tetap |
| 2-25 | Urutan pilihan diacak | A dan D |
| 2-28 | Urutan pernyataan diacak | B dan C benar |
| 2-30 | Urutan pernyataan diacak | A dan B benar |
| 3-5 | Kalimat soal diringkas | C (254), tetap |
| 3-17 | Soal menyebut batu dimasukkan ke gelas ukur berisi air | B (60 mL), tetap |
| 3-22 | Urutan pernyataan diacak | A dan B benar |
| 3-24 | Soal menyebut ukuran kebun dan sudut yang dipotong; label 6 m pindah ke dalam bangun | D, tetap |
| 3-27 | Label 154° pindah ke luar busur A–B | A (87°), tetap |
| 3-28 | Urutan pernyataan diacak | B dan C benar |
| 3-29 | Nama "Paku" di gambar jadi "Anggrek" | D, tetap |

## Keputusan guru

Penjawab buta menilai soal berikut terlalu mudah untuk kelas 6. Soalnya **belum diubah**; guru yang memutuskan.

- Paket 1 nomor 12 (ciri segitiga, segiempat, segi lima): usul diganti sifat bangun datar, misalnya diagonal atau sisi sejajar.
- Paket 2 nomor 12 (bentuk potongan kertas): pernyataan B dan C usul diganti sifat yang perlu dipikirkan.
- Paket 3 nomor 12 (bangun P, Q, R): pernyataan tentang persegi usul dibuat lebih menguji.
- Paket 3 nomor 14 (denah tampak atas): angka tinggi tidak terpakai; usul beri gambar isometri atau tanyakan tampak depan.

## Bahasa Indonesia

Diperiksa agen AI yang ditunjuk Pemilik (90 soal dikerjakan tanpa kunci, cocok semua), bukan guru manusia. Dibuka atas keputusan
Pemilik 2 Januari 2027. Perubahan sesudah pemeriksaan buta:

| Paket | Soal yang isi atau pilihannya diubah | Bacaan atau kalimat yang diubah |
| --- | --- | --- |
| 1 | 3, 6, 10 | Bacaan soal 12, 16, 19, 25 |
| 2 | 3, 6, 12, 15, 18 | Bacaan soal 11, 13-15; kalimat soal 4, 18, 21, 30 |
| 3 | 8, 15, 24, 27 | Bacaan "Es Batu"; akhiran "…" dan huruf "benar atau salah" |

Bacaan "Pisang yang Matang Bersama": anjuran memisahkan pisang satu per satu dibuang karena tidak ada sumber yang kuat,
sehingga kunci soal 2-15 tinggal A dan D. Kolom `rujukan` yang diubah hanya memuat halaman yang dibuka 2 Januari 2027.

## Cara salah yang diperiksa untuk soal yang wajib diubah

| Soal | Cara salah yang wajar dan hasilnya | Kunci |
| --- | --- | --- |
| 1-5 | lupa tambahan 30; lupa cadangan 37; cadangan ditambah 39; tambahan dikurangi 25; tanpa keduanya 32 | 35 |
| 2-5 | tidak dikurangi 42; ditambah 51; dibagi 9 ikat 22; dibagi dulu baru dikurangi (hasil negatif) | 33 |
| 2-10 | selisih 16; jumlah 64; KPK 120; faktor sama bukan terbesar 2 atau 4 | 8 |
| 2-26 | dua sisi saja 736; lupa kubus 720; luas permukaan 816; alas balok dipakai 1.296 | 784 |
| 3-13 | baris depan saja (2, 1); baris belakang saja (3, kosong); dari belakang (1, 3); samping kiri (3, 2); samping kanan (2, 3); dijumlah per kolom (5, 1) | (3, 1) |
| 3-17 | garis dibaca 1 mL: 51; garis dibaca 5 mL: 55; angka berlabel saja: 50; hanya di atas 150: 40; kedua bacaan dijumlah 320 | 60 |

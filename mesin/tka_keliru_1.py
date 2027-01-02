"""Salah langkah di balik pilihan keliru Tryout TKA 1. Ditulis tangan; lihat `tka_keliru`."""
SIDIK = "5df45544aa5b"
KELIRU = {
    1: {
        0: ("Diarsir dibandingkan dengan yang kosong", "2/(6 − 2) = 1/2"),
        2: ("Yang dihitung bagian kosong", "(6 − 2)/6 = 2/3"),
        3: ("Hanya pembilang yang dibagi 2", "(2 ÷ 2)/6 = 1/6"),
    },
    2: {
        2: ("Atas bawah ditambah, dikira senilai", "(2 + 2)/(4 + 2) = 4/6"),
    },
    3: {
        0: ("Penyebut kecil dikira pecahan kecil", "3 < 4 < 8, jadi 2/3, 3/4, 5/8"),
        1: ("Urutan terbalik, terbesar dulu", "3/4 > 2/3 > 5/8"),
        2: ("Penyebut besar dikira pecahan kecil", "8 > 4 > 3, jadi 5/8, 3/4, 2/3"),
    },
    4: {
        1: ("Persen hanya dikali 10", "0,35 × 10 = 3,5"),
        2: ("Penyebut diganti 100, pembilang tetap", "7/100 = 0,07"),
        3: ("Penyebut 20 dianggap 10", "7/10 = 0,7"),
    },
    5: {
        0: ("Lupa tambahan 30 pensil", "(192 − 12) ÷ 6 = 30"),
        1: ("Cadangan belum dikurangi", "(192 + 30) ÷ 6 = 37"),
        3: ("Cadangan ditambah, bukan dikurangi", "(192 + 30 + 12) ÷ 6 = 39"),
    },
    6: {
        0: ("Lupa tambahan 5 stiker", "3 × 18 = 54"),
        2: ("Lupa menyisihkan 24 stiker", "3 × (168 ÷ 8) + 5 = 68"),
        3: ("Tambahan 5 ikut dikali 3", "3 × (18 + 5) = 69"),
    },
    7: {
        0: ("Lupa air yang ditambahkan", "3/4 − 1/3 = 5/12"),
        1: ("Atas bawah langsung dihitung", "(3 + 1 − 1)/(4 + 6 − 3) = 3/7"),
        2: ("Lupa air yang dituang", "3/4 + 1/6 = 11/12"),
    },
    8: {
        0: ("Atas bawah dikurangi langsung", "(5 − 2)/(8 − 4) = 3/4"),
        2: ("Pembilang dijumlah, penyebut pakai 4", "(1 + 2)/4 = 3/4"),
    },
    9: {
        0: ("Lupa menyambung 4 potong", "3/8 ÷ 3 = 1/8"),
        1: ("Dibagi 4, bukan 3", "12/8 ÷ 4 = 3/8"),
        3: ("Lupa dipotong jadi 3 bagian", "4 × 3/8 = 3/2"),
    },
    10: {
        1: ("Dua bilangan hari dijumlahkan", "6 + 8 = 14"),
        2: ("Langsung dikali, bukan cari KPK", "6 × 8 = 48"),
        3: ("FPB dipakai, bukan KPK", "FPB dari 6 dan 8 adalah 2"),
    },
    11: {
        0: ("Hanya diperiksa ke 18", "18 × 2 = 36"),
        3: ("Hanya diperiksa ke 24", "24 ÷ 2 = 12"),
    },
    12: {
        1: ("Segiempat dikira selalu persegi", "Persegi panjang 6 cm × 4 cm juga segiempat"),
    },
    13: {
        0: ("Baris depan dan belakang tertukar", "Di depan ada 2 persegi, bukan 3"),
        1: ("Petak kosong ikut dihitung", "Baris depan hanya 2 kubus, bukan 3"),
        3: ("Melihat dari depan, bukan atas", "Dari depan tampak 1 baris, 3 persegi"),
    },
    14: {
        1: ("Melihat dari depan, bukan kanan", "Dari depan tampak 8 cm × 4 cm"),
        2: ("Melihat dari atas, bukan kanan", "Dari atas tampak 8 cm × 5 cm"),
        3: ("Ukuran 5 cm dipakai dua kali", "Tingginya 4 cm, bukan 5 cm"),
    },
    15: {
        0: ("Angka dijumlah, bukan dikurangi", "14 + 3 = 17"),
        1: ("Dikira mulai dari angka 0", "14 − 0 = 14"),
        2: ("Angka dihitung, bukan jaraknya", "14 − 3 + 1 = 12"),
    },
    16: {
        0: ("1 km belum ikut dihitung", "250 + 350 = 600"),
        2: ("250 m terlewat", "1.000 + 350 = 1.350"),
        3: ("1 km dikira 100 m", "100 + 250 + 350 = 700"),
    },
    17: {
        0: ("Semua angka malah dijumlah", "3 + 4 + 5 = 12"),
        1: ("Baru menghitung satu lapis", "4 × 5 = 20"),
        3: ("Lapis dan baris malah dijumlah", "(3 + 4) × 5 = 35"),
    },
    18: {
        1: ("Baru satu liter yang dihitung", "1.000 − 750 = 250"),
        2: ("Air yang dituang dikira sisanya", "Dituang 750 mL, bukan sisa di teko"),
        3: ("Ditambah, bukan dikurangi", "2.000 + 750 = 2.750"),
    },
    19: {
        2: ("950 g dikira sudah tepat", "3 × 250 + 2 × 100 = 950"),
        3: ("Hampir 1.000 g dianggap pas", "500 + 250 + 2 × 100 = 950"),
    },
    20: {
        0: ("Gram belum diubah ke miligram", "1.000 − 650 = 350"),
        1: ("1 g dikira 10 mg", "350 × 10 = 3.500"),
        2: ("1 g dikira 100 mg", "350 × 100 = 35.000"),
    },
    21: {
        0: ("Istirahat dikurangkan, bukan ditambah", "14.45 + 35 − 10 + 25 = 15.35"),
        1: ("Lupa menghitung waktu istirahat", "14.45 + 35 + 25 = 15.45"),
        3: ("Istirahat dihitung dua kali", "14.45 + 35 + 10 + 25 + 10 = 16.05"),
    },
    22: {
        2: ("1 jam dikira 100 menit", "2 × 100 + 15 = 215"),
    },
    23: {
        0: ("Dibagi 2, bukan dikali 2", "9 ÷ 2 = 4,5"),
        1: ("Waktu 30 menit tidak dipakai", "9 km langsung dianggap per jam"),
        2: ("Jarak langsung dibagi menit", "9 ÷ 30 = 0,3"),
    },
    24: {
        0: ("Berhenti di panjang tambah lebar", "12 + 8 = 20"),
        2: ("Pintu masuk belum dikurangi", "2 × (12 + 8) = 40"),
        3: ("Luas dipakai, bukan keliling", "12 × 8 − 2 = 94"),
    },
    25: {
        1: ("Keliling sama, luas dikira sama", "Keliling sama 24 cm, luasnya belum tentu"),
        2: ("Hanya sisi panjang yang dibandingkan", "2 × 8 − 2 × 6 = 4"),
    },
    26: {
        0: ("Volume balok belum dihitung", "4 × 4 × 4 = 64"),
        1: ("Volume kubus belum dihitung", "8 × 4 × 3 = 96"),
        2: ("Kubus hanya dihitung 4 × 4", "8 × 4 × 3 + 4 × 4 = 112"),
    },
    27: {
        0: ("Dikira sudut siku-siku 90°", "90 − 65 = 25"),
        1: ("Dikira sama dengan sudut AOB", "Sudut AOB 65° disalin sebagai BOC"),
        3: ("Lupa puluhan sudah dipinjam", "180 − 65 dihitung 125, mestinya 115"),
    },
    28: {
        1: ("Terlalu pendek untuk orang lewat", "1 m < 2 m, tinggi pintu rumah"),
    },
    29: {
        0: ("Satu gambar dihitung 1 buku", "4 + 3 = 7"),
        1: ("Hanya hari Selasa yang dihitung", "4 × 4 = 16"),
        2: ("Yang dibaca Senin dan Selasa", "(2 + 4) × 4 = 24"),
    },
    30: {
        0: ("Selisih benar, arahnya terbalik", "24 − 21 = 3, Rabu justru lebih sedikit"),
    },
}

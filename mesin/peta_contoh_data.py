"""Data CONTOH sintetis laporan Peta Kemampuan (Aisyah, kelas 4).

Bukan anak sungguhan. Angkanya saling cocok dan diperiksa `periksa_konsisten`:
20 soal (cek blueprint kelas 4: 5 materi x 4 soal), 15 benar, 5 salah, skor 75 ("Cukup baik");
5 salah = 2 + 2 + 1 pola. Per materi sama dengan contoh laporan `funnel_contoh.CONTOH_PETA_V1`.
Posisi tidak ditulis tangan: daftar 214 skor pembanding sintetis dibangun
deterministik dari sebaran per sepuluh, lalu `peta_posisi.hitung_posisi` yang
menghitung persentil dan peringkat. Daftar itu memuat skor Aisyah sendiri.
"""
from __future__ import annotations

from datetime import date

from peta_data import (
    Bagian, ContohSoal, Guru, LaporanPeta, Langkah, Lencana, Materi, Misi, Pilihan,
    Pola, Resep, Tantangan, Temuan, periksa_konsisten,
)

__all__ = ["DATA_CONTOH", "SEBARAN_PEMBANDING_CONTOH", "bangun_pembanding_contoh", "periksa_konsisten"]

# Banyak anak sintetis per kelompok skor 0-9, 10-19, ..., 90-100 (total 214).
SEBARAN_PEMBANDING_CONTOH = (3, 6, 11, 18, 26, 32, 36, 38, 30, 14)
LEBAR_KELOMPOK = 10


def bangun_pembanding_contoh() -> tuple:
    """214 skor sintetis deterministik: tiap kelompok disebar rata di rentangnya."""
    skor = []
    terakhir = len(SEBARAN_PEMBANDING_CONTOH) - 1
    for indeks, jumlah in enumerate(SEBARAN_PEMBANDING_CONTOH):
        bawah = indeks * LEBAR_KELOMPOK
        lebar = LEBAR_KELOMPOK + (1 if indeks == terakhir else 0)
        skor.extend(bawah + (urutan * lebar) // jumlah for urutan in range(jumlah))
    return tuple(skor)


_MATERI = (
    Materi(
        kunci="bilangan", nama="Bilangan dasar", soal=4, benar=4,
        ringkas="Nilai tempat, membandingkan, dan pembulatan sudah tepat. Keempat soal benar.",
        yang_dilatih="Sudah kuat. Pertahankan dengan sesekali soal bilangan ribuan di antara latihan lain.",
        latihan="Satu soal bilangan ribuan sebagai pemanasan, misalnya membandingkan 3.405 dan 3.450.",
    ),
    Materi(
        kunci="pecahan", nama="Pecahan", soal=4, benar=2,
        ringkas="Pembilang sudah benar. Penyebut ikut dijumlahkan saat penyebutnya sama.",
        yang_dilatih="Arti penyebut sebagai ukuran potongan. Gambar membantu lebih dulu daripada aturan.",
        latihan="Gambar satu kotak, bagi empat, arsir 1 lalu 2 bagian lagi. Tanya: \"Sekarang berapa bagian dari empat?\"",
        contoh=ContohSoal(
            soal="1/4 + 2/4 = …", jawaban_anak="3/8", jawaban_benar="3/4",
            langkah=(
                Langkah("Pembilang: 1 + 2 = 3. Benar."),
                Langkah("Penyebut: 4 + 4 = 8.", True, "Di sini salahnya: penyebut tetap 4 karena ukuran potongannya sama."),
            ),
            visual=Bagian(terisi=3, total=4),
        ),
    ),
    Materi(
        kunci="pengukuran", nama="Pengukuran", soal=4, benar=2,
        ringkas="Hitungannya benar. Satuan belum diubah dulu, misalnya m dan cm langsung dijumlahkan.",
        yang_dilatih="Menyamakan satuan sebelum menghitung: 1 m = 100 cm.",
        latihan="Ukur dua benda di rumah, satu dalam meter dan satu dalam cm. Minta Aisyah menulis keduanya dalam cm dulu, baru dijumlahkan.",
        contoh=ContohSoal(
            soal="Pita merah 1 m dan pita biru 35 cm. Berapa cm panjang kedua pita?",
            jawaban_anak="36", jawaban_benar="135 cm",
            langkah=(
                Langkah("Menemukan 1 m dan 35 cm."),
                Langkah("Menulis 1 + 35 = 36.", True, "Di sini salahnya: 1 m diubah dulu menjadi 100 cm, jadi 100 + 35 = 135."),
            ),
        ),
    ),
    Materi(
        kunci="data", nama="Data & diagram", soal=4, benar=3,
        ringkas="Membaca tabel sudah lancar. Satu soal diagram batang salah karena skala dibaca per 1, padahal per 5.",
        yang_dilatih="Melihat angka di sumbu diagram sebelum membaca tinggi batang.",
        latihan="Gambar diagram batang sederhana dengan garis per 5. Tanya dulu: \"Satu garis ini berapa?\", baru baca batangnya.",
        contoh=ContohSoal(
            soal="Skala diagram naik 5 setiap garis. Batang jeruk tingginya 3 garis. Berapa banyak jeruk?",
            jawaban_anak="3", jawaban_benar="15",
            langkah=(
                Langkah("Menghitung garis sampai ujung batang: 3 garis."),
                Langkah("Menulis 3.", True, "Di sini salahnya: satu garis bernilai 5, jadi 3 garis = 15."),
            ),
        ),
    ),
    Materi(
        kunci="geometri", nama="Geometri", soal=4, benar=4,
        ringkas="Bangun datar, keliling, dan luas sudah tepat. Keempat soal benar.",
        yang_dilatih="Sudah kuat. Sesekali minta Aisyah menjelaskan beda keliling dan luas.",
        latihan="Seminggu sekali, ukur keliling dan luas meja belajar bersama.",
    ),
)

_POLA = (
    Pola(
        kunci="p1", nama="Penyebut ikut dijumlahkan", sebaran=(("pecahan", 2),),
        asal="Pecahan", contoh="1/4 + 2/4 ditulis 3/8, seharusnya 3/4.",
        penjelasan="Arti penyebut sebagai ukuran potongan perlu dibangun dengan gambar lebih dulu.",
        simbol="½", materi_tujuan="pecahan",
    ),
    Pola(
        kunci="p2", nama="Satuan belum disamakan", sebaran=(("pengukuran", 2),),
        asal="Pengukuran", contoh="1 m + 35 cm ditulis 36, seharusnya 135 cm.",
        penjelasan="Hitungannya benar, tetapi satuan perlu diubah lebih dulu sebelum dijumlahkan.",
        simbol="m", materi_tujuan="pengukuran",
    ),
    Pola(
        kunci="p3", nama="Skala diagram dibaca per 1", sebaran=(("data", 1),),
        asal="Data & diagram", contoh="Batang 3 garis berskala 5 dibaca 3, seharusnya 15.",
        penjelasan="Cara membaca batang sudah benar; angka di sumbu perlu dilihat dulu.",
        simbol="≡", materi_tujuan="data",
    ),
)

_MISI = (
    Misi(
        materi_kunci="pecahan", pola_kunci="p1", judul="Pecahan: arti penyebut",
        catatan="Mulai dari gambar, bukan aturan.",
        langkah=(
            "Pakai kertas atau roti yang dipotong sama besar.",
            "Tanya \"berapa bagian dari berapa?\" sebelum menulis angka.",
        ),
        minggu="Pecahan berpenyebut sama, dengan gambar",
    ),
    Misi(
        materi_kunci="pengukuran", pola_kunci="p2", judul="Pengukuran: samakan satuan dulu",
        catatan="Ubah dulu, hitung belakangan.",
        langkah=(
            "Tulis 1 m = 100 cm di pojok kertas sebelum mengerjakan.",
            "Mulai dari m dan cm, lalu kg dan g.",
        ),
        minggu="Mengubah satuan sebelum menghitung",
    ),
    Misi(
        materi_kunci="data", pola_kunci="p3", judul="Data: baca skala dulu",
        catatan="Lihat angka di sumbu sebelum batangnya.",
        langkah=(
            "Tunjuk angka di sumbu dan sebut lompatannya: 5, 10, 15.",
            "Baru baca tinggi batangnya.",
        ),
        minggu="Membaca diagram batang berskala",
    ),
)

DATA_CONTOH = LaporanPeta(
    nama_anak="Aisyah", kelas=4,
    tanggal_cek=date(2026, 11, 18), tanggal_terbit=date(2026, 11, 20),
    jumlah_soal=20, jumlah_benar=15,
    materi=_MATERI, pola=_POLA,
    temuan=(
        Temuan("p1", "Pecahan: penyebut ikut dijumlahkan."),
        Temuan("p2", "Pengukuran: satuan belum diubah sebelum menghitung."),
        Temuan("p3", "Data: skala diagram dibaca per 1, padahal per 5."),
    ),
    misi=_MISI,
    guru=Guru("Bu Contoh (sintetis)", "S1 Pendidikan Matematika (contoh)", "6 tahun mengajar SD (contoh)"),
    catatan_guru=(
        "Aisyah sudah mantap di bilangan dasar dan geometri, itu modal yang bagus. Salahnya di pecahan dan "
        "pengukuran berasal dari kebiasaan kecil: penyebut ikut dijumlahkan dan satuan belum disamakan. "
        "Kalau dua hal itu dibereskan, soal pecahan dan pengukuran akan terasa jauh lebih ringan."
    ),
    resep=Resep(
        "10 menit sehari: pecahan dan satuan",
        "Hari ganjil: dua soal pecahan berpenyebut sama dengan gambar. Hari genap: dua soal mengubah m ke cm "
        "sebelum menjumlah. Beri tanda di lingkaran setiap hari yang sudah dicoba.",
    ),
    lencana=(
        Lencana("Jago Bilangan", "4 dari 4 benar", "tambah", True),
        Lencana("Jago Geometri", "4 dari 4 benar", "bintang", True),
        Lencana("Ahli Satuan", "Belum didapat", "pena", False),
        Lencana("Ahli Pecahan", "Belum didapat", "pecahan", False),
    ),
    tantangan=Tantangan(
        soal="Tali Rina 2 m, tali Dodi 50 cm. Berapa cm panjang kedua tali?",
        petunjuk="Minta Aisyah mengubah satuannya dulu, sebelum menghitung.",
        pilihan=(Pilihan("a", "52 cm"), Pilihan("b", "250 cm"), Pilihan("c", "70 cm")),
        benar="b",
        umpan_benar="Tepat. 2 m sama dengan 200 cm, jadi 200 + 50 = 250 cm. Minta Aisyah menjelaskan kenapa 2 m diubah dulu.",
        umpan_salah="Belum tepat. Ingat 1 m = 100 cm. Ubah 2 m ke cm dulu, lalu jumlahkan.",
        kata_maskot="Hebat! Itu dia caranya: samakan satuan dulu, baru menghitung.",
    ),
    skor_pembanding=bangun_pembanding_contoh(),
    ditinjau=True,
)

periksa_konsisten(DATA_CONTOH)

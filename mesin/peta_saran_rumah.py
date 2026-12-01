"""Saran "Yang bisa dilakukan di rumah" untuk laporan Peta Kemampuan versi 2 (F4): templat tetap, tanpa AI.

Pilihan deterministik: materi `perlu_dilatih` (urutan laporan) yang punya templat, lalu satu saran umum bila ada soal
dilewati. Maksimal `MAKS_SARAN`; saran umum selalu mendapat satu slot bila `dilewati > 0`. Kunci `SARAN_PER_MATERI`
adalah label awam bawaan (`kurikulum_katalog.label_awam()`). Materi dengan label admin yang diubah tidak punya templat
dan tidak diberi saran. Semua teks templat ada di `DAFTAR_TEKS_TEMPLAT`. Tanpa klaim hasil atau jaminan, tanpa kata Guru.
"""
from __future__ import annotations

MAKS_SARAN = 3

SARAN_PER_MATERI = {
    "Pola bilangan": "Ajak anak membuat pola dari biji, kancing, atau kerikil, lalu minta ia menjelaskan bentuk berikutnya.",
    "Statistika": "Ajak anak mencatat hal sederhana di rumah, misalnya buah kesukaan keluarga, lalu menghitung jumlah tiap jenisnya.",
    "Geometri datar": "Ajak anak mencari persegi, segitiga, dan persegi panjang di sekitar rumah, lalu menyebut jumlah sisinya.",
    "Bilangan dasar": "Main jual-beli dengan uang mainan, lalu minta anak menyusun nilai uang yang dipakai.",
    "Berhitung": "Ajak anak menghitung benda di rumah, misalnya sendok atau buah, lalu minta ia menjelaskan cara menghitungnya.",
    "Pengukuran": "Ajak anak mengukur buku atau meja dengan penggaris, lalu minta ia menyebut satuannya dan mengubahnya, misalnya cm ke m.",
    "Aritmetika dasar": "Ajak anak menjumlahkan dan mengurangkan dengan benda nyata, misalnya kelereng, lalu minta ia menceritakan langkahnya.",
    "Aritmetika lanjut": "Ajak anak membuat soal cerita dari kejadian sehari-hari, lalu minta ia menceritakan langkah penyelesaiannya.",
    # Materi blueprint cek 20 soal (kelas di `cek_materi.BLUEPRINT`; `cek_materi.NAMA_MATERI`), teks mengikuti mockup laporan v2.
    "Pecahan": "Bagi roti jadi 2, lalu 4. Tanya anak: setengah sama dengan berapa potong?",
    "Data & diagram": "Ajak anak mencatat hal sederhana di rumah, misalnya buah kesukaan keluarga, lalu menghitung jumlah tiap jenisnya.",
    "Geometri": "Ajak anak mencari persegi, segitiga, dan persegi panjang di sekitar rumah, lalu menyebut jumlah sisinya.",
    # Teks bawaan materi operasi; laporan kelas 1 blueprint memakai `_SARAN_KELAS_1`.
    "Penjumlahan & pengurangan": "Main tambah-kurang dengan kelereng atau sendok: tambah atau ambil beberapa, lalu minta anak menyebut hasilnya dan cara menghitungnya.",
}
# Teks khusus kelas untuk materi blueprint (keputusan Pemilik 29 Nov 2026 lewat jawaban Jev: buat versi kelas 5;
# kelas 6 mengikuti). Materi yang tidak tercantum memakai `SARAN_PER_MATERI` (teks mockup kelas 4).
_SARAN_KELAS_5 = {
    "Bilangan dasar": "Ajak anak membaca harga di brosur belanja, lalu membulatkannya ke ribuan terdekat dan menaksir totalnya.",
    "Pecahan": "Cari tulisan diskon 25% atau 50% di toko, lalu tanya anak: itu sama dengan pecahan berapa dari harganya?",
    "Pengukuran": "Catat jam berangkat dan jam tiba saat bepergian, lalu ajak anak menghitung lama perjalanan dalam jam dan menit.",
    "Data & diagram": "Ajak anak mencatat uang jajan atau suhu selama seminggu, lalu menghitung rata-ratanya bersama.",
    "Geometri": "Ajak anak mengukur meja atau taplak, lalu menghitung luasnya; bentuk lain digambar dulu di kertas.",
}
_SARAN_KELAS_6 = {
    **_SARAN_KELAS_5,
    "Pengukuran": "Saat bepergian, lihat jarak di peta ponsel dan catat lama perjalanannya, lalu ajak anak menghitung kecepatan rata-ratanya.",
    "Geometri": "Ajak anak mengukur jari-jari piring atau tutup panci, lalu menghitung kelilingnya dengan π = 22/7 dan mencocokkannya dengan tali.",
}
# Kelas 1–2: teks disetujui Pemilik 1 Des 2026 (K1, draf LPV-1). Kunci mengikuti materi `cek_materi.BLUEPRINT[1/2]`.
_SARAN_KELAS_1 = {
    "Bilangan dasar": "Ajak anak menghitung sendok atau mainan sampai 20, lalu minta ia menunjukkan mana yang lebih banyak.",
    "Penjumlahan & pengurangan": "Main tambah-kurang dengan kelereng sampai 20: tambah beberapa, ambil beberapa, lalu minta anak menyebut hasilnya.",
    "Pengukuran": "Ajak anak membandingkan panjang dua benda dengan jengkal atau tali, lalu menyebut mana yang lebih panjang.",
    "Data & diagram": "Ajak anak mengelompokkan mainan berdasarkan warna, lalu menghitung jumlah tiap kelompok.",
    "Geometri": "Ajak anak mencari benda berbentuk persegi, segitiga, dan lingkaran di sekitar rumah.",
}
_SARAN_KELAS_2 = {
    "Bilangan dasar": "Ajak anak membaca dan membandingkan angka sampai 100, lalu menyusunnya dari yang terkecil.",
    "Pecahan": "Bagi roti atau buah menjadi 2 dan 4 bagian; tanya anak setengah dan seperempat itu berapa bagian.",
    "Pengukuran": "Ajak anak membaca jam analog dan mencatat lama kegiatan sederhana, misalnya dari makan sampai mandi.",
    "Data & diagram": "Ajak anak mencatat banyak anggota keluarga atau buah, lalu menggambarnya sebagai turus atau diagram.",
    "Geometri": "Ajak anak menyusun bangun dari kertas atau balok, lalu menyebut bentuk yang terbentuk.",
}
SARAN_PER_KELAS = {1: _SARAN_KELAS_1, 2: _SARAN_KELAS_2, 5: _SARAN_KELAS_5, 6: _SARAN_KELAS_6}
# Teks khusus kelas hanya untuk laporan cek blueprint (20 soal); laporan cek 15 soal lama tetap teks bawaan.
JUMLAH_SOAL_BLUEPRINT = 20
SARAN_DILEWATI = "Ajak anak kembali ke soal yang tadi dilewati, lalu biarkan ia mencoba meski belum yakin jawabannya."
DAFTAR_TEKS_TEMPLAT = (
    *SARAN_PER_MATERI.values(),
    *(teks for tabel in SARAN_PER_KELAS.values() for teks in tabel.values()),
    SARAN_DILEWATI,
)


def kelas_saran(isi: dict):
    """Kelas untuk `pilih_saran`: kelas anak bila laporan berasal dari cek blueprint 20 soal, selain itu None."""
    return isi.get("kelas") if isi.get("jumlah_soal") == JUMLAH_SOAL_BLUEPRINT else None


def pilih_saran(perlu_dilatih, dilewati: int, kelas=None) -> list:
    """Saran teks (maks `MAKS_SARAN`) dari materi perlu dilatih yang punya templat, lalu saran dilewati bila ada.

    `kelas` (opsional) memilih teks khusus kelas di `SARAN_PER_KELAS`; materi lain tetap `SARAN_PER_MATERI`.

    Slot saran dilewati disisakan lebih dulu, jadi materi mendapat `MAKS_SARAN - 1` slot saat ada soal dilewati.
    """
    ada_dilewati = dilewati > 0
    sisa_slot = MAKS_SARAN - (1 if ada_dilewati else 0)
    tabel = {**SARAN_PER_MATERI, **SARAN_PER_KELAS.get(kelas, {})}
    materi = [tabel[nama] for nama in perlu_dilatih if nama in tabel][:sisa_slot]
    return materi + ([SARAN_DILEWATI] if ada_dilewati else [])

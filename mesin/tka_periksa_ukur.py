"""Aturan soal pengukuran panjang dan menaksir ukuran."""

import re
from fractions import Fraction

from tka_periksa_dasar import angka, asing, bulat_positif, dalam, pastikan
from tka_periksa_gambar_ukur import penggaris
from tka_periksa_pilihan import baca_satuan, n, pernyataan, pg_angka, berpasangan_beda
from tka_periksa_pola import Kunci, aturan

BAKU = "Panjang benda dengan satuan baku"
TAKSIR = "Menaksir ukuran"


@aturan(BAKU, "pg", "<o:nama> mengukur <b:b> dengan penggaris seperti pada gambar. Berapa panjang "
        "<b> itu?", "penggaris")
def ukur_gambar(g, butir):
    benda = penggaris(butir)
    pastikan(len(benda) == 1 and benda[0][0] == g["b"], "benda pada gambar berbeda dengan soal")
    _, awal, akhir = benda[0]
    kunci = pg_angka(butir, Fraction(akhir - awal), "cm")
    ujung = "angka %d dan angka %d" % (awal, akhir)
    return Kunci(kunci.benar, kunci.nilai, "cm", opsi=kunci.opsi,
                 akhir=lambda langkah: langkah[0][1] == ujung
                 and langkah[-1][1] == "%d − %d = %d cm" % (akhir, awal, akhir - awal))


@aturan(BAKU, "bs", "Perhatikan gambar <a:b> dan <c:b>. Tentukan benar atau salah untuk setiap "
        "pernyataan.", "penggaris")
def dua_benda(g, butir):
    benda = penggaris(butir)
    a, c = g["a"], g["c"]
    pastikan([x[0] for x in benda] == [a, c] and a != c, "benda pada gambar berbeda dengan soal")
    panjang = {x: Fraction(j - i) for x, i, j in benda}
    ujung = {x: (Fraction(i), Fraction(j)) for x, i, j in benda}

    def cek(m, benar, *asal):
        return n(m, "v") == benar, asal + (benar,)

    def lebih(m):
        x, y = m["X"].lower(), m["y"]
        pastikan(x in panjang and y in panjang and x != y, "perbandingan janggal")
        pastikan(panjang[x] > panjang[y], "pernyataan selisih terbalik")
        return cek(m, panjang[x] - panjang[y], panjang[x], panjang[y])

    def satu(m):
        pastikan(m["x"] in panjang, "benda tidak ada di gambar")
        return cek(m, panjang[m["x"]], *ujung[m["x"]])

    return pernyataan(butir, (
        ("Panjang %s adalah <v:n> cm." % a, lambda m: cek(m, panjang[a], *ujung[a])),
        ("Panjang %s adalah <v:n> cm." % c, lambda m: cek(m, panjang[c], *ujung[c])),
        ("<X:B> <v:n> cm lebih panjang daripada <y:b>.", lebih),
        ("Jika %s dan %s disambung lurus tanpa bertumpuk, panjangnya <v:n> cm." % (a, c),
         lambda m: cek(m, panjang[a] + panjang[c], panjang[a], panjang[c])),
    ))


@aturan(BAKU, "pg", "<o:nama> mengukur panjang <b:b> dengan penggaris 30 cm. Penggaris itu "
        "diletakkan berurutan <k:n> kali penuh, dan masih tersisa <s:n> cm yang belum terukur. "
        "Berapa panjang <b> itu?")
def penggaris_berulang(g, butir):
    k = dalam(bulat_positif(n(g, "k"), "kali"), 2, 40, "pengulangan")
    s = dalam(n(g, "s"), 1, 29, "sisa")
    return pg_angka(butir, 30 * k + s, "cm")


# panjang satu satuan tak baku yang wajar untuk anak, dalam cm
SATUAN_BADAN = {"jengkal": (12, 22), "telapak kaki": (17, 27), "langkah": (35, 75)}
KELIPATAN_TAKSIR = 10


def _dekat_dengan(butir, ukur):
    baca = baca_satuan("cm")
    nilai = [baca(o) for o in butir["opsi"]]
    berpasangan_beda(nilai)
    jarak = sorted((abs(v - ukur), i) for i, v in enumerate(nilai))
    pastikan(jarak[0][0] < jarak[1][0], "dua pilihan sama dekat: rancu")
    pastikan(jarak[0][0] <= ukur / KELIPATAN_TAKSIR, "tidak ada pilihan yang dekat")
    i = jarak[0][1]
    return Kunci((i,), (nilai[i],), "cm", opsi=tuple(nilai))


@aturan(TAKSIR, "pg", "<o:nama> mengukur <b:b> dengan <u:{jengkal|telapak kaki|langkah}>. Panjang "
        "satu <u> <o> kira-kira <c:n> cm. Panjang <b> itu <k:n> <u>. Panjang <b> itu paling dekat "
        "dengan …")
def taksir_badan(g, butir):
    rendah, tinggi = SATUAN_BADAN[g["u"]]
    c = dalam(n(g, "c"), rendah, tinggi, "panjang " + g["u"])
    k = dalam(bulat_positif(n(g, "k"), "banyak"), 2, 100, "banyak satuan")
    kunci = _dekat_dengan(butir, c * k)

    def akhir(langkah):
        m = re.fullmatch(r"(\S+) cm dekat dengan (\S+) cm", langkah[-1][1])
        return bool(m) and (angka(m.group(1)), angka(m.group(2))) == (c * k, kunci.nilai[0])

    return Kunci(kunci.benar, kunci.nilai, "cm", opsi=kunci.opsi, akhir=akhir)


# benda -> (jenis ukuran, batas bawah, batas atas) dalam satuan dasar (mm, mg, mL, detik)
BENDA = {
    "Berat": {
        "sebatang pensil": ("berat", 3000, 15000),
        "sebuah semangka": ("berat", 1500000, 10000000),
        "sebutir telur ayam": ("berat", 40000, 80000),
        "sebuah apel": ("berat", 80000, 350000),
        "satu karung beras besar": ("berat", 20000000, 60000000),
        "seorang anak kelas 6": ("berat", 25000000, 60000000),
    },
    "Tebal": {"sebuah buku tulis": ("panjang", 2, 10)},
    "Panjang": {
        "sepeda anak": ("panjang", 800, 1600),
        "satu ruang kelas": ("panjang", 5000, 12000),
        "sebuah pensil baru": ("panjang", 150, 200),
        "sebuah bus sekolah": ("panjang", 6000, 13000),
    },
    "Tinggi": {
        "pintu rumah": ("panjang", 1800, 2600),
        "seorang anak kelas 6": ("panjang", 1200, 1700),
    },
    "Lama": {
        "tidur malam seorang anak": ("waktu", 25200, 43200),
        "satu jam pelajaran di SD": ("waktu", 1800, 2700),
    },
    "Waktu untuk": {"menggosok gigi": ("waktu", 60, 300)},
    "Isi": {
        "satu gelas minum": ("volume", 150, 400),
        "satu galon air minum": ("volume", 15000, 22000),
        "satu ember cucian": ("volume", 5000, 30000),
        "satu sendok teh": ("volume", 3, 8),
    },
}
SATUAN = {
    "panjang": {"mm": 1, "cm": 10, "m": 1000, "km": 1000000},
    "berat": {"mg": 1, "g": 1000, "kg": 1000000},
    "volume": {"mL": 1, "L": 1000},
    "waktu": {"detik": 1, "menit": 60, "jam": 3600},
}


def _perkiraan(opsi):
    m = re.fullmatch(
        r"(Berat|Tebal|Panjang|Tinggi|Lama|Waktu untuk|Isi) (.+) sekitar (\S+) ([A-Za-z]+)\.", opsi
    )
    if not m or m.group(2) not in BENDA[m.group(1)]:
        raise asing("perkiraan %r" % opsi)
    jenis, rendah, tinggi = BENDA[m.group(1)][m.group(2)]
    nilai, satuan = angka(m.group(3)), m.group(4)
    pastikan(satuan in SATUAN[jenis], "satuan tertukar jenis: %r" % opsi)
    return jenis, rendah, tinggi, nilai, satuan


def _penjelasan_wajar(data, teks):
    jenis, rendah, tinggi, nilai, satuan = data
    if rendah <= nilai * SATUAN[jenis][satuan] <= tinggi:
        return teks == "%s %s masuk akal" % (_teks(nilai), satuan)
    m = re.fullmatch(r"Yang wajar (\S+) ([A-Za-z]+), bukan ([A-Za-z]+)", teks)
    if not m or m.group(3) != satuan or angka(m.group(1)) != nilai:
        return False
    return rendah <= nilai * SATUAN[jenis].get(m.group(2), 0) <= tinggi


def _teks(nilai):
    utuh = "{:,}".format(int(nilai)).replace(",", ".")
    return utuh if nilai.denominator == 1 else utuh + "," + str(float(nilai)).split(".")[1]


@aturan(TAKSIR, "banyak", "<o:nama> menulis empat perkiraan ukuran. Pilih semua perkiraan yang masuk "
        "akal.")
def daftar_taksiran(g, butir):
    data = [_perkiraan(o) for o in butir["opsi"]]
    pastikan(len({d[:3] for d in data}) == len(data), "benda yang sama dua kali")
    benar = tuple(
        i for i, (jenis, rendah, tinggi, nilai, satuan) in enumerate(data)
        if rendah <= nilai * SATUAN[jenis][satuan] <= tinggi
    )
    return Kunci(benar, (None,) * len(data),
                 akhir=lambda i, teks: _penjelasan_wajar(data[i], teks))

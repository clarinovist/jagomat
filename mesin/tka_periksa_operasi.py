"""Aturan soal operasi pecahan: tambah, kurang, kali dan bagi dengan bilangan asli."""

import re
from fractions import Fraction

from tka_periksa_bilangan import hitungan_setara
from tka_periksa_dasar import bulat_positif, dalam, pastikan
from tka_periksa_pilihan import n, p, pernyataan, pg_pecahan
from tka_periksa_pola import Kunci, aturan

TAMBAH = "Tambah dan kurang pecahan"
KALI = "Kali dan bagi pecahan dengan bilangan asli"


def _dua(g):
    a, b = p(g, "a"), p(g, "b")
    pastikan(0 < a < 100 and 0 < b < 100, "besaran tidak wajar")
    return a, b


def _nilai(h, benar, *data):
    """Pernyataan benar/salah beserta angka yang harus dikutip pembahasannya."""
    return p(h, "v") == benar, data + (benar,)


def _sisa(h, a):
    c = _pakai(h, a)
    return _nilai(h, a - c, a, c)


def _pakai(h, a):
    c = p(h, "c")
    pastikan(0 < c < a, "pemakaian melebihi persediaan")
    return c


def _lebih(a, b):
    pastikan(a > b, "pernyataan selisih terbalik: yang pertama tidak lebih besar")
    return a - b


@aturan(TAMBAH, "bs", "<o:orang> mempunyai <a:p> liter <x:k> dan <b:p> liter <y:k>. Tentukan benar "
        "atau salah setiap pernyataan berikut.")
def campur_cairan(g, butir):
    a, b = _dua(g)
    x, y = g["x"], g["y"]
    pastikan(x != y, "dua bahan tidak berbeda")
    return pernyataan(butir, (
        ("Jika %s dan %s dicampur, banyaknya <v:p> liter." % (x, y), lambda h: _nilai(h, a + b, a, b)),
        ("Jika %s dipakai <c:p> liter, sisa %s <v:p> liter." % (x, x), lambda h: _sisa(h, a)),
        ("%s lebih banyak <v:p> liter daripada %s." % (x.capitalize(), y),
         lambda h: _nilai(h, _lebih(a, b), a, b)),
    ))


@aturan(TAMBAH, "bs", "<o:orang> memanen <a:p> kuintal <x:k> dan <b:p> kuintal <y:k>. Tentukan benar "
        "atau salah setiap pernyataan berikut.")
def panen(g, butir):
    a, b = _dua(g)
    x, y, besar = g["x"], g["y"], g["x"].capitalize()
    pastikan(x != y, "dua hasil panen tidak berbeda")
    return pernyataan(butir, (
        ("%s lebih berat <v:p> kuintal daripada %s." % (besar, y),
         lambda h: _nilai(h, _lebih(a, b), a, b)),
        ("%s dan %s yang dipanen seluruhnya <v:p> kuintal." % (besar, y),
         lambda h: _nilai(h, a + b, a, b)),
        ("Jika %s dijual <c:p> kuintal, sisa %s <v:p> kuintal." % (x, x), lambda h: _sisa(h, a)),
    ))


@aturan(TAMBAH, "bs", "<o:orang> mempunyai pita <x:k> <a:p> meter dan pita <y:k> <b:p> meter. "
        "Tentukan benar atau salah setiap pernyataan berikut.")
def dua_pita(g, butir):
    a, b = _dua(g)
    x, y = g["x"], g["y"]
    pastikan(x != y, "dua pita tidak berbeda")
    return pernyataan(butir, (
        ("Jika pita %s dipakai <c:p> meter, sisa pita %s <v:p> meter." % (x, x),
         lambda h: _sisa(h, a)),
        ("Jika kedua pita disambung tanpa bertumpuk, panjangnya <v:p> meter.",
         lambda h: _nilai(h, a + b, a, b)),
        ("Pita %s lebih panjang <v:p> meter daripada pita %s." % (x, y),
         lambda h: _nilai(h, _lebih(a, b), a, b)),
    ))


def _sisa_bagian(g, butir):
    a, b = _dua(g)
    pastikan(a + b < 1, "bagian melebihi keseluruhan")
    return pg_pecahan(butir, 1 - a - b)


@aturan(TAMBAH, "pg", "<o:nama> membaca <a:p> bagian sebuah buku pada hari <h:k2> dan <b:p> bagian "
        "pada hari <i:k2>. Berapa bagian buku yang belum ia baca?")
def sisa_buku(g, butir):
    pastikan(g["h"] != g["i"], "dua hari tidak berbeda")
    return _sisa_bagian(g, butir)


@aturan(TAMBAH, "pg", "<o:orang> memberikan <a:p> bagian kue kepada <x:b> dan <b:p> bagian kepada "
        "<y:b>. Berapa bagian kue yang masih ada?")
def sisa_kue(g, butir):
    return _sisa_bagian(g, butir)


@aturan(TAMBAH, "pg", "Di kebun <o:nama>, <a:p> bagian ditanami <x:b>, <b:p> bagian ditanami <y:b>, "
        "dan sisanya <z:b>. Berapa bagian kebun yang ditanami <z>?")
def sisa_kebun(g, butir):
    pastikan(len({g["x"], g["y"], g["z"]}) == 3, "nama tanaman kembar")
    return _sisa_bagian(g, butir)


@aturan(TAMBAH, "pg", "<o:orang> mengecat <a:p> bagian dinding dengan cat <x:k> dan <b:p> bagian "
        "dengan cat <y:k>. Berapa bagian dinding yang belum dicat?")
def sisa_dinding(g, butir):
    pastikan(g["x"] != g["y"], "dua warna tidak berbeda")
    return _sisa_bagian(g, butir)


def _porsi(g, butir, satuan):
    a = dalam(p(g, "a"), Fraction(1, 10), 100, "persediaan")
    wadah = bulat_positif(n(g, "n"), "banyak bagian")
    ambil = bulat_positif(n(g, "k"), "bagian dipakai")
    pastikan(ambil < wadah <= 100, "bagian yang dipakai melebihi yang ada")
    return pg_pecahan(butir, a * ambil / wadah, satuan)


@aturan(KALI, "pg", "<o:orang> mempunyai <a:p> kg <x:k>. <X:B> itu dibagi sama berat ke dalam <n:n> "
        "kantong. Sebanyak <k:n> kantong dipakai untuk <y:b>. Berapa kg <x> yang dipakai?")
def bagi_kantong(g, butir):
    pastikan(g["X"].lower() == g["x"], "nama bahan berubah di tengah soal")
    return _porsi(g, butir, "kg")


@aturan(KALI, "pg", "<o:orang> membuat <a:p> liter <x:b>. <X:B> itu dituang sama banyak ke dalam "
        "<n:n> gelas. Teman-temannya meminum <k:n> gelas. Berapa liter <x> yang diminum?")
def bagi_gelas(g, butir):
    pastikan(g["x"].split()[0] == g["X"].lower(), "nama minuman berubah di tengah soal")
    return _porsi(g, butir, "liter")


@aturan(KALI, "pg", "<o:orang> mempunyai tali sepanjang <a:p> meter. Tali itu dipotong menjadi <n:n> "
        "bagian sama panjang. Ia memakai <k:n> bagian. Berapa meter tali yang ia pakai?")
def bagi_tali(g, butir):
    return _porsi(g, butir, "meter")


def _sisa_bahan(g, butir):
    u = g["u"]
    a, c = p(g, "a"), p(g, "c")
    k = bulat_positif(n(g, "k"), "banyak")
    pastikan(g["y"].split()[:len(g["z"].split())] == g["z"].split(), "nama olahan berubah")
    pastikan(0 < c and k * c < a <= 100, "pemakaian melebihi persediaan")
    return pg_pecahan(butir, a - k * c, u)


@aturan(KALI, "pg", "<o:orang> mempunyai <a:p> liter <x:b>. Satu <y:b> memerlukan <c:p> liter <x>. "
        "<q:orang> {membuat|membungkus} <k:n> <z:b>. Berapa liter <x> yang tersisa?")
def bahan_liter(g, butir):
    return _sisa_bahan({**g, "u": "liter"}, butir)


@aturan(KALI, "pg", "<o:orang> mempunyai <a:p> kg <x:b>. Satu <y:b> memerlukan <c:p> kg <x>. "
        "<q:orang> {membuat|membungkus} <k:n> <z:b>. Berapa kg <x> yang tersisa?")
def bahan_kg(g, butir):
    return _sisa_bahan({**g, "u": "kg"}, butir)


@aturan(KALI, "pg", "<o:orang> mempunyai <a:p> meter <x:b>. Satu <y:b> memerlukan <c:p> meter <x>. "
        "<q:orang> {membuat|membungkus} <k:n> <z:b>. Berapa meter <x> yang tersisa?")
def bahan_meter(g, butir):
    return _sisa_bahan({**g, "u": "meter"}, butir)


@aturan(KALI, "banyak", "Pilih semua hitungan yang hasilnya <a:p>.")
def hasil_pecahan(g, butir):
    bentuk = r"(\d+/\d+ [×÷] \d+|\d+ × \d+/\d+)"
    pastikan(all(re.fullmatch(bentuk, o) for o in butir["opsi"]),
             "di luar kisi-kisi: pecahan hanya dikali/dibagi bilangan asli")
    target = p(g, "a")
    kunci = hitungan_setara(butir, target)

    def akhir(i, teks):
        return teks.startswith(butir["opsi"][i] + " = ")

    return Kunci(kunci.benar, kunci.nilai, akhir=akhir)


@aturan("Tambah, kurang, kali, bagi bilangan cacah", "banyak",
        "Pilih semua hitungan yang hasilnya <a:n>.")
def hasil_cacah(g, butir):
    pastikan(not any("/" in o for o in butir["opsi"]), "pecahan pada materi bilangan cacah")
    return hitungan_setara(butir, n(g, "a"))

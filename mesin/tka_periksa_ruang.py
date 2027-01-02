"""Aturan soal volume balok/kubus dan susunan kubus satuan."""

import re
from fractions import Fraction

from tka_periksa_dasar import angka_di, dalam, pastikan
from tka_periksa_gambar_bangun import balok_gabungan, denah, kubus
from tka_periksa_pilihan import n, pernyataan, pg, pg_angka
from tka_periksa_pola import aturan

VOLUME = "Volume kubus, balok, dan gabungannya"
TAMPAK = "Bangun ruang dilihat dari atas, depan, samping"
AWAL_KUBUS = (
    "Kubus satuan pada gambar disusun pada 2 baris (depan dan belakang) dan 3 lajur. Ada petak yang "
    "bisa kosong, tidak ada kubus yang melayang, dan puncak setiap tumpukan terlihat. "
)


def _ukuran(g, *nama):
    return tuple(dalam(n(g, x), 1, 500, "ukuran") for x in nama)


def _isi_kubus(g, butir):
    p, l, t, r = _ukuran(g, "p", "l", "t", "r")
    pastikan(r <= min(p, l, t), "kubus kecil tidak muat")
    # benda yang diisikan berbentuk kubus, jadi menyebutnya "kubus" tidak mengubah arti
    pastikan(g["c"] == "kubus" or g["b"].split()[0] == g["c"].split()[0],
             "nama benda berubah di tengah soal")
    return pg_angka(butir, Fraction((p // r) * (l // r) * (t // r)), g["c"])


KOTAK = ("<w:B> berbentuk balok, bagian dalamnya berukuran <p:n> cm × <l:n> cm × <t:n> cm. "
         "<w2:B> itu diisi <b:b> ")
MUAT = " <r:n> cm yang disusun rapi. Paling banyak berapa <c:b> yang dapat masuk?"


def _wadah_sama(g):
    pastikan(g["w"].split()[0] == g["w2"].split()[0], "nama wadah berubah di tengah soal")


@aturan(VOLUME, "pg", KOTAK + "dengan rusuk" + MUAT)
def isi_dadu(g, butir):
    _wadah_sama(g)
    return _isi_kubus(g, butir)


@aturan(VOLUME, "pg", KOTAK + "berbentuk kubus dengan rusuk" + MUAT)
def isi_benda_kubus(g, butir):
    _wadah_sama(g)
    return _isi_kubus(g, butir)


@aturan(VOLUME, "banyak", "<o:nama> memiliki wadah berbentuk kubus dengan panjang rusuk <r:n> cm. "
        "Pilih semua balok yang volumenya sama dengan volume wadah itu.")
def balok_setara(g, butir):
    (r,) = _ukuran(g, "r")

    def cek(h):
        isi = n(h, "a") * n(h, "b") * n(h, "c")
        return isi == r ** 3, isi

    return pernyataan(butir, (("Balok berukuran <a:n> cm × <b:n> cm × <c:n> cm", cek),), kutip=True)


@aturan(VOLUME, "pg", "<w:B> dari {kayu|plastik padat} berbentuk gabungan dua balok seperti pada gambar. "
        "Kedua "
        "balok sama tebalnya ke belakang. Berapa volume benda itu?", "balok")
def gabungan(g, butir):
    pb, tb, pa, ta, tebal = balok_gabungan(butir)
    return pg_angka(butir, (pb * tb + pa * ta) * tebal, "cm³")


@aturan(VOLUME, "bs", "<w:B> berbentuk balok. Panjangnya <p:n> dm, lebarnya <l:n> dm, dan tingginya "
        "<t:n> dm. Sekarang tinggi air di dalamnya <h:n> dm. Tentukan benar atau salah untuk setiap "
        "pernyataan.")
def bak_air(g, butir):
    p, l, t, h = _ukuran(g, "p", "l", "t", "h")
    pastikan(h < t, "tinggi air melebihi tinggi wadah")
    nama = g["w"].split()[0].lower()

    def cek(m, benar):
        pastikan(m["b"] == nama, "nama wadah berubah di tengah soal")
        return n(m, "x") == benar, (p, l, benar)

    return pernyataan(butir, (
        ("Air yang ada di <b:k> sekarang <x:n> liter.", lambda m: cek(m, p * l * h)),
        ("Jika penuh, <b:k> itu berisi <x:n> liter air.", lambda m: cek(m, p * l * t)),
        ("Agar <b:k> penuh, perlu ditambah <x:n> liter air.",
         lambda m: cek(m, p * l * (t - h))),
    ))


def _tiga(butir, belakang, depan):
    return tuple(Fraction(max(a, b)) for a, b in zip(belakang, depan))


def _baca_tampak(opsi):
    m = re.fullmatch(r"Kiri (\d), tengah (\d), kanan (\d) persegi", opsi)
    pastikan(m, "tidak dikenali: pilihan %r" % opsi)
    return tuple(Fraction(x) for x in m.groups())


def _langkah_tampak(belakang, depan, tampak):
    baris = tuple("depan %d, belakang %d" % (d, b) for d, b in zip(depan, belakang))
    harap = baris + (", ".join(str(x) for x in tampak),)
    return lambda langkah: tuple(x[1] for x in langkah) == harap


def _keliru_tampak(butir):
    def cek(i, teks):
        nilai = _baca_tampak(butir["opsi"][i])
        jumlah = re.fullmatch(r"Dijumlah: (\d)\+(\d), (\d)\+(\d), (\d)\+(\d)", teks)
        if jumlah:
            x = [Fraction(v) for v in jumlah.groups()]
            return nilai == (x[0] + x[1], x[2] + x[3], x[4] + x[5])
        semua = re.fullmatch(r"Tertinggi (\d) untuk tiap lajur", teks)
        if semua:
            return nilai == (Fraction(semua.group(1)),) * 3
        return angka_di(teks)[-3:] == nilai

    return cek


@aturan(TAMPAK, "pg", AWAL_KUBUS + "Jika susunan itu dilihat dari depan, searah panah, berapa "
        "tinggi tampak pada lajur kiri, tengah, dan kanan?", "kubus")
def tampak_depan(g, butir):
    return _tampak_pg(butir, *kubus(butir))


@aturan(TAMPAK, "pg", "Denah berikut menunjukkan banyak kubus satuan pada tiap petak. Susunannya 2 "
        "baris (depan dan belakang) dan 3 lajur. Ada petak yang bisa kosong. Jika susunan itu "
        "dilihat dari depan, berapa tinggi tampak pada lajur kiri, tengah, dan kanan?", "denah")
def tampak_denah(g, butir):
    return _tampak_pg(butir, *denah(butir))


def _tampak_pg(butir, belakang, depan):
    tampak = _tiga(butir, belakang, depan)
    kunci = pg(butir, tampak, _baca_tampak)
    return type(kunci)(
        kunci.benar, kunci.nilai, akhir=_langkah_tampak(belakang, depan, tampak),
        keliru=_keliru_tampak(butir), opsi=kunci.opsi,
    )


def _tampak_kalimat(belakang, depan, harap):
    """Templat pernyataan; harap diisi penjelasan yang sah, urut sesuai pilihan."""
    semua = belakang + depan
    kolom = [max(a, b) for a, b in zip(belakang, depan)]
    jelas = {
        "kubus": "%s = %d" % (" + ".join(str(x) for x in semua), sum(semua)),
        "samping": "Tertinggi tiap baris: %d dan %d" % (max(belakang), max(depan)),
        "atas": "Petak yang terisi: %d" % sum(1 for h in semua if h),
        "depan": "Tertinggi tiap lajur: %s" % ", ".join(str(x) for x in kolom),
    }

    def catat(jenis, fungsi):
        def nilai(m):
            harap.append(jelas[jenis])
            return fungsi(m)

        return nilai

    def banyak(m, benar):
        return n(m, "x") == benar, Fraction(benar)

    def maksimum(m):
        dua = (Fraction(max(belakang)), Fraction(max(depan)))
        return (n(m, "x"), n(m, "y")) == dua, dua

    return (
        ("Susunan itu terdiri atas tepat <x:n> kubus.",
         catat("kubus", lambda m: banyak(m, sum(semua)))),
        ("Dilihat dari samping kiri, tinggi baris belakang <x:n> persegi dan tinggi baris depan "
         "<y:n> persegi.",
         catat("samping", maksimum)),
        ("Dilihat dari atas, tampak tepat <x:n> persegi.",
         catat("atas", lambda m: banyak(m, sum(1 for h in semua if h)))),
        ("Dilihat dari depan, tinggi lajur kiri, tengah, dan kanan adalah <x:n>, <y:n>, dan <z:n> "
         "persegi.",
         catat("depan", lambda m: (
             [n(m, k) for k in "xyz"] == kolom, tuple(Fraction(x) for x in kolom)))),
    )


@aturan(TAMPAK, "banyak", AWAL_KUBUS + "Panah menunjukkan sisi depan. Pilih semua pernyataan yang "
        "benar.", "kubus")
def tampak_pernyataan(g, butir):
    harap = []
    kunci = pernyataan(butir, _tampak_kalimat(*kubus(butir), harap))
    return type(kunci)(kunci.benar, kunci.nilai, akhir=lambda i, teks: teks == harap[i])

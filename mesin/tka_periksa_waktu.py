"""Aturan soal jadwal, waktu berangkat/tiba, kecepatan, dan jarak."""

import re
from dataclasses import replace
from fractions import Fraction

from tka_periksa_dasar import bulat_positif, dalam, jam, pastikan
from tka_periksa_gambar_data import jadwal
from tka_periksa_pilihan import n, pernyataan, pg, pg_angka
from tka_periksa_pola import aturan

WAKTU = "Waktu"
LAJU = "Kecepatan"
LAJU_WAJAR = (3, 120)
# pilihan pengecoh boleh jauh lebih cepat daripada sasaran (60 km dalam 15 menit)
LAJU_PILIHAN_MAKS = 360


def _jam_opsi(opsi):
    m = re.fullmatch(r"pukul (\d\d\.\d\d)", opsi)
    pastikan(m, "tidak dikenali: pilihan %r" % opsi)
    return Fraction(jam(m.group(1)))


def _laju(jarak, menit):
    pastikan(jarak > 0 and menit > 0, "jarak/waktu tidak wajar")
    v = jarak * 60 / menit
    return dalam(v, LAJU_WAJAR[0], LAJU_WAJAR[1], "kecepatan")


@aturan(WAKTU, "bs", "Tabel menunjukkan jadwal <a:b>, <c:b>, dan <d:b> di sekolah <o:nama>. Tentukan "
        "benar atau salah untuk setiap pernyataan.", "jadwal")
def jadwal_sekolah(g, butir):
    isi = jadwal(butir)
    nama = [k.lower() for k, _, _ in isi]
    pastikan(nama == [g[x] for x in "acd"], "nama kegiatan berbeda dengan tabel")
    waktu = {k: (a, b) for (k, a, b) in ((k.lower(), a, b) for k, a, b in isi)}

    def lama(k):
        pastikan(k.lower() in waktu, "kegiatan tidak ada di tabel")
        return waktu[k.lower()][1] - waktu[k.lower()][0]

    def cek(m, benar, *asal):
        return n(m, "v") == benar, tuple(Fraction(x) for x in asal + (benar,))

    def rentang(m):
        pastikan(m["x"] in waktu and m["y"] in waktu, "kegiatan tidak ada di tabel")
        selang = waktu[m["y"]][1] - waktu[m["x"]][0]
        pastikan(selang > 0, "urutan kegiatan terbalik")
        return cek(m, selang, waktu[m["x"]][0], waktu[m["y"]][1])

    def beda(m):
        d = lama(m["X"]) - lama(m["y"])
        pastikan(d > 0, "pernyataan selisih terbalik")
        return cek(m, d, lama(m["X"]), lama(m["y"]))

    def satu(m):
        jumlah = lama(m["X"])
        return cek(m, jumlah, *waktu[m["X"].lower()])

    kunci = pernyataan(butir, (
        ("Sejak <x:b> dimulai sampai <y:b> selesai, waktunya <v:n> menit.", rentang),
        ("<X:B> berlangsung <v:n> menit lebih lama daripada <y:b>.", beda),
        ("<X:B> berlangsung selama <v:n> menit.", satu),
    ))
    return replace(kunci, tambahan=tuple(Fraction(x) for a_b in waktu.values() for x in a_b))


@aturan(WAKTU, "pg", "<E:B> dimulai pukul <j:j>. <o:nama> ingin tiba <m:n> menit sebelum <e:k> "
        "dimulai. Perjalanan dari rumah memakan waktu <d:n> menit. Paling lambat pukul berapa <o> "
        "harus berangkat?")
def berangkat(g, butir):
    pastikan(g["E"].split()[0].lower() == g["e"], "nama kegiatan berubah di tengah soal")
    m = dalam(bulat_positif(n(g, "m"), "menit"), 1, 120, "datang lebih awal")
    d = dalam(bulat_positif(n(g, "d"), "menit"), 1, 240, "lama perjalanan")
    mulai = dalam(jam(g["j"]), 5 * 60, 22 * 60, "jam mulai")
    return pg(butir, Fraction(mulai - m - d), _jam_opsi, satuan="jam")


@aturan(LAJU, "bs", "<A:orang> menempuh <a:n> km dalam <t:n> menit. <C:orang> menempuh <c:n> km "
        "dalam <u:n> menit. Keduanya naik sepeda motor. Tentukan benar atau salah untuk setiap "
        "pernyataan.")
def dua_pengendara(g, butir):
    pastikan(g["A"] != g["C"], "dua orang bernama sama")
    asal = {g["A"]: (n(g, "a"), n(g, "t")), g["C"]: (n(g, "c"), n(g, "u"))}
    laju = {nama: _laju(*isi) for nama, isi in asal.items()}

    def sendiri(m):
        pastikan(m["X"] in laju, "orang tidak ada pada soal")
        return n(m, "v") == laju[m["X"]], asal[m["X"]] + (laju[m["X"]],)

    def banding(m, cepat):
        pastikan(m["X"] in laju and m["Y"] in laju and m["X"] != m["Y"], "perbandingan janggal")
        pastikan(laju[m["X"]] != laju[m["Y"]], "kecepatan sama: perbandingan rancu")
        return (laju[m["X"]] > laju[m["Y"]]) == cepat, (laju[m["X"]], laju[m["Y"]])

    return pernyataan(butir, (
        ("Kecepatan <X:orang> adalah <v:n> km per jam.", sendiri),
        ("<X:orang> melaju lebih cepat daripada <Y:orang>.", lambda m: banding(m, True)),
        ("<X:orang> melaju lebih lambat daripada <Y:orang>.", lambda m: banding(m, False)),
    ))


def _perjalanan(butir, v):
    dalam(v, LAJU_WAJAR[0], LAJU_WAJAR[1], "kecepatan")

    def cek(m, menit):
        pastikan(menit > 0, "waktu nol")
        laju = n(m, "d") * 60 / menit
        dalam(laju, 1, LAJU_PILIHAN_MAKS, "kecepatan pilihan")
        return laju == v, (n(m, "d"), menit, laju)

    def lengkap(m):
        pastikan(0 < n(m, "m") < 60, "menit melebihi 59")
        return cek(m, n(m, "h") * 60 + n(m, "m"))

    return pernyataan(butir, (
        ("<d:n> km dalam <h:n> jam <m:n> menit", lengkap),
        ("<d:n> km dalam <h:n> jam", lambda m: cek(m, n(m, "h") * 60)),
        ("<d:n> km dalam <m:n> menit", lambda m: cek(m, n(m, "m"))),
    ))


@aturan(LAJU, "banyak", "Pilih semua perjalanan yang kecepatan rata-ratanya <v:n> km per jam.")
def pilih_laju(g, butir):
    return _perjalanan(butir, n(g, "v"))


@aturan(LAJU, "banyak", "Seorang sopir menjaga kecepatan rata-rata <v:n> km per jam. Pilih semua "
        "perjalanan dengan kecepatan rata-rata itu.")
def sopir_laju(g, butir):
    return _perjalanan(butir, n(g, "v"))


@aturan(LAJU, "banyak", "<o:orang> mencatat beberapa perjalanan. Pilih semua yang kecepatan "
        "rata-ratanya <v:n> km per jam.")
def catatan_laju(g, butir):
    return _perjalanan(butir, n(g, "v"))


def _jarak(g, butir):
    v = dalam(n(g, "v"), 10, 100, "kecepatan")
    h = bulat_positif(n(g, "h"), "jam")
    m = dalam(bulat_positif(n(g, "m"), "menit"), 1, 59, "menit")
    dalam(h, 1, 24, "lama perjalanan")
    return pg_angka(butir, v * (h * 60 + m) / 60, "km")


TEMPUH = (" dengan kecepatan tetap <v:n> km per jam selama <h:n> jam <m:n> menit. Berapa "
          "kilometer jarak yang ditempuh?")


@aturan(LAJU, "pg", "Sebuah {bus|mobil|truk} melaju" + TEMPUH)
def jarak_kendaraan(g, butir):
    return _jarak(g, butir)


@aturan(LAJU, "pg", "<o:orang> mengendarai sepeda motor" + TEMPUH)
def jarak_motor(g, butir):
    return _jarak(g, butir)


@aturan(LAJU, "pg", "<o:orang> bersepeda" + TEMPUH)
def jarak_sepeda(g, butir):
    return _jarak(g, butir)


@aturan(LAJU, "pg", "Keluarga <o:nama> berangkat pukul <j:j> menuju <t:b> yang jaraknya <d:n> km. "
        "Mobil mereka melaju <v:n> km per jam. Di jalan mereka beristirahat <r:n> menit. Pukul "
        "berapa mereka tiba?")
def tiba(g, butir):
    d = dalam(n(g, "d"), 1, 1000, "jarak")
    v = dalam(n(g, "v"), 10, 100, "kecepatan")
    r = dalam(bulat_positif(n(g, "r"), "menit"), 1, 180, "istirahat")
    waktu = jam(g["j"]) + d * 60 / v + r
    pastikan(waktu.denominator == 1 and waktu < 24 * 60, "waktu tiba tidak bulat atau lewat hari")
    return pg(butir, waktu, _jam_opsi, satuan="jam")
